"""p7lib: shared helpers for the p7 F2 sweep. Contains no SPEC material.

Model: every measured binary is (LABEL, BENCH). Its exes live in private/exe/LABEL/BENCH/ (SHA256 manifest).
Inputs, command lines (speccmds.cmd) and SPEC's compare.cmd always come from the never-run p7stock TRAIN
run dir of BENCH; a label only substitutes its own main executable(s) (X_base.p7stock -> X_base.LABEL).
Compare helpers (imagevalidate_*) are p7stock's (the validator is not the code under test)."""
import glob, hashlib, json, os, re, shutil, subprocess, tempfile

P = "/scratch/trazzaque/SLICE/boom-research/p9-union"
P7 = "/scratch/trazzaque/SLICE/boom-research/p7-sweep"   # read-only: inputs/run dirs of the stock train setup
SPEC = "/home/eecs/trazzaque/spec2017-research/install"
QEMU = "/home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static"
INT = "500.perlbench_r 502.gcc_r 505.mcf_r 520.omnetpp_r 523.xalancbmk_r 525.x264_r 531.deepsjeng_r 541.leela_r 548.exchange2_r 557.xz_r".split()
FP = "503.bwaves_r 507.cactuBSSN_r 508.namd_r 510.parest_r 511.povray_r 519.lbm_r 521.wrf_r 526.blender_r 527.cam4_r 538.imagick_r 544.nab_r 549.fotonik3d_r 554.roms_r".split()
ALL = INT + FP
BASE = "p7stock"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def stock_rundir(bench, size="train"):
    rd = {"train": "train", "ref": "refrate", "test": "test"}[size]
    ds = sorted(d for d in glob.glob(f"{P7}/private/spec-out/{BASE}/benchspec/CPU/{bench}/run/run_base_{rd}_{BASE}.*")
                if os.path.exists(os.path.join(d, "speccmds.cmd")))
    if not ds:
        raise FileNotFoundError(f"no {BASE} {size} run dir for {bench}")
    return ds[-1]


def _strip(line, compare=False):
    toks = line.split(" ")
    while toks and toks[0] in ("-k", "-o", "-e", "-i"):
        toks = toks[1:] if toks[0] == "-k" else toks[2:]
    while toks and (toks[0] == "env" or re.match(r"^[A-Z_]+=", toks[0])):
        toks = toks[1:]
    if toks and toks[0].endswith("qemu-riscv64-static"):   # x264 setup submit prefix (host only)
        toks = toks[1:]
    if toks and toks[0].startswith("/") and toks[0].endswith(".sh"):
        toks = toks[1:]
    return re.sub(r"\.\./run_base_[^/ ]+/", "./", " ".join(toks))


def _lines(cmdfile):
    for line in open(cmdfile):
        line = line.rstrip("\n")
        if not line or line.startswith(("-E ", "-r", "-N ", "-C ", "-c ", "-u ")):
            continue
        yield line


def main_exes(bench):
    """basenames (with .p7stock suffix) of the executables the benchmark's run commands invoke"""
    ex = []
    for line in _lines(os.path.join(stock_rundir(bench), "speccmds.cmd")):
        e = _strip(line).split(" ")[0]
        e = os.path.basename(e)
        if e not in ex:
            ex.append(e)
    assert ex and all(e.endswith("." + BASE) for e in ex), (bench, ex)
    return ex


def guest_commands(bench, label):
    cmds = []
    for line in _lines(os.path.join(stock_rundir(bench), "speccmds.cmd")):
        c = _strip(line)
        for e in main_exes(bench):
            c = c.replace("./" + e, "./" + e[: -len(BASE)] + label)
        assert "/scratch" not in c and "/home" not in c, c
        cmds.append(c)
    assert cmds
    return cmds


def run_script(bench, label):
    s = "#!/bin/sh\nrc=0\n"
    for c in guest_commands(bench, label):
        s += f"{c} || rc=$?\n"
    return s + "exit $rc\n"


def label_exes(label, bench):
    """{basename: path} of the label's main exes for bench, sha256-checked against its manifest"""
    d = f"{P}/private/exe/{label}/{bench}"
    man = {}
    if os.path.exists(f"{d}/SHA256"):
        for l in open(f"{d}/SHA256"):
            s, n = l.split()
            man[n] = s
    out = {}
    for e in main_exes(bench):
        n = e[: -len(BASE)] + label
        p = os.path.join(d, n)
        if not os.path.exists(p):
            raise FileNotFoundError(p)
        s = sha256(p)
        if man.get(n) != s:
            raise ValueError(f"sha256 mismatch {p}: {s} vs manifest {man.get(n)}")
        out[n] = (p, s)
    return out


def is_riscv(path):
    try:
        with open(path, "rb") as f:
            h = f.read(20)
        return h[:4] == b"\x7fELF" and int.from_bytes(h[18:20], "little") == 243
    except OSError:
        return False


def fresh_workdir(bench, tmproot=None):
    """scratch copy of the never-run p7stock train run dir (inputs + cmd files + p7stock helper exes)"""
    tmproot = tmproot or f"{P}/work/bulk/tmp"
    os.makedirs(tmproot, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="p7w-", dir=tmproot)
    w = os.path.join(tmp, "run")
    shutil.copytree(stock_rundir(bench), w, symlinks=True)
    return tmp, w


def compare(w):
    """run SPEC's compare.cmd (specdiff with the benchmark's tolerances) in run dir w. Returns (ok, lines)."""
    results, ok = [], True
    for line in _lines(os.path.join(w, "compare.cmd")):
        cmd = _strip(line, compare=True)
        exe = cmd.split(" ")[0]
        exe_path = exe if os.path.isabs(exe) else os.path.join(w, exe)
        if is_riscv(exe_path):
            cmd = f"{QEMU} {cmd}"
        r = subprocess.run(["bash", "-c", f"cd {SPEC} && . ./shrc >/dev/null && cd {w} && {cmd}"],
                           cwd=w, capture_output=True, text=True,
                           env={"HOME": os.environ.get("HOME", "/tmp"), "PATH": "/usr/bin:/bin"})
        m = re.search(r">\s*(\S+\.cmp)", cmd)
        cmp_txt = open(os.path.join(w, m.group(1))).read() if m and os.path.exists(os.path.join(w, m.group(1))) else ""
        good = r.returncode == 0 and "miscompare" not in cmp_txt.lower()
        if m:   # specdiff: anything besides its completion line (e.g. "'f' short", empty output) is a failure
            good &= bool(cmp_txt.strip()) and all(l.strip() in ("", "specdiff run completed") for l in cmp_txt.splitlines())
            # specdiff passes an EMPTY output file (p4 finding): the compared run output must exist and be non-empty
            if "specdiff" in cmd:
                args = cmd.split(">")[0].split()
                outf = os.path.join(w, args[-1])
                if not (os.path.isfile(outf) and os.path.getsize(outf) > 0):
                    good = False
                    cmp_txt = f"EMPTY/MISSING output {args[-1]} :: " + cmp_txt
        ok &= good
        results.append(f"{'ok' if good else 'BAD'} rc={r.returncode} {m.group(1) if m else cmd[:80]} :: {cmp_txt.strip()[:300]}")
    return (ok and bool(results)), results


def load_json(p, default=None):
    try:
        with open(p) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    t = f"{p}.tmp{os.getpid()}"
    with open(t, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
    os.replace(t, p)


def loadhash(path):
    """sha256 over what the loader maps: ELF entry point + every PT_LOAD segment's (vaddr, filesz, memsz, flags,
    file bytes). Equal loadhash = identical executed image (only non-loaded sections such as -g debug info differ)."""
    import struct
    with open(path, "rb") as f:
        d = f.read()
    if d[:4] != b"\x7fELF" or d[4] != 2:
        return None
    # the first PT_LOAD maps the ELF header too; its section-header fields (e_shoff, e_shentsize, e_shnum,
    # e_shstrndx) change with non-loaded sections such as -g debug info and are never read at run time
    d = d[:40] + bytes(8) + d[48:58] + bytes(6) + d[64:]
    e_entry, e_phoff = struct.unpack_from("<QQ", d, 24)
    e_phentsize, e_phnum = struct.unpack_from("<HH", d, 54)
    h = hashlib.sha256(struct.pack("<Q", e_entry))
    for i in range(e_phnum):
        p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from("<IIQQQQQQ", d, e_phoff + i * e_phentsize)
        if p_type == 1:
            h.update(struct.pack("<QQQI", p_vaddr, p_filesz, p_memsz, p_flags))
            h.update(d[p_offset:p_offset + p_filesz])
    return h.hexdigest()
