#!/usr/bin/env python3
"""Check that the compiled binary contains the requested direct ISA kernels."""
import re
import subprocess
import sys


def main() -> int:
    if len(sys.argv) != 3:
        print(f"usage: {sys.argv[0]} OBJDUMP ELF", file=sys.stderr)
        return 2
    disassembly = subprocess.check_output(
        [sys.argv[1], "-d", sys.argv[2]], text=True, errors="replace"
    )
    symbols = {}
    current = None
    for line in disassembly.splitlines():
        match = re.search(r"<([A-Za-z0-9_]+)>:$", line)
        if match:
            current = match.group(1)
            symbols[current] = []
        elif current is not None:
            symbols[current].append(line)

    errors = []
    for operation in ("vdivu", "vremu"):
        for sew in (32, 64):
            for suffix in ("dep", "ind1", "ind2", "ind4"):
                name = f"{operation}_e{sew}_{suffix}"
                body = "\n".join(symbols.get(name, []))
                if not body:
                    errors.append(f"missing symbol {name}")
                    continue
                if not re.search(rf"\b{operation}\.vv\b", body):
                    errors.append(f"{name}: expected {operation}.vv")
                if not re.search(rf"\bvsetvli\b[^\n]*e{sew},m1", body):
                    errors.append(f"{name}: expected vsetvli e{sew},m1")
    for sew in (32, 64):
        for suffix, chains in (("dep", 1), ("ind1", 1), ("ind2", 2), ("ind4", 4)):
            name = f"vnoop_e{sew}_{suffix}"
            body = "\n".join(symbols.get(name, []))
            if not body:
                errors.append(f"missing symbol {name}")
                continue
            if not re.search(rf"\bvsetvli\b[^\n]*e{sew},m1", body):
                errors.append(f"{name}: expected vsetvli e{sew},m1")
            if not re.search(rf"\bvle{sew}\.v\b", body) or not re.search(rf"\bvse{sew}\.v\b", body):
                errors.append(f"{name}: expected matching vector load/store")
            if len(re.findall(r"\bnop\b", body)) != chains:
                errors.append(f"{name}: expected {chains} no-op body instructions")
            if re.search(r"\b(vdivu|vremu)\.vv\b", body):
                errors.append(f"{name}: control unexpectedly contains DIV/REM")
    for opcode in ("divu", "remu"):
        for chains in (1, 2, 4):
            name = f"scalar_{opcode}_c{chains}"
            body = "\n".join(symbols.get(name, []))
            if not body:
                errors.append(f"missing symbol {name}")
            elif not re.search(rf"\b{opcode}\b", body):
                errors.append(f"{name}: expected scalar {opcode}")
    for chains in (1, 2, 4):
        name = f"scalar_nop_c{chains}"
        body = "\n".join(symbols.get(name, []))
        if not body:
            errors.append(f"missing symbol {name}")
            continue
        if len(re.findall(r"\bnop\b", body)) != chains:
            errors.append(f"{name}: expected {chains} no-op body instructions")
        if len(re.findall(r"\bld\b", body)) < 2*chains or len(re.findall(r"\bsd\b", body)) < chains:
            errors.append(f"{name}: expected matched input loads and output stores")
        if re.search(r"\b(divu|remu)\b", body):
            errors.append(f"{name}: control unexpectedly contains scalar DIV/REM")

    if errors:
        print("ISA audit failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("ISA audit passed: 16 vector DIV/REM, 8 vector controls, 6 scalar DIV/REM, 3 scalar controls found")
    print("Runtime harness separately checks requested VL equals returned actual VL")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
