#!/usr/bin/env python3
"""Aggregate bdprof runtime dumps (bdp.<prog>.<pid>.txt) and the compile-time
census (bdprof-site lines in build logs) into per-site and per-program tables.

usage: bdp_agg.py --raw DIR [--census FILE...] --out PREFIX [--prog-map prog=bench,...]

Per site it reports executions, model divider cycles (RTL closed form, label
[model] with [qemu-functional] operand capture), the slow-case share
(msb(a) < msb(d): 62-69 cycles on MegaBOOM), quotient-0/1 shares, divisor
value concentration, and the static flags/ranges.
"""
import argparse, collections, glob, json, os, re

F_SIGNED, F_MOD, F_CONST, F_INV, F_REC, F_LOOP = 1, 2, 4, 8, 16, 32
COLS = ["n", "lat", "q0", "q1", "lat_q0", "lat_q1", "msblt", "neg", "d0", "pow2", "same_d"]


def parse_dump(path):
    for line in open(path, errors="replace"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 15:
            continue
        site, flags = p[0], int(p[1])
        vals = dict(zip(COLS, map(int, p[2:13])))
        top = {}
        if p[13] != "-":
            for kv in p[13].split(","):
                v, c = kv.rsplit(":", 1)
                top[int(v)] = int(c)
        kh = {}
        for kv in p[14].split(","):
            if kv:
                k, c = kv.split(":")
                kh[int(k)] = int(c)
        yield site, flags, vals, top, kh


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--census", nargs="*", default=[])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    census = {}
    for cf in a.census:
        for line in open(cf, errors="replace"):
            if line.startswith("bdprof-site\t"):
                _, site, flags, ra, rd = line.rstrip("\n").split("\t")[:5]
                census[site] = (int(flags), ra, rd)

    progs = collections.defaultdict(dict)
    nfiles = collections.Counter()
    for f in sorted(glob.glob(os.path.join(a.raw, "bdp.*.txt"))):
        prog = os.path.basename(f).split(".")[1]
        nfiles[prog] += 1
        for site, flags, vals, top, kh in parse_dump(f):
            s = progs[prog].setdefault(site, {"flags": flags, **{c: 0 for c in COLS},
                                              "top": collections.Counter(), "kh": collections.Counter()})
            for c in COLS:
                s[c] += vals[c]
            s["top"].update(top)
            s["kh"].update(kh)

    summary = {}
    with open(a.out + "_sites.tsv", "w") as fo:
        fo.write("prog\tsite\tflags\tkind\tn\tlat_sum\tavg_lat\tslow_frac\tq0_frac\tq1_frac\tlat_q0_share\t"
                 "top_d\ttop_d_frac\tpow2_frac\tsame_d_frac\tneg_frac\tk_median\tinloop\tinv\trec\trange_a\trange_d\n")
        for prog, sites in sorted(progs.items()):
            tot = {"n": 0, "lat": 0, "msblt": 0, "lat_q0": 0, "q0": 0, "nconst": 0, "lat_const": 0,
                   "n_rt": 0, "lat_rt": 0, "lat_rt_slow": 0, "sites_exec": 0}
            rows = []
            for site, s in sites.items():
                n = s["n"]
                if not n:
                    continue
                fl = s["flags"]
                tot["n"] += n
                tot["lat"] += s["lat"]
                tot["msblt"] += s["msblt"]
                tot["lat_q0"] += s["lat_q0"]
                tot["q0"] += s["q0"]
                tot["sites_exec"] += 1
                if fl & F_CONST:
                    tot["nconst"] += n
                    tot["lat_const"] += s["lat"]
                else:
                    tot["n_rt"] += n
                    tot["lat_rt"] += s["lat"]
                    tot["lat_rt_slow"] += s["lat_q0"]
                topv, topc = (s["top"].most_common(1) or [(None, 0)])[0]
                # median k
                acc, km = 0, None
                for k in sorted(s["kh"]):
                    acc += s["kh"][k]
                    if acc * 2 >= n:
                        km = k
                        break
                c = census.get(site, (fl, "", ""))
                kind = ("s" if fl & F_SIGNED else "u") + ("rem" if fl & F_MOD else "div") + str((fl >> 8) & 255) + (
                    "c" if fl & F_CONST else "")
                rows.append((s["lat"], prog, site, fl, kind, n, s["lat"], s["lat"] / n, s["msblt"] / n, s["q0"] / n,
                             s["q1"] / n, s["lat_q0"] / max(1, s["lat"]), topv, topc / n, s["pow2"] / n,
                             s["same_d"] / n, s["neg"] / n, km, int(bool(fl & F_LOOP)), int(bool(fl & F_INV)),
                             int(bool(fl & F_REC)), c[1], c[2]))
            rows.sort(reverse=True)
            for r in rows:
                fo.write("\t".join(f"{x:.4f}" if isinstance(x, float) else str(x) for x in r[1:]) + "\n")
            tot["files"] = nfiles[prog]
            summary[prog] = tot
    json.dump(summary, open(a.out + "_summary.json", "w"), indent=1)
    # full per-site detail (k histogram, divisor top list) for kernel mirroring
    det = {}
    for prog, sites in progs.items():
        for site, s in sites.items():
            if s["n"] >= 1000:
                det[prog + "|" + site] = {"flags": s["flags"], **{c: s[c] for c in COLS},
                                          "top": s["top"].most_common(8), "kh": sorted(s["kh"].items())}
    json.dump(det, open(a.out + "_detail.json", "w"))
    # boom_divfast profile file: site \t n \t q0 \t lat_q0 \t lat
    with open(a.out + "_divfast.prof", "w") as fp:
        for prog, sites in progs.items():
            for site, s in sites.items():
                fp.write(f"{site}\t{s['n']}\t{s['q0']}\t{s['lat_q0']}\t{s['lat']}\n")
    for prog, t in sorted(summary.items()):
        print(f"{prog:24s} runs={t['files']:3d} divs={t['n']:>13,d} cyc={t['lat']:>15,d} avg={t['lat']/max(1,t['n']):5.1f} "
              f"slow(msb a<d)={t['msblt']/max(1,t['n']):.3f} q0cyc_share={t['lat_q0']/max(1,t['lat']):.3f} "
              f"const_n={t['nconst']/max(1,t['n']):.3f} rt_cyc={t['lat_rt']:,d}")


if __name__ == "__main__":
    main()
