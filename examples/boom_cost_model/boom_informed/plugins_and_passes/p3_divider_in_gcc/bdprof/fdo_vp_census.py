#!/usr/bin/env python3
"""Census of GCC value-profile division transforms from -fdump-ipa-profile-details dumps.

usage: fdo_vp_census.py BUILD_DIR [BUILD_DIR...]  (dirs containing *.profile dumps)

For every division statement with histograms ("Trying transformations on stmt X = A op B") it records the
histograms (TOPN, POW2, INTERVAL) and which transformation fired, then reports per directory:
  stmts with histograms, executed (all>0), fired per transform, and for each non-fired executed statement
  why (single value below 50%, interval below 50%, ...), weighted by execution count.
"""
import re, sys, glob, os, collections

re_try = re.compile(r"^Trying transformations on stmt (.*)$")
re_topn = re.compile(r"^Top N value counter all: (-?\d+), (\d+) values: (.*)$")
re_int = re.compile(r"^Interval counter range \[0,1\]: \[0:(\d+), 1:(\d+)\] outside range: (\d+)\.")
re_pow2 = re.compile(r"^Pow2 counter pow2:(\d+) nonpow2:(\d+)\.")
re_done = re.compile(r"Transformation done: (.*)$")


def parse(f):
    cur = None
    out = []
    func = None
    for line in open(f, errors="replace"):
        line = line.rstrip("\n")
        if line.startswith(";; Function "):
            func = line.split()[2]
        m = re_try.match(line)
        if m:
            cur = {"stmt": m.group(1), "func": func, "file": os.path.basename(f), "done": None}
            if re.search(r" (/|%) ", cur["stmt"]):
                out.append(cur)
            else:
                cur = None
            continue
        if cur is None:
            continue
        m = re_topn.match(line)
        if m:
            vals = re.findall(r"\[(-?\d+):(\d+)\]", m.group(3))
            cur["all"] = int(m.group(1))
            cur["top"] = [(int(v), int(c)) for v, c in vals]
            continue
        m = re_int.match(line)
        if m:
            cur["int"] = tuple(map(int, m.groups()))
            continue
        m = re_pow2.match(line)
        if m:
            cur["pow2"] = tuple(map(int, m.groups()))
            continue
        m = re_done.search(line)
        if m and cur.get("done") is None:
            cur["done"] = m.group(1).strip()
    return out


def main():
    for d in sys.argv[1:]:
        recs = []
        for f in sorted(glob.glob(os.path.join(d, "**", "*.profile"), recursive=True)):
            recs += parse(f)
        # dedupe identical stmt+func+file (inlined copies are reported separately by GCC; keep all)
        tot = collections.Counter()
        wt = collections.Counter()
        rows = []
        for r in recs:
            n = abs(r.get("all", 0))
            if not n and "int" in r:
                n = sum(r["int"])
            tot["stmts"] += 1
            if n == 0:
                continue
            tot["exec_stmts"] += 1
            wt["exec"] += n
            done = r["done"] or "none"
            tot["fired:" + done.split(" by")[0]] += 1
            wt["fired:" + done.split(" by")[0]] += n
            top = r.get("top", [])
            tv, tc = (top[0] if top else (None, 0))
            q = r.get("int")
            q0 = q[0] / max(1, sum(q)) if q else None
            q01 = (q[0] + q[1]) / max(1, sum(q)) if q else None
            p2 = r.get("pow2")
            p2f = p2[0] / max(1, sum(p2)) if p2 else None
            if done == "none":
                why = []
                if top and tc * 2 < n:
                    why.append("topn<50%")
                if q is not None and q01 < 0.5:
                    why.append("q01<50%")
                if p2 is not None and p2f < 0.5:
                    why.append("pow2<50%")
                reason = ",".join(why) or "other"
                tot["miss:" + reason] += 1
                wt["miss:" + reason] += n
            rows.append((n, r["file"], r["func"], r["stmt"], done, tv, tc / n if n else 0, q0, q01, p2f))
        rows.sort(reverse=True)
        print("==", d)
        for k in sorted(tot):
            print(f"  {k:28s} stmts={tot[k]:6d}  execs={wt.get(k, 0):,d}")
        print("  top executed division stmts:")
        for r in rows[:25]:
            n, fl, fn, st, done, tv, tf, q0, q01, p2f = r
            fq = lambda x: "-" if x is None else f"{x:.3f}"
            print(f"   {n:>12,d} {fl[:28]:28s} {str(fn)[:30]:30s} {st[:48]:48s} done={done[:30]:30s} "
                  f"top={tv}({tf:.3f}) q0={fq(q0)} q01={fq(q01)} pow2={fq(p2f)}")


if __name__ == "__main__":
    main()
