"""rvs_lib: parsing and statistics for rvsample (sampled RTL measurement of RISC-V user programs).

Contains no SPEC material."""
import math, os, random, re

# --------------------------------------------------------------------------------------------- RTL log parsing

def parse_rtl_log(path):
    """Parse the stub's HTIF output.  Returns dict with 'series' [(ucyc, uins, pc)], 'end' fields, 'sys', 'out'."""
    r = {'series': [], 'end': None, 'sys': {}, 'out': '', 'begin': {}, 'hpm': [], 'hpm_ev': []}
    if not os.path.exists(path):
        return r
    for ln in open(path, errors='replace'):
        if ln.startswith('S '):
            t = ln.split()
            r['series'].append((int(t[1]), int(t[2]), int(t[3], 16)))
            if len(t) > 4:   # HPM stub: raw event counters at the sample (M-mode handler part subtracted)
                r['hpm'].append([int(x) for x in t[4:]])
        elif ln.startswith('HPM ev'):
            r['hpm_ev'] = [int(x, 16) for x in ln.split()[2:]]
        elif ln.startswith('RVS-END'):
            r['end'] = dict(kv.split('=', 1) for kv in ln.split()[1:] if '=' in kv)
        elif ln.startswith('RVS-BEGIN'):
            r['begin'] = dict(kv.split('=', 1) for kv in ln.split()[1:] if '=' in kv)
        elif ln.startswith('SYS '):
            t = ln.split(); r['sys'][int(t[1])] = int(t[2])
        elif ln.startswith('OUT '):
            r['out'] = ln[4:].rstrip('\n').replace('\\n', '\n').replace('\\\\', '\\')
    return r


def cycles_at(series, ins):
    """Linear interpolation of user cycles at user-instruction count `ins` (series sorted by ins)."""
    pts = [(0, 0)] + [(i, c) for (c, i, _) in series]
    if ins <= 0:
        return 0.0
    for (i0, c0), (i1, c1) in zip(pts, pts[1:]):
        if i1 >= ins and i1 > i0:
            return c0 + (c1 - c0) * (ins - i0) / (i1 - i0)
    return None  # beyond the end of the run


def window_cycles(series, lo, hi):
    """Cycles spent between user instruction counts lo and hi (relative to the restore point)."""
    a, b = cycles_at(series, lo), cycles_at(series, hi)
    if a is None or b is None:
        return None
    return b - a

# --------------------------------------------------------------------------------------------- statistics

T975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
        11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093,
        20: 2.086, 25: 2.060, 30: 2.042, 40: 2.021, 60: 2.000, 120: 1.980}


def tq(df):
    if df <= 0:
        return float('inf')
    ks = sorted(T975)
    for k in ks:
        if df <= k:
            return T975[k]
    return 1.96


def mean_ci(xs):
    n = len(xs)
    m = sum(xs) / n
    if n < 2:
        return m, float('nan'), float('nan')
    v = sum((x - m) ** 2 for x in xs) / (n - 1)
    se = math.sqrt(v / n)
    return m, se, tq(n - 1) * se


def stratified_mean(strata):
    """strata: list of (weight, [values]).  Returns (mean, se, half-width 95%) of sum_h w_h * mean_h.
    Strata with one value borrow the pooled within-stratum variance (collapsed-strata approximation)."""
    est = 0.0
    var = 0.0
    pooled = []
    for w, xs in strata:
        if len(xs) >= 2:
            m = sum(xs) / len(xs)
            pooled.append(sum((x - m) ** 2 for x in xs) / (len(xs) - 1) / (m * m if m else 1))
    rel_pool = sum(pooled) / len(pooled) if pooled else None
    df = 0
    for w, xs in strata:
        m = sum(xs) / len(xs)
        est += w * m
        if len(xs) >= 2:
            s2 = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
            df += len(xs) - 1
        elif rel_pool is not None:
            s2 = rel_pool * m * m
        else:
            s2 = float('nan')
        var += w * w * s2 / len(xs)
    se = math.sqrt(var) if var == var else float('nan')
    return est, se, tq(max(df, 1)) * se


def systematic_se(xs):
    """SE of the mean for one-per-stratum systematic samples via successive differences (Wolter's v2)."""
    n = len(xs)
    if n < 2:
        return float('nan')
    d2 = sum((xs[i] - xs[i - 1]) ** 2 for i in range(1, n))
    return math.sqrt(d2 / (2 * (n - 1)) / n)


def ratio_ci_independent(ma, sea, mb, seb):
    """95% CI half-width of ma/mb by the delta method for independent estimates."""
    r = ma / mb
    rel = math.sqrt((sea / ma) ** 2 + (seb / mb) ** 2)
    return r, 1.96 * r * rel


def paired_ratio(a, b, B=4000, seed=1):
    """Ratio of sums sum(a)/sum(b) over paired units with a bootstrap 95% CI."""
    rng = random.Random(seed)
    n = len(a)
    r = sum(a) / sum(b)
    rs = []
    for _ in range(B):
        idx = [rng.randrange(n) for _ in range(n)]
        rs.append(sum(a[i] for i in idx) / sum(b[i] for i in idx))
    rs.sort()
    return r, rs[int(0.025 * B)], rs[int(0.975 * B) - 1]

# --------------------------------------------------------------------------------------------- BBV / k-means

def read_bbv(path):
    vecs = []
    for ln in open(path):
        if not ln.startswith('T'):
            continue
        v = {}
        for tok in ln[1:].split():
            _, k, c = tok.split(':')
            v[int(k)] = int(c)
        vecs.append(v)
    return vecs


def project(vecs, dim=15, seed=42):
    rng = random.Random(seed)
    proj = {}
    out = []
    for v in vecs:
        tot = sum(v.values()) or 1
        p = [0.0] * dim
        for k, c in v.items():
            if k not in proj:
                proj[k] = [rng.uniform(-1, 1) for _ in range(dim)]
            w = c / tot
            pk = proj[k]
            for d in range(dim):
                p[d] += w * pk[d]
        out.append(p)
    return out


def kmeans(pts, k, iters=50, seed=1):
    rng = random.Random(seed)
    n = len(pts)
    cent = [pts[rng.randrange(n)]]
    while len(cent) < k:  # k-means++
        d = [min(sum((a - b) ** 2 for a, b in zip(p, c)) for c in cent) for p in pts]
        s = sum(d)
        if s == 0:
            break
        x = rng.uniform(0, s)
        acc = 0
        for i, di in enumerate(d):
            acc += di
            if acc >= x:
                cent.append(pts[i]); break
    lab = [0] * n
    for _ in range(iters):
        ch = False
        for i, p in enumerate(pts):
            j = min(range(len(cent)), key=lambda c: sum((a - b) ** 2 for a, b in zip(p, cent[c])))
            if j != lab[i]:
                lab[i] = j; ch = True
        for c in range(len(cent)):
            mem = [pts[i] for i in range(n) if lab[i] == c]
            if mem:
                cent[c] = [sum(x) / len(mem) for x in zip(*mem)]
        if not ch:
            break
    sse = sum(sum((a - b) ** 2 for a, b in zip(pts[i], cent[lab[i]])) for i in range(n))
    return lab, cent, sse


def bic_kmeans(pts, kmax=10, seed=1):
    """SimPoint-style: pick smallest k whose BIC-like score is within 90% of the best."""
    n, d = len(pts), len(pts[0])
    res = []
    for k in range(1, min(kmax, n) + 1):
        lab, cent, sse = kmeans(pts, k, seed=seed)
        var = sse / max(1, n - k) / d + 1e-12
        ll = -0.5 * n * d * math.log(2 * math.pi * var) - 0.5 * (n - k) * d
        bic = ll - 0.5 * k * (d + 1) * math.log(n)
        res.append((k, bic, lab, cent))
    bmin = min(r[1] for r in res); bmax = max(r[1] for r in res)
    for k, bic, lab, cent in res:
        if bmax == bmin or (bic - bmin) / (bmax - bmin) >= 0.9:
            return k, lab, cent
    return res[-1][0], res[-1][2], res[-1][3]


def read_syscalls(path):
    ev = []
    total = None
    for ln in open(path):
        if ln.startswith('# exit'):
            total = int(ln.split('icount=')[1])
        elif ln[0].isdigit():
            t = ln.split()
            ev.append((int(t[0]), int(t[1])))
    return ev, total
