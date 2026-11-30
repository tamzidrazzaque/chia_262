"""Extract GCC's detailed loop/SLP vectorizer cost decisions into JSON.

Input is a GCC ``-fdump-tree-vect-details`` dump. Dumps can contain licensed
source-derived text, so output should be stored with the same privacy controls
as the corresponding SPEC build artifacts.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


FUNCTION_RE = re.compile(r"^;; Function\s+([^\s(]+)")
COST_RE = re.compile(
    r"^(?P<statement>.*?)\s+(?P<count>-?\d+) times "
    r"(?P<kind>[a-z_]+)(?: \(misalign (?P<misalign>-?\d+)\))? "
    r"costs (?P<cost>\d+) in (?P<location>prologue|body|epilogue)$"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_dump(path: Path, *, include_statements: bool = True) -> dict:
    """Parse recorded target-cost calls and preserve their GCC dump locations."""
    entries = []
    function = None
    unmatched_cost_lines = 0
    with path.open(errors="replace") as stream:
        for line_number, raw in enumerate(stream, 1):
            line = raw.rstrip("\n")
            match = FUNCTION_RE.match(line)
            if match:
                function = match.group(1)
                continue
            match = COST_RE.match(line)
            if not match:
                if " times " in line and " costs " in line and line.strip().endswith(
                    (" in body", " in prologue", " in epilogue")
                ):
                    unmatched_cost_lines += 1
                continue
            item = {
                "dump_line": line_number,
                "function": function,
                "count": int(match.group("count")),
                "kind": match.group("kind"),
                "target_cost": int(match.group("cost")),
                "location": match.group("location"),
            }
            if match.group("misalign") is not None:
                item["misalign"] = int(match.group("misalign"))
            if include_statements:
                item["statement"] = match.group("statement").strip()
            entries.append(item)
    if not entries:
        raise ValueError("no GCC vectorizer cost records found in dump")
    totals = Counter()
    for entry in entries:
        key = (entry["function"], entry["kind"], entry["location"])
        totals[key] += entry["target_cost"]
    return {
        "schema": "gcc-vect-cost-trace-v1",
        "input_sha256": sha256(path),
        "entry_count": len(entries),
        "unparsed_cost_line_count": unmatched_cost_lines,
        "totals_by_function_kind_location": [
            {"function": function, "kind": kind, "location": location,
             "target_cost_sum": total}
            for (function, kind, location), total in sorted(totals.items(), key=str)
        ],
        "entries": entries,
        "limitations": [
            "target_cost is GCC's modeled cost, not measured target cycles",
            "a recorded count can represent a GCC cost-hook convention, not necessarily hardware instructions",
            "entries are tied to this dump hash and may include speculative or rejected vectorization analyses",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path, help="GCC .vect details dump")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--omit-statements", action="store_true",
                        help="omit IR statement text from the extracted record")
    args = parser.parse_args()
    report = parse_dump(args.dump, include_statements=not args.omit_statements)
    args.output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"output": str(args.output), "entries": report["entry_count"],
                      "input_sha256": report["input_sha256"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
