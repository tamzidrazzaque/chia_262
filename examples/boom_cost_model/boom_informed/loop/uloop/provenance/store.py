"""Run-dir persistence: atomic JSON, flock-based controller lock, append-only jsonl, sqlite measurement cache,
sha-pinned predictions (pre-registration) and the one-shot holdout vault."""
from __future__ import annotations

import contextlib
import fcntl
import json
import os
import sqlite3
import threading
import uuid
import time
from pathlib import Path
from typing import Any, Iterator

from .hashing import sha_bytes, sha_obj, canonical

PRED_FIELDS = ("expected_speedup", "mechanism", "expected_insn_delta", "risk")


class PreregistrationError(RuntimeError):
    pass


class HoldoutError(RuntimeError):
    pass


class LockHeld(RuntimeError):
    pass


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.{uuid.uuid4().hex[:8]}.tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


class RunStore:
    """Implements interfaces.Store for one run directory (<root>/<run_id>/<bench>/)."""

    def __init__(self, root: str | os.PathLike):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            os.chmod(self.root, 0o700)
        except OSError:
            pass
        self._lock_fd = None
        self._db: sqlite3.Connection | None = None

    # ---- plain objects
    def path(self, rel: str) -> Path:
        p = (self.root / rel).resolve()
        if self.root.resolve() not in p.parents and p != self.root.resolve():
            raise ValueError(f"path escapes run dir: {rel}")
        return p

    def put(self, path: str, obj: Any) -> str:
        data = json.dumps(obj, indent=1, sort_keys=True, default=_jd).encode()
        atomic_write(self.path(path), data)
        return sha_bytes(data)

    def get(self, path: str, default: Any = ... ) -> Any:
        p = self.path(path)
        if not p.exists():
            if default is ...:
                raise FileNotFoundError(path)
            return default
        return json.loads(p.read_text())

    def exists(self, path: str) -> bool:
        return self.path(path).exists()

    def append(self, path: str, obj: Any) -> None:
        p = self.path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.write(json.dumps(obj, sort_keys=True, default=_jd) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def read_jsonl(self, path: str) -> list[Any]:
        p = self.path(path)
        if not p.exists():
            return []
        return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]

    # ---- controller lock (Anish: controller.lock)
    @contextlib.contextmanager
    def lock(self, name: str = "controller.lock", block: bool = False) -> Iterator[None]:
        p = self.path(name)
        p.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(p, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | (0 if block else fcntl.LOCK_NB))
        except BlockingIOError:
            os.close(fd)
            raise LockHeld(f"{p} is held by another controller")
        os.ftruncate(fd, 0)
        os.write(fd, f"{os.getpid()}\n".encode())
        try:
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    # ---- pre-registration
    def register_prediction(self, cand_id: str, pred: dict[str, Any], binary_hint: str = "") -> str:
        """Pin a prediction (immutable, timestamped). Required before any build of cand_id."""
        missing = [k for k in PRED_FIELDS if k not in pred or pred[k] in (None, "")]
        if missing:
            raise PreregistrationError(f"prediction for {cand_id} lacks {missing}")
        sp = pred["expected_speedup"]
        if not isinstance(sp, (int, float)) or isinstance(sp, bool) or not sp > 0:
            raise PreregistrationError("expected_speedup must be a positive number (ratio, >1 = faster)")
        rel = f"cands/{cand_id}/prediction.json"
        if self.exists(rel):
            old = self.get(rel)
            if old["prediction"] != json.loads(canonical(pred)):
                raise PreregistrationError(f"prediction for {cand_id} already pinned with different content")
            return old["sha256"]
        body = {"cand_id": cand_id, "prediction": json.loads(canonical(pred)), "registered_at": time.time()}
        body["sha256"] = sha_obj({"cand_id": cand_id, "prediction": body["prediction"]})
        self.put(rel, body)
        self.append("predictions.jsonl", body)
        return body["sha256"]

    def prediction(self, cand_id: str) -> dict | None:
        return self.get(f"cands/{cand_id}/prediction.json", None)

    def require_prediction_before(self, cand_id: str, t: float | None = None) -> dict:
        p = self.prediction(cand_id)
        if p is None:
            raise PreregistrationError(f"{cand_id}: no pre-registered prediction")
        if t is not None and p["registered_at"] > t:
            raise PreregistrationError(f"{cand_id}: prediction registered after the event it should precede")
        return p

    def put_eval(self, cand_id: str, eval_id: str, record: dict) -> str:
        """Evaluation records can only be written for candidates whose prediction predates their binary."""
        b = self.get(f"cands/{cand_id}/first_build.json", None)
        built = (b or {}).get("built_at")
        if built is None:
            raise PreregistrationError(f"{cand_id}: eval record without a build record")
        self.require_prediction_before(cand_id, built)
        return self.put(f"cands/{cand_id}/evals/{eval_id}.json", record)

    # ---- sqlite measurement cache (key = sha(binary)+bench+split+backend+protocol+seed+evaluator version)
    def db(self) -> sqlite3.Connection:
        if self._db is None:
            p = self.path("cache/measurements.sqlite")
            p.parent.mkdir(parents=True, exist_ok=True)
            self._db = sqlite3.connect(str(p), timeout=30, check_same_thread=False)
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("CREATE TABLE IF NOT EXISTS meas (key TEXT PRIMARY KEY, body TEXT, t REAL)")
            self._db.commit()
        return self._db

    def cache_get(self, key: str) -> Any:
        r = self.db().execute("SELECT body FROM meas WHERE key=?", (key,)).fetchone()
        return json.loads(r[0]) if r else None

    def cache_put(self, key: str, body: Any) -> None:
        self.db().execute("INSERT OR REPLACE INTO meas VALUES (?,?,?)", (key, json.dumps(body, sort_keys=True, default=_jd), time.time()))
        self.db().commit()

    # ---- holdout vault: opened exactly once per frozen winner, hash-logged
    def open_holdout(self, frozen_sha: str) -> dict:
        rel = "holdout.opened.json"
        if self.exists(rel):
            rec = self.get(rel)
            if rec["frozen_sha256"] != frozen_sha:
                raise HoldoutError("holdout already opened for a different frozen winner")
            return rec
        rec = {"frozen_sha256": frozen_sha, "opened_at": time.time(), "pid": os.getpid()}
        self.put(rel, rec)
        self.append("holdout.log.jsonl", rec)
        return rec

    def holdout_opened(self) -> bool:
        return self.exists("holdout.opened.json")


def _jd(o):
    if hasattr(o, "to_json"):
        return o.to_json()
    if hasattr(o, "__dataclass_fields__"):
        return {k: getattr(o, k) for k in o.__dataclass_fields__}
    if isinstance(o, (tuple, set, frozenset)):
        return list(o)
    if isinstance(o, Path):
        return str(o)
    raise TypeError(type(o).__name__)
