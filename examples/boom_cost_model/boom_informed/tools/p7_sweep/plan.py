#!/usr/bin/env python3
"""plan.py : the sweep plan, recomputed from files every time (no hidden state) -> state/plan.json.

Wanted measurements = for each tier (ascending), for each benchmark (fixed order), for each config of that tier
(by 'order'): (LABEL, BENCH) if BENCH is in the config's measure set. Interleaving per benchmark keeps a partial
sweep paired. Status of each wanted job, first match wins:
  done      collected SPEC-PASS F2 result in state/results/LABEL/BENCH.json
  reused    main exe sha256 == a SPEC-PASS train row of the p4 lane (state/reuse_index.json)
  dup       main exe sha256 == a binary earlier in the plan (measured once, under that label)
  noop      seeded relink identical to the base exe (single object file etc.)
  failed    >= MAX_ATTEMPTS F2 attempts without a PASS (recorded, not retried)
  excluded  build failed / QEMU validation FAIL / exe missing after its build finished
  inflight  in a boot that is built/pushed/running and not yet collected
  ready     QEMU-validated, waiting for a boot
  waiting   build or QEMU validation not finished yet
Contains no SPEC material."""
import glob, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7lib import *

MAX_ATTEMPTS = 2
CONTROL = ("p7stock", "548.exchange2_r")


def expand(ms):
    out = []
    for m in ms:
        for b in {"ALL": ALL, "INT": INT, "FP": FP}.get(m, [m]):
            if b not in out:
                out.append(b)
    return out


def configs():
    cs = []
    for f in sorted(glob.glob(f"{P}/configs/active/*.json")):
        c = load_json(f)
        if c and "label" in c:
            c["_file"] = f
            cs.append(c)
    return sorted(cs, key=lambda c: (float(c.get("tier", 9)), c.get("order", 0), c["label"]))


def build_finished(c):
    src = c.get("source", {})
    if src.get("kind") == "relink":
        return os.path.exists(f"{P}/state/build/{src['base']}.done")
    if src.get("kind") == "exes":
        return True
    return os.path.exists(f"{P}/state/build/{c.get('build_label', c['label'])}.done")


def build_error(label, bench):
    """short reason from the runcpu build logs for a missing exe"""
    import re
    for log in sorted(glob.glob(f"{P}/logs/spec/build*_{label}_*.log") + glob.glob(f"{P}/logs/spec/setup_{label}_*.log")):
        for l in open(log, errors="replace"):
            if bench in l and re.search(r"Build errors|\(base; ?(CE|FE|RE)", l):
                m = re.search(bench.replace(".", r"\.") + r"\(base; ?([A-Z]+)\)", l)
                return f"build error {m.group(1) if m else ''} ({os.path.basename(log)})"
    return "no exe after build"


def results(label, bench):
    return load_json(f"{P}/state/results/{label}/{bench}.json", {"attempts": []})


def boots():
    bs = {}
    for f in glob.glob(f"{P}/state/boots/*.json"):
        b = load_json(f)
        if b:
            bs[b["name"]] = b
    return bs


def estimates():
    """target seconds per benchmark (stock): F2 p7stock/p4stock time, else QEMU icount at IPC 1.0, else 400"""
    est = {}
    reuse = load_json(f"{P}/state/reuse_index.json", {}).get("sha256", {})
    for v in reuse.values():
        for r in v:
            if r["label"] == "p4stock":
                est[r["bench"]] = float(r["real_s"])
    for b in ALL:
        if b in est:
            continue
        rr = [a for a in results("p7stock", b)["attempts"] if a.get("status") == "PASS"]
        if rr:
            est[b] = float(rr[0]["real_s"]); continue
        v = load_json(f"{P}/state/val/p7stock/{b}.json", {})
        est[b] = v["icount"] / 1e9 if v.get("icount") else 400.0
    return est


_lh_cache = None
def cached_loadhash(path, sha):
    global _lh_cache
    if _lh_cache is None:
        _lh_cache = load_json(f"{P}/state/loadhash_cache.json", {})
    if sha not in _lh_cache:
        _lh_cache[sha] = loadhash(path)
        save_json(f"{P}/state/loadhash_cache.json", _lh_cache)
    return _lh_cache[sha]


def plan():
    cs = configs()
    ri = load_json(f"{P}/state/reuse_index.json", {})
    reuse, lreuse = ri.get("sha256", {}), ri.get("loadhash", {})
    bs = boots()
    inflight = {}
    for b in bs.values():
        if b.get("status") in ("built", "pushed", "running"):
            for j in b["jobs"]:
                if not j.get("control"):
                    inflight[(j["label"], j["bench"])] = b["name"]
    est = estimates()
    tiers = sorted({float(c.get("tier", 9)) for c in cs})
    seen_sha = {}
    jobs = []
    for t in tiers:
        tc = [c for c in cs if float(c.get("tier", 9)) == t]
        for bench in ALL:
            for c in tc:
                if bench not in expand(c.get("measure", ["ALL"])):
                    continue
                L = c["label"]
                j = {"label": L, "bench": bench, "tier": t, "est": round(est.get(bench, 400.0) * c.get("est_factor", 1.0), 1)}
                excl = c.get("exclude", {}).get(bench)
                res = results(L, bench)
                passes = [a for a in res["attempts"] if a.get("status") == "PASS"]
                fails = [a for a in res["attempts"] if a.get("status") != "PASS" and a.get("counts", True)]
                shas = None
                try:
                    shas = label_exes(L, bench)
                except (FileNotFoundError, ValueError) as e:
                    j["exe_error"] = str(e)[:200]
                main_sha = None
                if shas:
                    main_sha = sorted(shas.items())[0][1][1] if len(shas) == 1 else \
                        [s for n, (p, s) in shas.items() if not n.startswith(("imagevalidate", "ldecod"))][0]
                    j["sha256"] = main_sha
                    main_path = [pp for n, (pp, s) in shas.items() if s == main_sha][0]
                    j["loadhash"] = lh = cached_loadhash(main_path, main_sha)
                rl = load_json(f"{P}/state/relink/{L}.json", {}).get(bench, {})
                decl = None   # declared reuse: this config IS an already-measured p4-lane label on these benchmarks
                for grp, plab in c.get("reuse_label", {}).items():
                    if bench in expand([grp]):
                        rows = [r for v in reuse.values() for r in v if r["label"] == plab and r["bench"] == bench]
                        decl = (plab, rows[0]) if rows else (plab, None)
                if excl:
                    j["status"], j["why"] = "excluded", excl
                elif passes:
                    j["status"], j["why"] = "done", passes[0]["job"]
                elif decl and decl[1]:
                    r = decl[1]
                    j["status"], j["why"] = "reused", f"p4 {r['job']} {r['label']} {r['real_s']}s (declared: same config)"
                    j["reuse_key"] = ["sha256", [k for k, v in reuse.items() if r in v][0]]
                elif decl:
                    j["status"], j["why"] = "excluded", f"declared reuse of {decl[0]} but no PASS p4 row"
                elif rl.get("noop"):
                    j["status"], j["why"] = "noop", "seeded relink == base exe (" + "; ".join(v.get("note", f"{v.get('objs')} objects") for v in rl.get("exes", {}).values()) + ")"
                elif main_sha and main_sha in reuse:
                    r = reuse[main_sha][0]
                    j["status"], j["why"] = "reused", f"p4 {r['job']} {r['label']} {r['real_s']}s (sha256-identical)"
                    j["reuse_key"] = ["sha256", main_sha]
                elif main_sha and lh in lreuse:
                    r = lreuse[lh][0]
                    j["status"], j["why"] = "reused", f"p4 {r['job']} {r['label']} {r['real_s']}s (loadable-image identical)"
                    j["reuse_key"] = ["loadhash", lh]
                elif main_sha and lh in seen_sha and seen_sha[lh] != (L, bench):
                    j["status"], j["why"] = "dup", "%s/%s" % seen_sha[lh]
                elif len(fails) >= MAX_ATTEMPTS:
                    j["status"], j["why"] = "failed", ";".join(a.get("status", "?") for a in fails)
                elif (L, bench) in inflight:
                    j["status"], j["why"] = "inflight", inflight[(L, bench)]
                elif rl.get("status") == "error":
                    j["status"], j["why"] = "excluded", "relink: " + rl.get("error", "")[:150]
                elif not shas:
                    if build_finished(c) and (c.get("source", {}).get("kind") != "relink" or rl):
                        j["status"], j["why"] = "excluded", build_error(c.get("build_label", L), bench)
                    else:
                        j["status"], j["why"] = "waiting", "build"
                else:
                    v = load_json(f"{P}/state/val/{L}/{bench}.json", {})
                    cur = {n: s for n, (p, s) in shas.items()}
                    if v.get("sha256") == cur and v.get("status") == "PASS":
                        j["status"] = "ready"
                    elif v.get("sha256") == cur and v.get("status") == "FAIL":
                        j["status"], j["why"] = "excluded", "QEMU train validation FAIL: " + "; ".join(v.get("compare", []))[:200]
                    else:
                        j["status"], j["why"] = "waiting", "qemu-validation"
                if main_sha and lh not in seen_sha and j["status"] not in ("excluded", "failed"):
                    seen_sha[lh] = (L, bench)
                jobs.append(j)
    out = {"t": time.strftime("%F %T"), "jobs": jobs, "est": est}
    save_json(f"{P}/state/plan.json", out)
    return out


if __name__ == "__main__":
    p = plan()
    from collections import Counter
    c = Counter(j["status"] for j in p["jobs"])
    print(dict(c))
    if "-v" in sys.argv:
        for j in p["jobs"]:
            print(j["tier"], j["label"], j["bench"], j["status"], j.get("why", ""), j["est"])
