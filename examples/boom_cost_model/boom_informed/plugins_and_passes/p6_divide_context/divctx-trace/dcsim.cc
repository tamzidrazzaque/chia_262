// dcsim: trace-driven interval/dataflow model of MegaBOOM for counterfactual divide exposure.
// Reads dctrace bursts; schedules every instruction (fetch/dispatch 4, ROB 128, LDQ/STQ 32, IQ sizes, 4 int / 2 mem / 2 fp issue,
// single unpipelined early-out integer divider with the RTL closed-form data-dependent occupancy, single unpipelined FP divider,
// L1/L2/memory load latencies, TAGE-like direction predictor with a 15-cycle mispredict (12-cycle refill after resolve)).
// Parameters come from the RTL-derived boomhw tables (see P struct).  It is a MODEL: label its output [model].
// usage: dcsim trace [warm=N] [sites=pc:strategy[;pc:strategy...]] [zero=pc,pc..] [gain=1]
//   default: baseline cycles per burst + per-divide-PC table with "exposure" = d(cycles)/d(divide latency) obtained by
//   re-simulating with that PC's divides taking 1 cycle and no unit.
//   sites=  re-simulate with strategies (guard, spec:V, specc:V[const multiply arm], fdiv, combos with '+')
//   and print cycles.  Strategy semantics match boom_divctx.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <algorithm>
#include <map>
#include <set>
#include <string>
#include <vector>
#include <sstream>
using namespace std;
typedef uint64_t u64; typedef int64_t s64; typedef uint32_t u32;
struct rec { u64 pc; u32 w; uint8_t lvl, pad[3]; u64 a, b; };
// own cold-start data cache model (owncache): L1 64x8, L2 1024x8 (512 KiB), LRU, 64-B lines; reset at each burst (= a restored RTL window)
struct OC { vector<u64> l1, l2; OC() : l1(64 * 8, ~0ull), l2(1024 * 8, ~0ull) {}
  static bool touch(u64 *set, int w, u64 t) { int i; for (i = 0; i < w; i++) if (set[i] == t) break; bool h = i < w; if (!h) i = w - 1; for (; i > 0; i--) set[i] = set[i - 1]; set[0] = t; return h; }
  int acc(u64 ea) { u64 t = ea >> 6; if (touch(&l1[(t & 63) * 8], 8, t)) return 1; return touch(&l2[(t & 1023) * 8], 8, t) ? 2 : 3; } };
static OC *ocp = nullptr;
enum Cls { ALU, MUL, DIV, LD, ST, BR, JAL, JALR, FADD, FMA, FDIV, FSQRT, F2I, I2F, FMV, CSR, AMO };
struct P { double mul = 6, ld1 = 4, ld2 = 20, ld3 = 46, fma = 7, fdiv = 23, fdivocc = 20, fsqrt = 31, fsqrtocc = 28, f2i = 6, i2f = 6, refill = 12, misalign = 0, divextra = 0.4, front = 4; int rob = 128, ldq = 32, stq = 32, iq = 40, mq = 24, fq = 32, pregs = 96; } PP;
struct op { u64 pc; Cls c; int rd, r1, r2, r3; float lat, occ; bool taken; u64 npc; u64 ea; int uid; };
static int msb(u64 x) { return x ? 63 - __builtin_clzll(x) : 0; }
static unsigned divlat(int f3, bool w32, u64 a, u64 d, bool *q0 = 0) {
  bool sg = f3 == 4 || f3 == 6, mod = f3 >= 6; unsigned bits = w32 ? 32 : 64; u64 m = w32 ? 0xffffffffull : ~0ull; a &= m; d &= m;
  bool an = sg && ((a >> (bits - 1)) & 1), dn = sg && ((d >> (bits - 1)) & 1); if (an) a = (-a) & m; if (dn) d = (-d) & m;
  unsigned n, no, ni = an || dn; if (q0) *q0 = d && a < d;
  if (!d) { n = 65; no = mod && an; } else { int e = 63 - ((((msb(a) - msb(d)) % 64) + 64) % 64); n = e < 1 ? 65 : 66 - e; no = mod ? an : an != dn; }
  return 1 + ni + n + no + 3; }
static bool opd(int f3, bool w32, u64 a, u64 d, s64 &sd) { // divisor value, and a<u d && d>0
  u64 m = w32 ? 0xffffffffull : ~0ull; bool sg = f3 == 4 || f3 == 6; u64 ua = a & m, ud = d & m;
  sd = w32 ? (sg ? (s64)(int32_t)ud : (s64)ud) : (s64)ud; return ua < ud && !(sg && sd <= 0); }
static op dec0(const rec &r, const rec *nx);
static op dec(const rec &r, const rec *nx) {
  rec rr = r; if (ocp) { u32 w0 = r.w; bool mem = ((w0 & 3) == 3) ? ((w0 & 0x7f) == 0x03 || (w0 & 0x7f) == 0x07 || (w0 & 0x7f) == 0x23 || (w0 & 0x7f) == 0x27) : (((w0 & 3) == 0 && ((w0 >> 13) & 7) != 0 && ((w0 >> 13) & 7) != 4) || ((w0 & 3) == 2 && (((w0 >> 13) & 7) == 1 || ((w0 >> 13) & 7) == 2 || ((w0 >> 13) & 7) == 3 || ((w0 >> 13) & 7) >= 5)));
    if (mem) rr.lvl = (uint8_t)ocp->acc(r.a); }
  return dec0(rr, nx); }
static op dec0(const rec &r, const rec *nx) {
  op o; o.pc = r.pc; o.rd = o.r1 = o.r2 = o.r3 = -1; o.c = ALU; o.lat = 1; o.occ = 0; o.taken = false; o.npc = nx ? nx->pc : 0; o.ea = 0; o.uid = 0;
  u32 w = r.w; int sz = (w & 3) == 3 ? 4 : 2; bool tk = nx && nx->pc != r.pc + sz; o.taken = tk;
  auto X = [](int x) { return x ? x : -1; };
  auto ldl = [&] { return r.lvl == 1 ? PP.ld1 : r.lvl == 2 ? PP.ld2 : PP.ld3; };
  if (sz == 4) { int opc = w & 0x7f, rd = (w >> 7) & 31, f3 = (w >> 12) & 7, a = (w >> 15) & 31, b = (w >> 20) & 31, f7 = w >> 25;
    switch (opc) {
      case 0x37: case 0x17: o.rd = X(rd); break;
      case 0x13: case 0x1b: o.rd = X(rd); o.r1 = X(a); break;
      case 0x33: case 0x3b: o.rd = X(rd); o.r1 = X(a); o.r2 = X(b);
        if (f7 == 1) { if (f3 < 4) { o.c = MUL; o.lat = PP.mul; } else { o.c = DIV; bool q; o.lat = divlat(f3, opc == 0x3b, r.a, r.b, &q); o.occ = o.lat + PP.divextra; } } break;
      case 0x03: o.c = LD; o.rd = X(rd); o.r1 = X(a); o.lat = ldl(); o.ea = r.a; break;
      case 0x07: o.c = LD; o.rd = 32 + rd; o.r1 = X(a); o.lat = ldl() + 1; o.ea = r.a; break;
      case 0x23: o.c = ST; o.r1 = X(a); o.r2 = X(b); o.ea = r.a; break;
      case 0x27: o.c = ST; o.r1 = X(a); o.r2 = 32 + b; o.ea = r.a; break;
      case 0x2f: o.c = AMO; o.rd = X(rd); o.r1 = X(a); o.r2 = X(b); o.lat = 20; break;
      case 0x63: o.c = BR; o.r1 = X(a); o.r2 = X(b); break;
      case 0x6f: o.c = JAL; o.rd = X(rd); break;
      case 0x67: o.c = JALR; o.rd = X(rd); o.r1 = X(a); break;
      case 0x73: o.c = CSR; o.rd = X(rd); o.r1 = (f3 & 4) ? -1 : X(a); o.lat = 1; break;
      case 0x43: case 0x47: case 0x4b: case 0x4f: o.c = FMA; o.rd = 32 + rd; o.r1 = 32 + a; o.r2 = 32 + b; o.r3 = 32 + (w >> 27); o.lat = PP.fma; break;
      case 0x53: { int g = f7 >> 2; o.r1 = 32 + a; o.rd = 32 + rd;
        if (g == 0 || g == 1 || g == 2) { o.c = FMA; o.r2 = 32 + b; o.lat = PP.fma; }
        else if (g == 3) { o.c = FDIV; o.r2 = 32 + b; o.lat = PP.fdiv; o.occ = PP.fdivocc; }
        else if (g == 11) { o.c = FSQRT; o.lat = PP.fsqrt; o.occ = PP.fsqrtocc; }
        else if (g == 4 || g == 5) { o.c = FMV; o.r2 = 32 + b; o.lat = 4; }
        else if (g == 8) { o.c = FMV; o.lat = 4; }
        else if (g == 20) { o.c = F2I; o.r2 = 32 + b; o.rd = X(rd); o.lat = PP.f2i; }
        else if (g == 24 || g == 28) { o.c = F2I; o.rd = X(rd); o.lat = PP.f2i; }
        else { o.c = I2F; o.r1 = X(a); o.lat = PP.i2f; } } break;
      default: break; } }
  else { int q = w & 3, f = (w >> 13) & 7, rd = (w >> 7) & 31, rs2 = (w >> 2) & 31, c1 = 8 + ((w >> 7) & 7), c2 = 8 + ((w >> 2) & 7);
    if (q == 0) { if (f == 0) { o.rd = c2; o.r1 = 2; } else if (f == 1) { o.c = LD; o.rd = 32 + c2; o.r1 = c1; o.lat = ldl() + 1; } else if (f == 2 || f == 3) { o.c = LD; o.rd = c2; o.r1 = c1; o.lat = ldl(); }
      else if (f == 5) { o.c = ST; o.r1 = c1; o.r2 = 32 + c2; } else { o.c = ST; o.r1 = c1; o.r2 = c2; } o.ea = r.a; }
    else if (q == 1) { if (f == 0 || f == 1) { o.rd = X(rd); o.r1 = X(rd); } else if (f == 2) o.rd = X(rd); else if (f == 3) { o.rd = X(rd); if (rd == 2) o.r1 = 2; }
      else if (f == 4) { o.rd = c1; o.r1 = c1; if (((w >> 10) & 3) == 3) o.r2 = c2; } else if (f == 5) o.c = JAL; else { o.c = BR; o.r1 = c1; } }
    else { if (f == 0) { o.rd = X(rd); o.r1 = X(rd); } else if (f == 1) { o.c = LD; o.rd = 32 + rd; o.r1 = 2; o.lat = ldl() + 1; o.ea = r.a; } else if (f == 2 || f == 3) { o.c = LD; o.rd = X(rd); o.r1 = 2; o.lat = ldl(); o.ea = r.a; }
      else if (f == 4) { if (!((w >> 12) & 1)) { if (!rs2) { o.c = JALR; o.r1 = rd; } else { o.rd = X(rd); o.r1 = X(rs2); } } else { if (!rs2 && rd) { o.c = JALR; o.rd = 1; o.r1 = rd; } else { o.rd = X(rd); o.r1 = X(rd); o.r2 = X(rs2); } } }
      else if (f == 5) { o.c = ST; o.r1 = 2; o.r2 = 32 + rs2; o.ea = r.a; } else { o.c = ST; o.r1 = 2; o.r2 = X(rs2); o.ea = r.a; } } }
  return o; }
// small TAGE-like predictor: bimodal + 3 tagged tables
struct Pred { vector<int8_t> bim; struct E { uint16_t tag; int8_t c; uint8_t u; }; vector<E> t[4]; u64 hist = 0; unsigned __int128 gh = 0; static constexpr int HL[4] = {4, 12, 32, 64};
  Pred() : bim(1 << 14, 0) { for (auto &x : t) x.assign(1 << 11, E{0, 0, 0}); }
  u64 fold(int len, int bits) { unsigned __int128 h = len >= 128 ? gh : gh & (((unsigned __int128)1 << len) - 1); u64 r = 0; while (h) { r ^= (u64)(h & ((1u << bits) - 1)); h >>= bits; } return r; }
  bool go(u64 pc, bool tk) { u64 p = pc >> 1; int bi = p & ((1 << 14) - 1); int hit = -1; int ix[4]; uint16_t tg[4];
    for (int i = 0; i < 4; i++) { ix[i] = (p ^ (p >> 11) ^ fold(HL[i], 11)) & 2047; tg[i] = (p ^ fold(HL[i], 9) ^ (fold(HL[i], 8) << 1)) & 511; if (t[i][ix[i]].tag == tg[i] && t[i][ix[i]].u != 255) hit = i; }
    bool pr = hit >= 0 ? t[hit][ix[hit]].c >= 0 : bim[bi] >= 0; bool ok = pr == tk;
    if (hit >= 0) { auto &e = t[hit][ix[hit]]; e.c = max(-4, min(3, e.c + (tk ? 1 : -1))); if (ok && e.u < 3) e.u++; else if (!ok && e.u) e.u--; } else bim[bi] = max(-2, min(1, bim[bi] + (tk ? 1 : -1)));
    if (!ok && hit < 3) { for (int i = hit + 1; i < 4; i++) { auto &e = t[i][ix[i]]; if (e.u == 0) { e = E{tg[i], (int8_t)(tk ? 0 : -1), 0}; break; } else e.u--; } }
    gh = (gh << 1) | (tk ? 1 : 0); return ok; } };
struct Unit { vector<pair<double, double>> b; // busy intervals, sorted
  double place(double t, double occ) { while (b.size() > 64) b.erase(b.begin()); size_t i = 0; for (; i < b.size(); i++) { if (t + occ <= b[i].first) break; if (t < b[i].second) t = b[i].second; } b.insert(b.begin() + i, {t, t + occ}); return t; } };
struct Slots { vector<uint8_t> v; int w; u64 base = 0; Slots(int w) : v(1 << 16, 0), w(w) {} vector<u64> tag = vector<u64>(1 << 16, ~0ull);
  double place(double t) { u64 c = (u64)ceilt(t); for (;; c++) { size_t i = c & 0xffff; if (tag[i] != c) { tag[i] = c; v[i] = 0; } if (v[i] < w) { v[i]++; return (double)c; } } }
  static u64 ceilt(double t) { u64 c = (u64)t; return c < t ? c + 1 : c; } };
struct Strat { bool dm = false, guard = false, spec = false, specc = false, fdiv = false, zero = false; s64 v = 0; };
struct Res { double cyc = 0; u64 ins = 0, mp = 0, gmp = 0; };
struct Stat { u64 n = 0, q0 = 0, specv = 0; double lat = 0; };
struct Sim { Pred pr; double rdy[64]; vector<double> ret, ldq, stq, iqh, mqh, fqh; map<u64, double> sdat; Unit dv, fd; Slots I{4}, M{2}, F{2}, MU{1}, DI{4}; double fetch = 0; int fcnt = 0; double lastret = 0; int rcnt = 0; u64 n = 0; Res R; double dispT = 0; int dispN = 0;
  Sim() { for (auto &x : rdy) x = 0; ret.assign(PP.rob, 0); ldq.assign(PP.ldq, 0); stq.assign(PP.stq, 0); } u64 nl = 0, ns = 0;
  void next_fetch() { if (++fcnt >= 8) { fetch += 1; fcnt = 0; } }
  // returns result-ready time
  double exec(const op &o, int extraUid = 0) {
    bool isbr = o.c == BR; double f = fetch; next_fetch(); R.ins++;
    double d = max(f + PP.front, ret[n % PP.rob]); if (o.c == LD) d = max(d, ldq[nl % PP.ldq]); if (o.c == ST) d = max(d, stq[ns % PP.stq]);
    if (d <= dispT) { d = dispT; if (dispN >= 4) { d = dispT + 1; dispN = 0; } } else dispN = 0; dispT = d; dispN++;
    if (f < d - PP.front - 12) fetch = max(fetch, d - PP.front - 12); // fetch buffer 32 entries ~ back-pressure
    double s = d + 2; if (o.r1 >= 0) s = max(s, rdy[o.r1]); if (o.r2 >= 0 && o.c != ST) s = max(s, rdy[o.r2]); if (o.r3 >= 0) s = max(s, rdy[o.r3]);
    double done; switch (o.c) {
      case DIV: if (o.occ > 0) { s = I.place(s); s = dv.place(s, o.occ); } done = s + o.lat; break;
      case FDIV: case FSQRT: s = F.place(s); s = fd.place(s, o.occ); done = s + o.lat; break;
      case FMA: case FMV: case F2I: s = F.place(s); done = s + o.lat; break;
      case MUL: s = I.place(MU.place(s)); done = s + o.lat; break;
      case LD: { s = M.place(s); done = s + o.lat; auto it = sdat.find(o.ea >> 3); if (it != sdat.end()) done = max(done, it->second + 4); break; }
      case ST: s = M.place(s); done = s + 1; if (o.r2 >= 0) done = max(done, rdy[o.r2] + 1); sdat[o.ea >> 3] = done; if (sdat.size() > 4096) sdat.clear(); break;
      case AMO: s = M.place(s); done = s + o.lat; break;
      default: s = I.place(s); done = s + o.lat; }
    if (o.rd >= 0) rdy[o.rd] = done;
    double rt = max(done + 2, lastret); if (rt <= lastret) { rt = lastret; if (++rcnt >= 4) { rt = lastret + 1; rcnt = 0; } } else rcnt = 1; lastret = rt; ret[n % PP.rob] = rt; n++;
    if (o.c == LD) ldq[nl++ % PP.ldq] = rt; if (o.c == ST) stq[ns++ % PP.stq] = rt + 2;
    if (isbr) { bool ok = pr.go(o.pc ^ (u64)extraUid * 0x9E3779B97F4A7C15ull, o.taken); if (!ok) { R.mp++; if (extraUid) R.gmp++; fetch = max(fetch, done + PP.refill); fcnt = 0; } else if (o.taken) { if (fcnt) { fetch += 1; fcnt = 0; } } }
    else if (o.taken && (o.c == JAL || o.c == JALR)) { if (fcnt) { fetch += 1; fcnt = 0; } }
    R.cyc = lastret; return done; }
};
static op mk(Cls c, float lat, int rd, int r1, int r2, u64 pc) { op o; o.pc = pc; o.c = c; o.rd = rd; o.r1 = r1; o.r2 = r2; o.r3 = -1; o.lat = lat; o.occ = 0; o.taken = false; o.npc = 0; o.ea = 0; o.uid = 0; return o; }
static u64 WARMPC = 0, MEAS = 0; static bool PERB = false; static bool OWNC = false;

static double simburst(const vector<rec> &t0, u64 warm, const map<u64, Strat> &S, map<u64, Stat> *st, u64 *mp = 0, u64 *gmp = 0) {
  vector<rec> tcut; const vector<rec> *tp = &t0;
  if (WARMPC) { size_t w = 0; for (size_t i = 1; i < t0.size(); i++) if (t0[i].pc == WARMPC) { w = i; break; }
    warm = w; size_t end = MEAS ? min(t0.size(), w + MEAS) : t0.size(); tcut.assign(t0.begin(), t0.begin() + end); tp = &tcut; }
  const vector<rec> &t = *tp;
  OC oc; ocp = OWNC ? &oc : nullptr;
  Sim s; double c0 = 0; u64 m0 = 0, g0 = 0; int lastq = -1; std::set<size_t> premerged;
  for (size_t i = 0; i < t.size(); i++) { if (i == warm) { c0 = s.R.cyc; m0 = s.R.mp; g0 = s.R.gmp; }
    op o = dec(t[i], i + 1 < t.size() ? &t[i + 1] : nullptr);
    if (premerged.count(i)) { premerged.erase(i); s.exec(mk(ALU, 1, o.rd, 61, -1, o.pc)); continue; }
    if (o.c == DIV && !((((t[i].w >> 12) & 7) >= 6))) { lastq = o.rd; }
    else if (o.rd == lastq) lastq = -1;
    if (o.c == DIV) { u32 w = t[i].w; int f3 = (w >> 12) & 7; bool w32 = (w & 0x7f) == 0x3b, mod = f3 >= 6; s64 sd; bool q0 = opd(f3, w32, t[i].a, t[i].b, sd);
      if (st && i >= warm) { auto &x = (*st)[o.pc]; x.n++; x.q0 += q0; x.lat += o.lat; }
      auto it = S.find(o.pc);
      if (it != S.end()) { const Strat &k = it->second; bool fin = false;
        if (k.zero) { o.lat = 1; o.occ = 0; s.exec(o); continue; }
        if (k.dm && mod) { // look ahead for the matching divide (same operands) a few instructions later
          size_t j = i + 1; for (; j < t.size() && j < i + 8; j++) { op q = dec(t[j], 0); if (q.c == DIV && ((t[j].w >> 12) & 7) < 6 && q.r1 == o.r1 && q.r2 == o.r2) break; if (q.rd >= 0 && (q.rd == o.r1 || q.rd == o.r2)) { j = t.size(); break; } }
          if (j < t.size() && j < i + 8) { op q = dec(t[j], 0); q.rd = 61; s.exec(q); s.exec(mk(MUL, PP.mul, o.rd, 61, o.r2, o.pc)); s.exec(mk(ALU, 1, o.rd, o.rd, o.r1, o.pc)); premerged.insert(j); continue; } }
        if (k.dm && mod && lastq >= 0) { s.exec(mk(MUL, PP.mul, o.rd, lastq, o.r2, o.pc)); s.exec(mk(ALU, 1, o.rd, o.rd, o.r1, o.pc)); continue; }
        auto br = [&](int uid, bool tk, int r1, int r2) { op b = mk(BR, 1, -1, r1, r2, o.pc); b.taken = tk; s.exec(b, uid); };
        if (k.spec) { s.exec(mk(ALU, 1, -1, -1, -1, o.pc)); bool h = sd == k.v; br(2, !h, o.r2, -1);
          if (h) { fin = true; if (k.specc) { s.exec(mk(MUL, PP.mul + 1, o.rd, o.r1, -1, o.pc)); s.exec(mk(ALU, 1, o.rd, o.rd, -1, o.pc)); if (mod) { s.exec(mk(MUL, PP.mul, o.rd, o.rd, -1, o.pc)); s.exec(mk(ALU, 1, o.rd, o.rd, o.r1, o.pc)); } }
            else s.exec(mk(ALU, 1, o.rd, o.r1, -1, o.pc)); } }
        if (!fin && k.guard) { br(1, q0, o.r1, o.r2); if (q0) { fin = true; s.exec(mk(ALU, 1, o.rd, mod ? o.r1 : -1, -1, o.pc)); } }
        if (!fin && k.fdiv) { fin = true; op a = mk(I2F, PP.i2f, 62, o.r1, -1, o.pc), b = mk(I2F, PP.i2f, 63, o.r2, -1, o.pc); double sv2 = s.rdy[62], sv3 = s.rdy[63]; s.exec(a); s.exec(b);
          op d = mk(FDIV, PP.fdiv, 62, 62, 63, o.pc); d.occ = PP.fdivocc; s.exec(d); op c = mk(F2I, PP.f2i, o.rd, 62, -1, o.pc); s.exec(c); s.rdy[62] = sv2; s.rdy[63] = sv3;
          if (mod) { s.exec(mk(MUL, PP.mul, o.rd, o.rd, o.r2, o.pc)); s.exec(mk(ALU, 1, o.rd, o.rd, o.r1, o.pc)); } }
        if (!fin) s.exec(o); continue; } }
    s.exec(o); }
  if (mp) *mp += s.R.mp - m0; if (gmp) *gmp += s.R.gmp - g0; return s.R.cyc - c0; }
static Strat parse(const string &v) { Strat k; stringstream ss(v); string t; while (getline(ss, t, '+')) { if (t == "guard") k.guard = true; else if (t == "dm") k.dm = true; else if (t == "fdiv") k.fdiv = true; else if (t == "zero") k.zero = true; else if (t.rfind("specc:", 0) == 0) { k.spec = k.specc = true; k.v = atoll(t.c_str() + 6); } else if (t.rfind("spec:", 0) == 0) { k.spec = true; k.v = atoll(t.c_str() + 5); k.specc = !(k.v > 0 && (k.v & (k.v - 1)) == 0); } } return k; }
int main(int argc, char **argv) { u64 warm = 40000; string sites; vector<string> fs; bool expo = true;
  for (int i = 1; i < argc; i++) { string a = argv[i]; if (a.rfind("warm=", 0) == 0) warm = stoull(a.substr(5)); else if (a.rfind("sites=", 0) == 0) { sites = a.substr(6); expo = false; } else if (a.rfind("ld3=", 0) == 0) PP.ld3 = stod(a.substr(4)); else if (a.rfind("ld2=", 0) == 0) PP.ld2 = stod(a.substr(4)); else if (a.rfind("refill=", 0) == 0) PP.refill = stod(a.substr(7)); else if (a.rfind("mul=", 0) == 0) PP.mul = stod(a.substr(4)); else if (a.rfind("warmpc=", 0) == 0) WARMPC = stoull(a.substr(7), 0, 16); else if (a.rfind("meas=", 0) == 0) MEAS = stoull(a.substr(5)); else if (a == "perburst") PERB = true; else if (a == "owncache") OWNC = true; else fs.push_back(a); }
  vector<vector<rec>> B; for (auto &f : fs) { FILE *p = fopen(f.c_str(), "rb"); if (!p) { perror(f.c_str()); return 1; } rec r; while (fread(&r, sizeof r, 1, p) == 1) { if (r.pc == ~0ull) B.emplace_back(); else if (!B.empty()) B.back().push_back(r); } fclose(p); }
  if (!WARMPC) while (!B.empty() && B.back().size() <= warm + 1000) B.pop_back();
  map<u64, Stat> st; double base = 0; u64 ins = 0, mp = 0; vector<double> bb; for (auto &b : B) { double c = simburst(b, warm, {}, &st, &mp); bb.push_back(c); base += c; ins += b.size() - warm; }
  u64 hotn = 0; for (auto &x : st) hotn += x.second.n; printf("bursts %zu insns %llu cycles %.0f CPI %.3f mp/ki %.2f divs %llu\n", B.size(), (unsigned long long)ins, base, base / ins, 1000.0 * mp / ins, (unsigned long long)hotn);
  if (expo) { map<u64, Strat> all; vector<pair<double, u64>> o; for (auto &x : st) { o.push_back({-x.second.lat, x.first}); all[x.first].zero = true; } sort(o.begin(), o.end());
    double za = 0; for (size_t i = 0; i < B.size(); i++) za += simburst(B[i], warm, all, 0); double tl = 0; for (auto &x : st) tl += x.second.lat;
    printf("all-divides-free cycles %.0f (%.2f%%)  div latency %.0f (%.2f%% of cycles)  exposure %.3f\n", za, 100 * (za / base - 1), tl, 100 * tl / base, (base - za) / tl);
    printf("%-10s %10s %7s %7s %9s %9s\n", "pc", "n", "q0", "avglat", "dcyc/exec", "exposure");
    for (size_t k = 0; k < o.size() && k < 14; k++) { u64 pc = o[k].second; map<u64, Strat> one; one[pc].zero = true; double z = 0; for (auto &b : B) z += simburst(b, warm, one, 0); auto &x = st[pc]; printf("%-10llx %10llu %7.3f %7.1f %9.2f %9.3f\n", (unsigned long long)pc, (unsigned long long)x.n, (double)x.q0 / x.n, x.lat / x.n, (base - z) / x.n, (base - z) / (x.lat - x.n)); } }
  else { stringstream cs(sites); string cfg; while (getline(cs, cfg, '|')) { map<u64, Strat> S; stringstream ss(cfg); string t; while (getline(ss, t, ';')) { size_t c = t.find('='); if (c == string::npos) continue; S[stoull(t.substr(0, c), 0, 16)] = parse(t.substr(c + 1)); }
      double z = 0; u64 m = 0, g = 0; double lo = 1e9, hi = 0; for (size_t i = 0; i < B.size(); i++) { double c = simburst(B[i], warm, S, 0, &m, &g); z += c; lo = min(lo, c / bb[i]); hi = max(hi, c / bb[i]); }
      if (PERB) for (size_t i = 0; i < B.size(); i++) printf("burst %zu base %.0f new %.0f\n", i, bb[i], simburst(B[i], warm, S, 0));
      u64 nx = 0; for (auto &x : S) nx += st[x.first].n; printf("%-60s dcyc_per_div %.3f cycles %.0f ratio %.4f [burst %.3f..%.3f] saved/listed-exec %.2f  mp %+lld guard-mp %llu\n", cfg.c_str(), (z - base) / (double)max<u64>(1, [&]{u64 h=0; for (auto &x : st) h += x.second.n; return h;}()), z, z / base, lo, hi, nx ? (base - z) / nx : 0.0, (long long)m - (long long)mp, (unsigned long long)g); } } }
