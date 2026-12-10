#!/usr/bin/env python3
"""Build a FireSim blkdev rootfs without root: copy FireMarshal br-base.img, grow it,
and write a tree of files into it with debugfs -w (ext2).

usage: mkimg.py BASE_IMG OUT_IMG SIZE_MIB SRC_DIR:GUEST_DIR [...]
Each SRC_DIR is copied recursively to GUEST_DIR (files, dirs, symlinks). Existing guest
files at the same path are replaced. Contains no SPEC material."""
import os, shutil, subprocess, sys

def q(p):
    if '"' in p or '\n' in p:
        raise SystemExit(f"unsupported path {p!r}")
    return f'"{p}"'

def main():
    base, out, size = sys.argv[1], sys.argv[2], int(sys.argv[3])
    maps = [a.split(":", 1) for a in sys.argv[4:]]
    shutil.copyfile(base, out)
    subprocess.run(["e2fsck", "-fy", out], check=False, capture_output=True)
    subprocess.run(["resize2fs", out, f"{size}M"], check=True, capture_output=True)
    cmds = []
    made = set()
    def exists(g):
        r = subprocess.run(["debugfs", "-R", f"stat {q(g)}", out], capture_output=True, text=True)
        return "Inode:" in r.stdout
    def mkdirs(g):
        parts = g.strip("/").split("/")
        for i in range(1, len(parts) + 1):
            d = "/" + "/".join(parts[:i])
            if d not in made:
                if not exists(d):
                    cmds.append(f"mkdir {q(d)}")
                made.add(d)
    for src, gdst in maps:
        src = os.path.abspath(src)
        mkdirs(gdst)
        for root, dirs, files in os.walk(src):
            rel = os.path.relpath(root, src)
            groot = gdst if rel == "." else gdst.rstrip("/") + "/" + rel
            for d in sorted(dirs):
                lp = os.path.join(root, d); gp = groot.rstrip("/") + "/" + d
                if os.path.islink(lp):
                    cmds.append(f"symlink {q(gp)} {q(os.readlink(lp))}")
                else:
                    mkdirs(gp)
            for f in sorted(files):
                lp = os.path.join(root, f); gp = groot.rstrip("/") + "/" + f
                cmds.append(f"rm {q(gp)}")
                if os.path.islink(lp):
                    cmds.append(f"symlink {q(gp)} {q(os.readlink(lp))}")
                else:
                    cmds.append(f"write {q(lp)} {q(gp)}")
                    mode = os.stat(lp).st_mode & 0o7777
                    cmds.append(f"sif {q(gp)} mode 0{0o100000 | mode:o}")
                    cmds.append(f"sif {q(gp)} uid 0"); cmds.append(f"sif {q(gp)} gid 0")
    cf = out + ".debugfs"
    with open(cf, "w") as fh:
        fh.write("\n".join(cmds) + "\n")
    r = subprocess.run(["debugfs", "-w", "-f", cf, out], capture_output=True, text=True)
    errs = [l for l in r.stderr.splitlines()
            if l.strip() and "File not found by ext2_lookup" not in l and not l.startswith("debugfs ")]
    errs = [l for l in errs if "Ext2 directory already exists" not in l and "already exists" not in l]
    if errs:
        print("\n".join(errs[:20])); raise SystemExit("debugfs errors")
    r = subprocess.run(["e2fsck", "-fn", out], capture_output=True, text=True)
    if r.returncode not in (0,):
        print(r.stdout[-2000:]); raise SystemExit("e2fsck reports problems")
    os.remove(cf)
    print(f"ok {out} {len(cmds)} debugfs cmds")

main()
