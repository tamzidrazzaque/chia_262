"""Patched base sources of the arch GCC (only the files the tune edits touch), materialized once per patch-stack hash."""
from __future__ import annotations

import re
from pathlib import Path

from ..cfg import Arch
from ..util import ensure_dir, sha_file, sha_obj
from . import patch_stack
from .tune_text import read_fields

KIND = {"pair": "pair", "bool": "bool", "int": "int"}


def base_sources(arch: Arch, store: str | Path, files: list[str] | None = None) -> dict[str, str]:
    g = arch.gcc
    src = g["prebuilt"]["source"]
    rel = [g["tune_table"]["file"]] + ([g["tune_table"]["registry"]] if g["tune_table"].get("registry") else [])
    rel = list(dict.fromkeys(rel + list(files or [])))
    stack = [dict(p) for p in g["patch_stack"]]
    key = sha_obj({"stack": [(p["name"], p.get("sha256")) for p in stack], "src": [sha_file(Path(src) / r) for r in rel if (Path(src) / r).is_file()]}, 16)
    out = ensure_dir(Path(store) / ".mat" / key) if False else Path(store) / ".mat" / key
    res_marker = out / ".ok"
    if not res_marker.exists():
        ensure_dir(Path(store) / ".mat")
        res = patch_stack.materialize(stack, src, out, extra_files=rel)
        res_marker.write_text("applied=%s already=%s\n" % (res.applied, res.already_applied))
    return {r: (out / r).read_text() for r in rel}


def table_defaults_check(arch: Arch, text: str) -> list[str]:
    """Knob defaults must equal the EFFECTIVE table in the patched source (record, never assume)."""
    errs = []
    for k in arch.knobs_list:
        if k["edit_backend"] != "tune_regex" or k.get("enabled") is False:
            continue
        ea = k["edit_args"]
        if "field" not in ea:
            continue
        kind = "pair" if k.get("shape") == "pair" else ("bool" if k["type"] == "bool" else "int")
        try:
            got = read_fields(text, ea["table"], {ea["field"]: kind})[ea["field"]]
        except Exception as e:
            errs.append(f"{k['id']}: {e}")
            continue
        if got != k["default"]:
            errs.append(f"{k['id']}: knob default {k['default']} != source {got} in {ea['table']}")
    return errs


def vector_defaults_check(arch: Arch, text: str) -> list[str]:
    errs = []
    for k in arch.knobs_list:
        if k["edit_backend"] != "tune_struct":
            continue
        ea = k["edit_args"]
        m = re.search(r"(?m)^\s*(\d+),\s*/\*\s*" + re.escape(ea["comment"]) + r"\s*\*/", text)
        if not m:
            errs.append(f"{k['id']}: comment {ea['comment']!r} not found")
        elif int(m.group(1)) != k["default"]:
            errs.append(f"{k['id']}: default {k['default']} != source {m.group(1)}")
    return errs
