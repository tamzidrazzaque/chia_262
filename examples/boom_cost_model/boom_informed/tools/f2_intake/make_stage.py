#!/usr/bin/env python3
"""Assemble a guest staging tree from private runcpu setup dirs.

usage: make_stage.py STAGE_DIR SIZE(train|ref) LABELS(comma) BENCH...
Creates STAGE_DIR/p4/SIZE/BENCH/ with: the input files of the first label's run dir
(no *.cmd: they embed the host environment), every label's executables, and
run_LABEL.sh with the exact speccmds.cmd command lines (redirects kept, exe -> ./exe).
SPEC-derived output stays private; this script itself contains no SPEC material."""
import os, re, shutil, sys
P = "/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec"
stage, size, labels, benches = sys.argv[1], sys.argv[2], sys.argv[3].split(","), sys.argv[4:]
rd = {"train": "train", "ref": "refrate", "test": "test"}[size]

def rundir(label, b):
    # latest run dir that runcpu completed (a failed setup leaves .0000 without speccmds.cmd)
    import glob
    ds = sorted(d for d in glob.glob(f"{P}/private/spec-out/{label}/benchspec/CPU/{b}/run/run_base_{rd}_{label}.*")
                if os.path.exists(os.path.join(d, "speccmds.cmd")))
    return ds[-1]

def commands(cmdfile):
    out = []
    for line in open(cmdfile):
        line = line.rstrip("\n")
        if not line or line.startswith(("-E ", "-r", "-N ", "-C ", "-c ", "-u ")):
            continue
        toks = line.split(" ")
        while toks and toks[0] in ("-o", "-e", "-i"):
            toks = toks[2:]
        while toks and (toks[0] == "env" or re.match(r"^[A-Z_]+=", toks[0])
                        or toks[0].endswith("rvqemu.sh")):  # other streams' host submit wrappers
            toks = toks[1:]
        if toks and toks[0].endswith("qemu-riscv64-static"):  # host-side submit wrapper (x264)
            toks = toks[1:]
        if toks and toks[0].startswith("/") and toks[0].endswith(".sh"):  # other streams' pass-through submit
            toks = toks[1:]                                                # wrappers (exec [qemu] "$@")
        cmd = " ".join(toks)
        cmd = re.sub(r"\.\./run_base_[^/ ]+/", "./", cmd)
        out.append(cmd)
    return out

for b in benches:
    dst = os.path.join(stage, "p4", size, b)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    first = None
    for L0 in labels:                 # inputs come from the first label that has a run dir for this benchmark
        try:
            first = rundir(L0, b); break
        except IndexError:
            continue
    assert first, ("no run dir for any label", b)
    shutil.copytree(first, dst, symlinks=True,
                    ignore=lambda d, names: [n for n in names if n.endswith(".cmd") or
                                             (d == first and os.access(os.path.join(d, n), os.X_OK)
                                              and os.path.isfile(os.path.join(d, n)))])
    for L in labels:
        try:
            src = rundir(L, b)
        except IndexError:      # this label has no run dir for this benchmark
            continue
        exes = [n for n in os.listdir(src) if os.path.isfile(os.path.join(src, n)) and os.access(os.path.join(src, n), os.X_OK)]
        for n in exes:
            shutil.copy2(os.path.join(src, n), os.path.join(dst, n))
        cmds = commands(os.path.join(src, "speccmds.cmd"))
        assert cmds, (L, b)
        with open(os.path.join(dst, f"run_{L}.sh"), "w") as fh:
            fh.write("#!/bin/sh\nrc=0\n")
            for c in cmds:
                fh.write(f"{c} || rc=$?\n")
            fh.write("exit $rc\n")
        os.chmod(os.path.join(dst, f"run_{L}.sh"), 0o755)
        print(b, L, "exes:", exes, "cmds:", len(cmds))
