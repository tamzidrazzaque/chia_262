#!/usr/bin/env python3
"""Host-side SPEC verification of an FPGA run.

usage: validate.py JOBDIR LABEL SIZE BENCH
JOBDIR holds outputs.tar pulled from the guest. A scratch copy of the private runcpu
run dir (LABEL/SIZE/BENCH) is made, the guest outputs are unpacked over it, and every
command of SPEC's own compare.cmd (specdiff with the benchmark's tolerances) is run.
RISC-V helper executables in compare.cmd (e.g. imagevalidate) run under qemu-user.
Prints PASS/FAIL and writes JOBDIR/validate.txt. Contains no SPEC material."""
import os, re, shutil, subprocess, sys, tarfile, tempfile
P = "/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec"
SPEC = "/home/eecs/trazzaque/spec2017-research/install"
QEMU = "/home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static"
job, label, size, bench = sys.argv[1:5]
rd = {"train": "train", "ref": "refrate", "test": "test"}[size]
import glob
src = sorted(d for d in glob.glob(f"{P}/private/spec-out/{label}/benchspec/CPU/{bench}/run/run_base_{rd}_{label}.*")
             if os.path.exists(os.path.join(d, "compare.cmd")))[-1]

def is_riscv(path):
    try:
        with open(path, "rb") as f:
            h = f.read(20)
        return h[:4] == b"\x7fELF" and int.from_bytes(h[18:20], "little") == 243
    except OSError:
        return False

tmp = tempfile.mkdtemp(prefix="p4val-", dir=f"{P}/private/tmp")
try:
    w = os.path.join(tmp, "run")
    shutil.copytree(src, w, symlinks=True)
    # drop stale outputs (another stream's run dir may hold its own QEMU outputs): keep only files that
    # also exist in the never-run p4stock setup dir, plus *.cmd and executables
    ref = sorted(d for d in glob.glob(f"{P}/private/spec-out/p4stock/benchspec/CPU/{bench}/run/run_base_{rd}_p4stock.*")
                 if os.path.exists(os.path.join(d, "speccmds.cmd")))[-1]
    keep = set(os.listdir(ref))
    for f in os.listdir(w):
        fp = os.path.join(w, f)
        if f.endswith(".cmd") or (os.path.isfile(fp) and os.access(fp, os.X_OK)):
            continue
        if f not in keep or f.endswith(".cmp"):
            shutil.rmtree(fp) if os.path.isdir(fp) else os.remove(fp)
    with tarfile.open(os.path.join(job, "outputs.tar")) as t:
        t.extractall(w)
    results, ok = [], True
    for line in open(os.path.join(w, "compare.cmd")):
        line = line.rstrip("\n")
        if not line or line.startswith(("-E ", "-r", "-N ", "-C ")):
            continue
        toks = line.split(" ")
        while toks and toks[0] in ("-k", "-o", "-e", "-i"):
            toks = toks[1:] if toks[0] == "-k" else toks[2:]
        while toks and (toks[0] == "env" or re.match(r"^[A-Z_]+=", toks[0])
                        or toks[0].endswith("rvqemu.sh")):  # other streams' host submit wrappers
            toks = toks[1:]
        if toks and toks[0].endswith("qemu-riscv64-static"):  # x264 submit prefix; re-added below
            toks = toks[1:]
        cmd = re.sub(r"\.\./run_base_[^/ ]+/", "./", " ".join(toks))
        toks = cmd.split(" ")
        exe = toks[0]
        exe_path = exe if os.path.isabs(exe) else os.path.join(w, exe)
        if is_riscv(exe_path):
            cmd = f"{QEMU} {cmd}"
        r = subprocess.run(["bash", "-c", f"cd {SPEC} && . ./shrc >/dev/null && cd {w} && {cmd}"],
                           cwd=w, capture_output=True, text=True,
                           env={"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin"})
        m = re.search(r">\s*(\S+\.cmp)", cmd)
        cmp_txt = open(os.path.join(w, m.group(1))).read() if m and os.path.exists(os.path.join(w, m.group(1))) else ""
        good = r.returncode == 0 and ("miscompare" not in cmp_txt.lower()) and ("error" not in cmp_txt.lower()
                                                                               or "specdiff run completed" in cmp_txt)
        if m:   # specdiff: anything besides its completion line (e.g. "'f' short") is a failure
            good &= all(l.strip() in ("", "specdiff run completed") for l in cmp_txt.splitlines())
        ok &= good
        results.append(f"{'ok' if good else 'BAD'} rc={r.returncode} {m.group(1) if m else cmd[:80]} :: {cmp_txt.strip()[:300]}")
    out = ("PASS" if ok and results else "FAIL") + f" {label} {size} {bench} ncompare={len(results)}\n" + "\n".join(results) + "\n"
    open(os.path.join(job, "validate.txt"), "w").write(out)
    print(out.splitlines()[0])
finally:
    shutil.rmtree(tmp, ignore_errors=True)
