"""Pre-registration helpers (thin layer over RunStore)."""
from __future__ import annotations
import json
from pathlib import Path
from jsonschema import Draft7Validator

from .store import PreregistrationError, RunStore

_SCHEMA = json.loads((Path(__file__).parent.parent / "schema" / "prediction.schema.json").read_text())


def validate_prediction(pred: dict) -> list[str]:
    return [f"{'/'.join(map(str, e.path)) or '<root>'}: {e.message[:120]}" for e in Draft7Validator(_SCHEMA).iter_errors(pred)]


def register(store: RunStore, cand_id: str, pred: dict) -> str:
    errs = validate_prediction(pred)
    if errs:
        raise PreregistrationError(f"{cand_id}: invalid prediction: {errs}")
    return store.register_prediction(cand_id, pred)


def verify_log(store: RunStore) -> list[str]:
    """Audit: every predictions.jsonl row matches its per-cand file and its own sha."""
    from .hashing import sha_obj
    bad = []
    for row in store.read_jsonl("predictions.jsonl"):
        if row["sha256"] != sha_obj({"cand_id": row["cand_id"], "prediction": row["prediction"]}):
            bad.append(f"{row['cand_id']}: sha mismatch")
        f = store.get(f"cands/{row['cand_id']}/prediction.json", None)
        if f is None or f["sha256"] != row["sha256"]:
            bad.append(f"{row['cand_id']}: per-cand file differs")
    return bad
