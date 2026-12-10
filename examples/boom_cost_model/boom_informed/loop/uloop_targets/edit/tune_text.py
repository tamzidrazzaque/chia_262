"""Pure text editing of riscv_tune_param initializers (no I/O, no subprocess).

Handles both comment styles:  `/* fp_add */` (pristine GCC, Anish) and `/* fp_add [tuned] */` (megaboom patch).
A field is located by the comment that follows its initializer on the same line, exactly like Anish's
cost_model.render_costs, but tolerant of bracketed annotations and of multi-line explanatory comments."""
from __future__ import annotations

import re

PAIR_FIELDS = ("fp_add", "fp_mul", "fp_div", "int_mul", "int_div")


class TuneTextError(ValueError):
    pass


def _table_re(symbol: str) -> re.Pattern:
    return re.compile(r"(static const struct \w+ " + re.escape(symbol) + r" = \{)(.*?)(\n\};)", re.S)


def find_table(src: str, symbol: str) -> re.Match:
    m = _table_re(symbol).search(src)
    if not m:
        raise TuneTextError(f"initializer {symbol} not found")
    if len(_table_re(symbol).findall(src)) != 1:
        raise TuneTextError(f"initializer {symbol} is not unique")
    return m


def _field_line_re(field: str) -> re.Pattern:
    # initializer text (non-empty, ends with ',' possibly followed by whitespace) then a comment starting with the field name
    return re.compile(r"^(?P<init>[ \t]*[^\n/]*?[^\s/][^\n/]*?,)(?P<gap>[ \t]*)(?P<cmt>/\*[ \t]*" + re.escape(field) + r"(?![A-Za-z0-9_])[^\n]*)$", re.M)


def _fmt(value, kind: str) -> str:
    if kind == "pair":
        a, b = value
        return "{COSTS_N_INSNS (%d), COSTS_N_INSNS (%d)}" % (a, b)
    if kind == "bool":
        return "true" if value else "false"
    if kind == "int":
        return str(int(value))
    raise TuneTextError(f"unknown kind {kind}")


def set_fields(src: str, symbol: str, edits: dict[str, tuple[object, str]]) -> str:
    """edits: field -> (value, kind in pair|int|bool). Exactly one initializer per field must match."""
    m = find_table(src, symbol)
    body = m.group(2)
    for field, (value, kind) in edits.items():
        rx = _field_line_re(field)
        hits = rx.findall(body)
        if len(hits) != 1:
            raise TuneTextError(f"{symbol}: expected one initializer for {field}, found {len(hits)}")
        body = rx.sub(lambda mm: "  " + _fmt(value, kind) + "," + mm.group("gap") + mm.group("cmt"), body, count=1)
    return src[:m.start(2)] + body + src[m.end(2):]


_PAIR = re.compile(r"\{COSTS_N_INSNS \((\d+)\), COSTS_N_INSNS \((\d+)\)\}")


def read_fields(src: str, symbol: str, fields: dict[str, str]) -> dict[str, object]:
    """Effective table values (recorded in receipts instead of being assumed). fields: name -> kind."""
    body = find_table(src, symbol).group(2)
    out: dict[str, object] = {}
    for field, kind in fields.items():
        hits = list(_field_line_re(field).finditer(body))
        if len(hits) != 1:
            raise TuneTextError(f"{symbol}: field {field} found {len(hits)} times")
        init = hits[0].group("init").strip().rstrip(",").strip()
        if kind == "pair":
            pm = _PAIR.fullmatch(init)
            if not pm:
                raise TuneTextError(f"{field}: not a COSTS_N_INSNS pair: {init}")
            out[field] = [int(pm.group(1)), int(pm.group(2))]
        elif kind == "bool":
            if init not in ("true", "false"):
                raise TuneTextError(f"{field}: not a bool: {init}")
            out[field] = init == "true"
        else:
            out[field] = int(init)
    return out
