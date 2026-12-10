"""Ordered patch stack on a pinned GCC source. Operates on a MINIMAL file set (only files touched by the patches), so the
check is cheap and never modifies the source tree it reads from. Handles trees that already contain a patch (megaboom)."""
from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from ..util import run, sha_file


class PatchError(RuntimeError):
    pass


_PLUS = re.compile(r"^\+\+\+ (?:b/)?(\S+)", re.M)


def touched_files(patch_text: str, strip: int = 1) -> list[str]:
    out = []
    for m in _PLUS.finditer(patch_text):
        p = m.group(1)
        if p == "/dev/null":
            continue
        out.append(p)
    return list(dict.fromkeys(out))


@dataclass
class StackResult:
    out_dir: Path
    applied: list[str] = field(default_factory=list)
    already_applied: list[str] = field(default_factory=list)
    patch_sha256: dict[str, str] = field(default_factory=dict)
    partial: dict[str, dict] = field(default_factory=dict)


def check_hashes(stack) -> dict[str, str]:
    """Verify declared sha256 of every patch file; returns name -> sha."""
    got = {}
    for p in stack:
        f = Path(p["file"])
        if not f.is_file():
            raise PatchError(f"patch file missing: {f}")
        s = sha_file(f)
        if p.get("sha256") and p["sha256"] != s:
            raise PatchError(f"patch {p['name']}: sha256 {s} != declared {p['sha256']}")
        got[p["name"]] = s
    return got


def split_patch(text: str) -> list[tuple[str, str]]:
    """Split a multi-file diff into (path, chunk) pairs (chunks start at 'diff --git' or at a '--- ' line)."""
    lines = text.splitlines(keepends=True)
    starts = [i for i, l in enumerate(lines) if l.startswith("diff --git ")]
    if not starts:
        starts = [i for i, l in enumerate(lines) if l.startswith("--- ") and i + 1 < len(lines) and lines[i + 1].startswith("+++ ")]
    out = []
    for n, s in enumerate(starts):
        e = starts[n + 1] if n + 1 < len(starts) else len(lines)
        chunk = "".join(lines[s:e])
        paths = touched_files(chunk)
        out.append((paths[0] if paths else "?", chunk))
    return out


def materialize(stack, src_root: str | Path, out_dir: str | Path, *, extra_files: list[str] = ()) -> StackResult:
    """Copy the files touched by `stack` (plus extra_files) from src_root into out_dir and apply patches in order.
    Detection is PER FILE: a file chunk whose reverse dry-run succeeds is already patched in the source (megaboom in src-MB);
    the others must apply forward. Files that the chunk would create and that exist unpatched are an error."""
    src_root, out_dir = Path(src_root), Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    res = StackResult(out_dir, patch_sha256=check_hashes(stack))
    for rel in extra_files:
        _ensure(src_root, out_dir, rel)
    for p in stack:
        text = Path(p["file"]).read_text()
        strip = str(p.get("strip", 1))
        chunks = split_patch(text)
        done, already, skipped = [], [], []
        for rel, chunk in chunks:
            _ensure(src_root, out_dir, rel)
            rev = run(["patch", f"-p{strip}", "--dry-run", "-R", "-s", "-f"], cwd=out_dir, input=chunk)
            if rev.returncode == 0:
                already.append(rel)
                continue
            fwd = run(["patch", f"-p{strip}", "--dry-run", "-f"], cwd=out_dir, input=chunk)
            if fwd.returncode != 0:
                if rel.endswith((".texi", ".rst")):
                    skipped.append(rel)      # documentation hunk (does not affect code generation); recorded
                    continue
                raise PatchError(f"patch {p['name']} chunk {rel} does not apply: {(fwd.stdout + fwd.stderr)[-1200:]}")
            run(["patch", f"-p{strip}", "-f", "-s", "--no-backup-if-mismatch"], cwd=out_dir, input=chunk, check=True)
            done.append(rel)
        if done and already:
            res.partial[p["name"]] = {"applied": done, "already": already}
        if done:
            res.applied.append(p["name"])
        elif already:
            res.already_applied.append(p["name"])
        if skipped:
            res.partial.setdefault(p["name"], {})["skipped_docs"] = skipped
    return res


def _ensure(src_root: Path, out_dir: Path, rel: str) -> None:
    dst = out_dir / rel
    if dst.exists():
        return
    src = src_root / rel
    if src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
