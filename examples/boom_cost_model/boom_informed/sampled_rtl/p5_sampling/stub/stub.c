/* rvsample restore stub (M-mode, bare metal, chipyard HTIF).
 *
 * Restores a user-mode architectural checkpoint (x/f registers, fcsr, pc, Sv39 page table built by the host
 * tool) and runs it in U-mode on the RTL core.  While the user program runs, a CLINT timer interrupt samples
 * (user cycles, user instret) every `tick` cycles; cycles and instructions spent in M-mode (timer, syscall
 * emulation, demand-zero page faults, misaligned-access emulation) are accounted separately and excluded.
 * The run stops at stop_uins user instructions, at exit(), or at an event the stub cannot emulate, then prints
 * the sample series via HTIF and halts via tohost.
 *
 * Contains no SPEC material.
 */
typedef unsigned long u64;
typedef long s64;
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

volatile u64 tohost __attribute__((section(".tohost"), aligned(64)));
volatile u64 fromhost __attribute__((section(".fromhost"), aligned(64)));
static volatile u64 sysbuf[8] __attribute__((aligned(64)));

extern u64 frame[];
extern void enter_user(u64 *fr) __attribute__((noreturn));
extern u64 __cfg[];

#define CLINT_MTIMECMP ((volatile u64 *)0x2004000UL)
#define CLINT_MTIME ((volatile u64 *)0x200bff8UL)

enum { C_MAGIC, C_PC, C_FCSR, C_SATP, C_X, C_F = C_X + 32, C_POOL_LO = C_F + 32, C_POOL_HI, C_NREG, C_REG_PA,
       C_NFILE, C_FILE_PA, C_BRK_LO, C_BRK_HI, C_MMAP_NEXT, C_STOP_UINS, C_TICK, C_MAXCYC, C_MEM_END, C_FLAGS,
       C_ICOUNT, C_RTC_RATIO, C_CAPTURE, C_WARM_UINS, C_NEXCL, C_EXCL_PA, C_MEAS_UINS };

#define F_FD 0
#define F_PA 1
#define F_LEN 2
#define F_BASE 3
#define F_POS 4
#define F_FLAGS 5
#define F_SIZE 6
#define F_NAME 7
#define F_OPEN 8   /* stub-side: currently open */
#define F_NW 9

static inline u64 rd_mcycle(void) { u64 v; asm volatile("csrr %0, mcycle" : "=r"(v)); return v; }
static inline u64 rd_minstret(void) { u64 v; asm volatile("csrr %0, minstret" : "=r"(v)); return v; }
#define CSRR(name) ({ u64 _v; asm volatile("csrr %0, " #name : "=r"(_v)); _v; })
#define CSRW(name, v) asm volatile("csrw " #name ", %0" ::"r"((u64)(v)))

/* ---------- HTIF output ---------- */
static void htif_write(const char *s, u64 n)
{
    sysbuf[0] = 64; sysbuf[1] = 1; sysbuf[2] = (u64)s; sysbuf[3] = n;
    __sync_synchronize();
    fromhost = 0;
    tohost = (u64)sysbuf;
    while (fromhost == 0) {}
    fromhost = 0;
    __sync_synchronize();
}
static char line[8192];
static u32 lp;
static void drain(void) { if (lp) { htif_write(line, lp); lp = 0; } }
static void pc_(char c) { if (lp >= sizeof(line) - 1) drain(); line[lp++] = c; }
static void ps(const char *s) { while (*s) pc_(*s++); }
static void pu(u64 v) { char t[24]; int i = 0; do { t[i++] = '0' + (char)(v % 10); v /= 10; } while (v); while (i) pc_(t[--i]); }
static void px(u64 v) { ps("0x"); int st = 0; for (int i = 15; i >= 0; i--) { unsigned d = (v >> (4 * i)) & 15; if (d || st || !i) { st = 1; pc_((char)(d < 10 ? '0' + d : 'a' + d - 10)); } } }
static void nl(void) { pc_('\n'); if (lp > 6000) drain(); }

static void *memset_(void *d, int c, u64 n) { u8 *a = d; while (n--) *a++ = (u8)c; return d; }
void *memset(void *d, int c, unsigned long n) { return memset_(d, c, n); }
void *memcpy(void *d, const void *s, unsigned long n) { u8 *a = d; const u8 *b = s; while (n--) *a++ = *b++; return d; }

/* ---------- state ---------- */
#define MAXREG 4096
static u64 reg_lo[MAXREG], reg_hi[MAXREG];
static u64 nreg;
static u64 *files; static u64 nfile;
static u64 pool, pool_hi;
static u64 root_pa;
static u64 brk_lo, brk_hi, mmap_next;
static u64 stop_uins, tick, maxcyc, rtc_ratio, warm_uins;
static u64 next_cmp;
static u64 meas_uins, last_ucyc, last_uins;  /* adaptive sampling near window boundaries */
#ifdef RVS_HPM
/* HPM build (needs a core with >= 6 mhpmcounters, e.g. WithNPerfCounters(6)): BOOM v3 event sets
   (boom core.scala perfEvents): set 1 = {b1 branch mispredict, b2 cfi target mispredict, b3 flush, b4 branch
   resolved}, set 2 = {b0 I$ miss, b1 D$ miss, ...}; mhpmevent = set | 1 << (8 + bit). Counters count in all
   modes; the C part of the M-mode trap handler is measured and subtracted (entry/exit asm is not). */
#define NH 6
/* ev 2 was 'branch resolved' (1 | 1<<12): counted 0 on this build, replaced by DTLB miss (2 | 1<<12) */
#ifdef RVS_HPM2
/* p5 variant: {br mispredict, ITLB miss, DTLB miss, L2 TLB miss, I$ miss, D$ miss} (set 2 bits 11/12/13) */
static const u64 hpm_ev[NH] = { 1 | 1UL << 9, 2 | 1UL << 11, 2 | 1UL << 12, 2 | 1UL << 13, 2 | 1UL << 8, 2 | 1UL << 9 };
#else
static const u64 hpm_ev[NH] = { 1 | 1UL << 9, 1 | 1UL << 10, 2 | 1UL << 12, 1 | 1UL << 11, 2 | 1UL << 8, 2 | 1UL << 9 };
#endif
#define MAXS 20000
static u64 s_h[MAXS][NH], h_m[NH];
static inline void hpm_read(u64 *v)
{
    v[0] = CSRR(mhpmcounter3); v[1] = CSRR(mhpmcounter4); v[2] = CSRR(mhpmcounter5);
    v[3] = CSRR(mhpmcounter6); v[4] = CSRR(mhpmcounter7); v[5] = CSRR(mhpmcounter8);
}
#else
#define MAXS 60000
#endif
static u64 s_cyc[MAXS], s_ins[MAXS], s_pc[MAXS];
static u64 ns;
static u64 n_timer, n_sys, n_pf, n_mis, n_unk, n_ill;
static u64 out_bytes;
static char cap[4096]; static u64 ncap, capmax;
static u64 sys_hist[512];

/* ---------- Sv39 ---------- */
#define PTE_V 1
#define PTE_R 2
#define PTE_W 4
#define PTE_X 8
#define PTE_U 16
#define PTE_A 64
#define PTE_D 128
static u64 alloc_page(void)
{
    if (pool + 4096 > pool_hi) return 0;
    u64 p = pool; pool += 4096;
    u64 *q = (u64 *)p; for (int i = 0; i < 512; i++) q[i] = 0;
    return p;
}
/* returns pointer to leaf PTE (allocating intermediate tables if alloc) */
static u64 *walk(u64 va, int alloc)
{
    u64 *t = (u64 *)root_pa;
    for (int lvl = 2; lvl > 0; lvl--) {
        u64 idx = (va >> (12 + 9 * lvl)) & 511;
        u64 e = t[idx];
        if (!(e & PTE_V)) {
            if (!alloc) return 0;
            u64 np = alloc_page(); if (!np) return 0;
            t[idx] = ((np >> 12) << 10) | PTE_V;
            e = t[idx];
        }
        t = (u64 *)((e >> 10) << 12);
    }
    return &t[(va >> 12) & 511];
}
static u64 va2pa(u64 va)
{
    u64 *p = walk(va, 0);
    if (!p || !(*p & PTE_V)) return 0;
    return ((*p >> 10) << 12) | (va & 4095);
}
static u64 *excl; static u64 nexcl; static int missing;
static int is_excluded(u64 va)
{
    u64 p = va & ~4095UL, lo = 0, hi = nexcl;
    while (lo < hi) { u64 m = (lo + hi) / 2; if (excl[m] < p) lo = m + 1; else hi = m; }
    return lo < nexcl && excl[lo] == p;
}
static int in_region(u64 va)
{
    if (va >= brk_lo && va < ((brk_hi + 4095) & ~4095UL)) return 1;
    for (u64 i = 0; i < nreg; i++) if (va >= reg_lo[i] && va < reg_hi[i]) return 1;
    return 0;
}
static int demand_map(u64 va)
{
    if (!in_region(va)) return 0;
    if (nexcl && is_excluded(va)) { missing = 1; return 0; }
    u64 *p = walk(va, 1); if (!p) return 0;
    if (*p & PTE_V) return 1;            /* raced / already mapped */
    u64 np = alloc_page(); if (!np) return 0;
    *p = ((np >> 12) << 10) | PTE_V | PTE_R | PTE_W | PTE_X | PTE_U | PTE_A | PTE_D;
    asm volatile("sfence.vma %0, zero" ::"r"(va) : "memory");
    return 1;
}
/* user memory access through the page table (maps demand-zero pages as needed) */
static int ucopy_in(void *dst, u64 va, u64 n)
{
    u8 *d = dst;
    while (n) {
        u64 pa = va2pa(va);
        if (!pa) { if (!demand_map(va)) return -1; pa = va2pa(va); }
        u64 c = 4096 - (va & 4095); if (c > n) c = n;
        memcpy(d, (void *)pa, c); d += c; va += c; n -= c;
    }
    return 0;
}
static int ucopy_out(u64 va, const void *src, u64 n)
{
    const u8 *s = src;
    while (n) {
        u64 pa = va2pa(va);
        if (!pa) { if (!demand_map(va)) return -1; pa = va2pa(va); }
        u64 c = 4096 - (va & 4095); if (c > n) c = n;
        memcpy((void *)pa, s, c); s += c; va += c; n -= c;
    }
    return 0;
}

/* ---------- finish ---------- */
enum { R_STOP = 0, R_EXIT, R_SYSCALL, R_FAULT, R_TRAP, R_MAXCYC, R_FILE, R_POOL, R_SAMPLES, R_MISSING };
static const char *rname[] = {"stop", "exit", "unsupported_syscall", "segv", "trap", "maxcyc", "file_window", "pool", "samples", "missing_page"};

static void finish(u64 *fr, int reason, u64 code)
{
    u64 c = fr[32], i = fr[33];
    u64 ucyc = c - fr[35], uins = i - 4 - fr[34];
    ps("RVS-BEGIN icount="); pu(__cfg[C_ICOUNT]); ps(" rtc_ratio="); pu(rtc_ratio); ps(" tick="); pu(tick);
    ps(" marchid="); pu(CSRR(marchid)); nl();
#ifdef RVS_HPM
    ps("HPM ev"); for (int e = 0; e < NH; e++) { pc_(' '); px(hpm_ev[e]); } nl();
    for (u64 k = 0; k < ns; k++) { ps("S "); pu(s_cyc[k]); pc_(' '); pu(s_ins[k]); pc_(' '); px(s_pc[k]);
        for (int e = 0; e < NH; e++) { pc_(' '); pu(s_h[k][e]); } nl(); }
#else
    for (u64 k = 0; k < ns; k++) { ps("S "); pu(s_cyc[k]); pc_(' '); pu(s_ins[k]); pc_(' '); px(s_pc[k]); nl(); }
#endif
    ps("S "); pu(ucyc); pc_(' '); pu(uins); pc_(' '); px(CSRR(mepc)); nl();
#ifdef RVS_REGS
    ps("REGS"); for (int k = 1; k < 32; k++) { pc_(' '); px(fr[k]); } nl();
#endif
    for (int k = 0; k < 512; k++) if (sys_hist[k]) { ps("SYS "); pu(k); pc_(' '); pu(sys_hist[k]); nl(); }
    if (ncap) {
        ps("OUT ");
        for (u64 k = 0; k < ncap; k++) { char ch = cap[k]; if (ch == '\n') ps("\\n"); else if (ch == '\\') ps("\\\\"); else if (ch >= 32 && ch < 127) pc_(ch); else pc_('?'); }
        nl();
    }
    ps("RVS-END reason="); ps(rname[reason]); ps(" code="); pu(code);
    ps(" ucyc="); pu(ucyc); ps(" uins="); pu(uins); ps(" mcyc="); pu(fr[35]); ps(" mins="); pu(fr[34]);
    ps(" timer="); pu(n_timer); ps(" sys="); pu(n_sys); ps(" pf="); pu(n_pf); ps(" mis="); pu(n_mis); ps(" ill="); pu(n_ill);
    ps(" out_bytes="); pu(out_bytes); ps(" mcause="); pu(CSRR(mcause)); ps(" mepc="); px(CSRR(mepc)); ps(" mtval="); px(CSRR(mtval));
    ps(" pool_used="); pu((pool - __cfg[C_POOL_LO]) >> 12); ps(" a7="); pu(fr[17]);
    nl(); drain();
    tohost = 1;   /* exit code 0 */
    for (;;) {}
}

/* ---------- syscall emulation ---------- */
#define EBADF 9
#define ENOENT 2
#define ENOSYS 38
#define ENOTTY 25
#define EINVAL 22
static u64 *file_of(s64 fd)
{
    for (u64 k = 0; k < nfile; k++) if (files[k * F_NW + F_OPEN] && (s64)files[k * F_NW + F_FD] == fd) return &files[k * F_NW];
    return 0;
}
static int file_read(u64 *fr, u64 *f, u64 buf, u64 n, u64 off, int adv)
{
    u64 pos = off;
    if (pos >= f[F_SIZE]) return 0;
    if (pos + n > f[F_SIZE]) n = f[F_SIZE] - pos;
    if (pos < f[F_BASE] || pos + n > f[F_BASE] + f[F_LEN]) finish(fr, R_FILE, pos);
    if (ucopy_out(buf, (void *)(f[F_PA] + (pos - f[F_BASE])), n)) finish(fr, R_FAULT, buf);
    if (adv) f[F_POS] = pos + n;
    return (int)n;
}
static u64 now_ns(void) { return rd_mcycle(); }   /* 1 cycle == 1 ns (nominal 1 GHz) */

static int streq(const char *a, const char *b) { while (*a && *a == *b) a++, b++; return *a == *b; }
static const char *basename_(const char *p) { const char *b = p; while (*p) { if (*p == '/') b = p + 1; p++; } return b; }

static s64 do_syscall(u64 *fr)
{
    u64 n = fr[17], a0 = fr[10], a1 = fr[11], a2 = fr[12], a3 = fr[13];
    n_sys++; sys_hist[n & 511]++;
    switch (n) {
    case 63: { /* read */
        u64 *f = file_of((s64)a0);
        if (!f) return (s64)a0 <= 2 ? 0 : -EBADF;
        return file_read(fr, f, a1, a2, f[F_POS], 1);
    }
    case 67: { u64 *f = file_of((s64)a0); if (!f) return -EBADF; return file_read(fr, f, a1, a2, a3, 0); }
    case 65: { /* readv */
        u64 *f = file_of((s64)a0); if (!f) return (s64)a0 <= 2 ? 0 : -EBADF;
        s64 tot = 0;
        for (u64 k = 0; k < a2; k++) { u64 iov[2]; if (ucopy_in(iov, a1 + 16 * k, 16)) finish(fr, R_FAULT, a1);
            int r = file_read(fr, f, iov[0], iov[1], f[F_POS], 1); tot += r; if ((u64)r < iov[1]) break; }
        return tot;
    }
    case 64: { /* write */
        if (a0 == 1 && ncap < capmax) { u64 c = a2; if (c > capmax - ncap) c = capmax - ncap; ucopy_in(cap + ncap, a1, c); ncap += c; }
        out_bytes += a2; return (s64)a2;
    }
    case 66: { /* writev */
        s64 tot = 0;
        for (u64 k = 0; k < a2; k++) { u64 iov[2]; if (ucopy_in(iov, a1 + 16 * k, 16)) finish(fr, R_FAULT, a1);
            if (a0 == 1 && ncap < capmax) { u64 c = iov[1]; if (c > capmax - ncap) c = capmax - ncap; ucopy_in(cap + ncap, iov[0], c); ncap += c; }
            tot += iov[1]; }
        out_bytes += tot; return tot;
    }
    case 62: { /* lseek */
        u64 *f = file_of((s64)a0); if (!f) return -EBADF;
        s64 p = (s64)a1; if (a2 == 1) p += f[F_POS]; else if (a2 == 2) p += f[F_SIZE];
        if (p < 0) return -EINVAL; f[F_POS] = p; return p;
    }
    case 56: { /* openat: only files embedded by the host tool */
        char path[512]; for (int k = 0; k < 511; k++) { if (ucopy_in(&path[k], a1 + k, 1)) finish(fr, R_FAULT, a1); if (!path[k]) break; } path[511] = 0;
        for (u64 k = 0; k < nfile; k++) {
            u64 *f = &files[k * F_NW];
            if (f[F_OPEN] || !f[F_NAME]) continue;
            if (streq(basename_((const char *)f[F_NAME]), basename_(path))) {
                s64 fd = 3; while (file_of(fd)) fd++;
                f[F_FD] = fd; f[F_OPEN] = 1; f[F_POS] = 0; return fd;
            }
        }
        if ((a2 & 3) != 0) { /* write-only/rdwr output files: give a sink fd */ return 100 + (s64)n_sys % 100; }
        finish(fr, R_SYSCALL, n);
        return 0;
    }
    case 57: { u64 *f = file_of((s64)a0); if (f) f[F_OPEN] = 0; return 0; }
    case 79: case 80: { /* newfstatat / fstat */
        u64 st[16]; memset(st, 0, sizeof st);
        s64 fd = n == 80 ? (s64)a0 : -1;
        u64 sa = n == 80 ? a1 : a2;
        u64 *f = fd >= 0 ? file_of(fd) : 0;
        if (f) { ((u32 *)st)[4] = 0100644; st[6] = f[F_SIZE]; ((u32 *)st)[14] = 4096; st[8] = (f[F_SIZE] + 511) / 512; }
        else if (fd >= 0 && fd <= 2) { ((u32 *)st)[4] = 020620; ((u32 *)st)[14] = 1024; }
        else if (n == 79) finish(fr, R_SYSCALL, n);
        else return -EBADF;
        if (ucopy_out(sa, st, 128)) finish(fr, R_FAULT, sa);
        return 0;
    }
    case 214: { /* brk */
        if (a0 == 0 || a0 < brk_lo) return (s64)brk_hi;
        /* release: unmap nothing; grow: pages are demand-zero */
        brk_hi = a0; return (s64)a0;
    }
    case 222: { /* mmap */
        s64 fd = (s64)fr[14];
        if (fd != -1 || !(fr[13] & 0x20)) finish(fr, R_SYSCALL, n);
        u64 len = (a1 + 4095) & ~4095UL;
        if ((fr[13] & 0x10) && a0) { /* MAP_FIXED */ if (nreg < MAXREG) { reg_lo[nreg] = a0; reg_hi[nreg++] = a0 + len; } return (s64)a0; }
        mmap_next -= len;
        if (nreg < MAXREG) { reg_lo[nreg] = mmap_next; reg_hi[nreg++] = mmap_next + len; }
        return (s64)mmap_next;
    }
    case 215: case 226: case 233: return 0;  /* munmap (pages stay mapped), mprotect, madvise */
    case 216: finish(fr, R_SYSCALL, n); return 0;
    case 113: { /* clock_gettime */
        u64 t = now_ns(); u64 ts[2] = { t / 1000000000UL, t % 1000000000UL };
        if (ucopy_out(a1, ts, 16)) finish(fr, R_FAULT, a1); return 0;
    }
    case 169: { u64 t = now_ns(); u64 tv[2] = { t / 1000000000UL, (t % 1000000000UL) / 1000 }; if (a0 && ucopy_out(a0, tv, 16)) finish(fr, R_FAULT, a0); return 0; }
    case 153: { u64 t = now_ns() / 10000000UL; if (a0) { u64 tm[4] = { t, 0, 0, 0 }; ucopy_out(a0, tm, 32); } return (s64)t; }
    case 165: { u64 ru[18]; memset(ru, 0, sizeof ru); u64 t = now_ns(); ru[0] = t / 1000000000UL; ru[1] = (t % 1000000000UL) / 1000; ucopy_out(a1, ru, 144); return 0; }
    case 93: case 94: finish(fr, R_EXIT, a0); return 0;
    case 29: return -ENOTTY;
    case 96: return 1;            /* set_tid_address */
    case 99: case 293: case 258: return -ENOSYS; /* set_robust_list, rseq, riscv_hwprobe */
    case 134: case 135: case 98: return 0; /* rt_sigaction, rt_sigprocmask, futex */
    case 172: case 178: return 1;  /* getpid, gettid */
    case 174: case 175: case 176: case 177: return 0;
    case 160: { char u[390]; memset(u, 0, sizeof u); memcpy(u, "Linux", 5); memcpy(u + 65, "rvs", 3); memcpy(u + 130, "6.0.0", 5); memcpy(u + 260, "riscv64", 7); ucopy_out(a0, u, 390); return 0; }
    case 261: { if (a3) { u64 rl[2] = { ~0UL, ~0UL }; if (a1 == 3) { rl[0] = 8UL << 20; } ucopy_out(a3, rl, 16); } return 0; }
    case 278: { u64 x = 0x9E3779B97F4A7C15UL ^ rd_mcycle(); for (u64 k = 0; k < a1; k++) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; u8 b = (u8)x; ucopy_out(a0 + k, &b, 1); } return (s64)a1; }
    case 78: return -ENOENT;      /* readlinkat */
    case 179: { u64 si[14]; memset(si, 0, sizeof si); si[1] = 256UL << 20; ucopy_out(a0, si, 112); return 0; }
    case 25: return 0;            /* fcntl */
    case 48: return -ENOENT;      /* faccessat */
    case 17: { const char *c = "/"; ucopy_out(a0, c, 2); return 2; } /* getcwd */
    default: n_unk++; finish(fr, R_SYSCALL, n);
    }
    return -ENOSYS;
}

/* ---------- misaligned load/store emulation ---------- */
static u64 *xreg(u64 *fr, int r) { return &fr[r]; }
static u64 freg_get(int r)
{
    u64 v;
#define FG(n) case n: asm volatile("fmv.x.d %0, f" #n : "=r"(v)); break;
    switch (r) { FG(0) FG(1) FG(2) FG(3) FG(4) FG(5) FG(6) FG(7) FG(8) FG(9) FG(10) FG(11) FG(12) FG(13) FG(14) FG(15)
                 FG(16) FG(17) FG(18) FG(19) FG(20) FG(21) FG(22) FG(23) FG(24) FG(25) FG(26) FG(27) FG(28) FG(29) FG(30) FG(31) default: v = 0; }
    return v;
}
static void freg_set(int r, u64 v)
{
#define FS(n) case n: asm volatile("fmv.d.x f" #n ", %0" ::"r"(v)); break;
    switch (r) { FS(0) FS(1) FS(2) FS(3) FS(4) FS(5) FS(6) FS(7) FS(8) FS(9) FS(10) FS(11) FS(12) FS(13) FS(14) FS(15)
                 FS(16) FS(17) FS(18) FS(19) FS(20) FS(21) FS(22) FS(23) FS(24) FS(25) FS(26) FS(27) FS(28) FS(29) FS(30) FS(31) }
}
/* decode load/store: returns 0 if not handled.  isld, width, sign, isfp, rd/rs2, addr, ilen */
static int emulate_misaligned(u64 *fr)
{
    u64 epc = CSRR(mepc), addr = CSRR(mtval);
    u16 h0, h1; if (ucopy_in(&h0, epc, 2)) return 0;
    u32 ins; int ilen;
    if ((h0 & 3) == 3) { if (ucopy_in(&h1, epc + 2, 2)) return 0; ins = h0 | ((u32)h1 << 16); ilen = 4; } else { ins = h0; ilen = 2; }
    int ld = 0, w = 0, sg = 0, fp = 0, r = 0;
    if (ilen == 4) {
        u32 op = ins & 0x7f, f3 = (ins >> 12) & 7;
        if (op == 0x03) { ld = 1; r = (ins >> 7) & 31; w = 1 << (f3 & 3); sg = !(f3 & 4); }
        else if (op == 0x23) { r = (ins >> 20) & 31; w = 1 << (f3 & 3); }
        else if (op == 0x07) { ld = 1; fp = 1; r = (ins >> 7) & 31; w = f3 == 2 ? 4 : 8; }
        else if (op == 0x27) { fp = 1; r = (ins >> 20) & 31; w = f3 == 2 ? 4 : 8; }
        else return 0;
    } else {
        u32 q = ins & 3, f3 = (ins >> 13) & 7;
        int rdp = ((ins >> 2) & 7) + 8, rdf = (ins >> 7) & 31, rs2 = (ins >> 2) & 31;
        if (q == 0) { r = rdp;
            if (f3 == 1) { ld = 1; fp = 1; w = 8; } else if (f3 == 2) { ld = 1; w = 4; sg = 1; } else if (f3 == 3) { ld = 1; w = 8; }
            else if (f3 == 5) { fp = 1; w = 8; } else if (f3 == 6) { w = 4; } else if (f3 == 7) { w = 8; } else return 0; }
        else if (q == 2) {
            if (f3 == 1) { ld = 1; fp = 1; w = 8; r = rdf; } else if (f3 == 2) { ld = 1; w = 4; sg = 1; r = rdf; } else if (f3 == 3) { ld = 1; w = 8; r = rdf; }
            else if (f3 == 5) { fp = 1; w = 8; r = rs2; } else if (f3 == 6) { w = 4; r = rs2; } else if (f3 == 7) { w = 8; r = rs2; } else return 0; }
        else return 0;
    }
    if (ld) {
        u64 v = 0; if (ucopy_in(&v, addr, w)) return 0;
        if (sg && w < 8) { int sh = 64 - 8 * w; v = (u64)(((s64)(v << sh)) >> sh); }
        if (fp) { if (w == 4) v |= 0xffffffff00000000UL; freg_set(r, v); }
        else if (r) *xreg(fr, r) = v;
    } else {
        u64 v = fp ? freg_get(r) : *xreg(fr, r);
        if (ucopy_out(addr, &v, w)) return 0;
    }
    CSRW(mepc, epc + ilen);
    return 1;
}

/* ---------- trap handler ---------- */
void trap_c(u64 *fr)
{
#ifdef RVS_HPM
    u64 h_in[NH]; hpm_read(h_in);
#endif
    u64 cause = CSRR(mcause);
    if ((s64)cause < 0) {
        if ((cause & 0xff) == 7) {
            n_timer++;
            u64 ucyc = fr[32] - fr[35], uins = fr[33] - 4 - fr[34];
#ifdef RVS_HPM
            if (ns < MAXS) for (int e = 0; e < NH; e++) s_h[ns][e] = h_in[e] - h_m[e];
#endif
            if (ns < MAXS) { s_cyc[ns] = ucyc; s_ins[ns] = uins; s_pc[ns] = CSRR(mepc); ns++; }
            if (stop_uins && uins >= stop_uins) finish(fr, R_STOP, 0);
            if (maxcyc && ucyc >= maxcyc) finish(fr, R_MAXCYC, 0);
            if (ns >= MAXS) finish(fr, R_SAMPLES, 0);
            u64 now = *CLINT_MTIME;
            u64 step = tick;
            /* adaptive: approach each measurement boundary (warm_uins, warm_uins+meas_uins) geometrically so that a
               sample lands within ~1 mtime tick (rtc_ratio cycles) of it */
            if (warm_uins && ucyc > last_ucyc && uins > last_uins) {
                u64 bnd[2] = { warm_uins, warm_uins + meas_uins };
                for (int b = 0; b < 2; b++) {
                    if (bnd[b] <= uins) continue;
                    u64 cyc_to = (bnd[b] - uins) * (ucyc - last_ucyc) / (uins - last_uins);
                    u64 want = cyc_to - cyc_to / 4;   /* aim at 75% of the predicted distance */
                    if (want < rtc_ratio) want = rtc_ratio;
                    if (want < step) step = want;
                    break;
                }
            }
            last_ucyc = ucyc; last_uins = uins;
            next_cmp = now + (step + rtc_ratio / 2) / rtc_ratio; if (next_cmp <= now) next_cmp = now + 1;
            *CLINT_MTIMECMP = next_cmp;
#ifdef RVS_HPM
            { u64 h_out[NH]; hpm_read(h_out); for (int e = 0; e < NH; e++) h_m[e] += h_out[e] - h_in[e]; }
#endif
            return;
        }
        finish(fr, R_TRAP, cause);
    }
    switch (cause) {
    case 8: { /* ecall from U */
        s64 r = do_syscall(fr);
        fr[10] = (u64)r;
        CSRW(mepc, CSRR(mepc) + 4);
        return;
    }
    case 12: case 13: case 15: {
        n_pf++;
        if (demand_map(CSRR(mtval))) return;
        if (missing) finish(fr, R_MISSING, CSRR(mtval));
        if (pool + 4096 > pool_hi) finish(fr, R_POOL, CSRR(mtval));
        finish(fr, R_FAULT, CSRR(mtval));
    }
    case 4: case 6: n_mis++; if (emulate_misaligned(fr)) return; finish(fr, R_TRAP, cause);
    case 2: { /* rdtime emulation */
        u64 ins = CSRR(mtval);
        if ((ins & 0xfffff07f) == 0xc0102073) { int rd = (ins >> 7) & 31; n_ill++; if (rd) fr[rd] = *CLINT_MTIME; CSRW(mepc, CSRR(mepc) + 4); return; }
        finish(fr, R_TRAP, cause);
    }
    default: finish(fr, R_TRAP, cause);
    }
}

/* ---------- entry ---------- */
static void restore_fp(const u64 *f)
{
    for (int i = 0; i < 32; i++) freg_set(i, f[i]);
}

void stub_main(void)
{
    u64 *c = __cfg;
    if (c[C_MAGIC] != 0x31544b4353565352UL) { ps("RVS-END reason=badcfg\n"); drain(); tohost = 3; for (;;) {} }
    pool = c[C_POOL_LO]; pool_hi = c[C_POOL_HI];
    nreg = c[C_NREG]; if (nreg > MAXREG - 256) nreg = MAXREG - 256;
    for (u64 i = 0; i < nreg; i++) { reg_lo[i] = ((u64 *)c[C_REG_PA])[2 * i]; reg_hi[i] = ((u64 *)c[C_REG_PA])[2 * i + 1]; }
    nfile = c[C_NFILE]; files = (u64 *)c[C_FILE_PA];
    brk_lo = c[C_BRK_LO]; brk_hi = c[C_BRK_HI]; mmap_next = c[C_MMAP_NEXT];
    stop_uins = c[C_STOP_UINS]; tick = c[C_TICK]; maxcyc = c[C_MAXCYC]; rtc_ratio = c[C_RTC_RATIO]; capmax = c[C_CAPTURE];
    warm_uins = c[C_WARM_UINS];
    nexcl = c[C_NEXCL]; excl = (u64 *)c[C_EXCL_PA]; meas_uins = c[C_MEAS_UINS];
    if (capmax > sizeof cap) capmax = sizeof cap;
    root_pa = (c[C_SATP] & ((1UL << 44) - 1)) << 12;
    /* calibrate mtime vs mcycle */
    if (!rtc_ratio) {
        u64 t0 = *CLINT_MTIME; while (*CLINT_MTIME == t0) {}
        u64 t1 = *CLINT_MTIME, c1 = rd_mcycle();
        while (*CLINT_MTIME < t1 + 4) {}
        u64 c2 = rd_mcycle(); rtc_ratio = (c2 - c1) / 4; if (!rtc_ratio) rtc_ratio = 1;
    }
    if (tick < rtc_ratio) tick = rtc_ratio;
    /* PMP: whole address space RWX for U */
    CSRW(pmpaddr0, ~0UL >> 10);
    CSRW(pmpcfg0, 0x1f);
    CSRW(medeleg, 0); CSRW(mideleg, 0);
    CSRW(mcounteren, 7); CSRW(scounteren, 7);
#ifdef RVS_HPM
    CSRW(mhpmevent3, hpm_ev[0]); CSRW(mhpmevent4, hpm_ev[1]); CSRW(mhpmevent5, hpm_ev[2]);
    CSRW(mhpmevent6, hpm_ev[3]); CSRW(mhpmevent7, hpm_ev[4]); CSRW(mhpmevent8, hpm_ev[5]);
    CSRW(mcountinhibit, 0);
    CSRW(mhpmcounter3, 0); CSRW(mhpmcounter4, 0); CSRW(mhpmcounter5, 0);
    CSRW(mhpmcounter6, 0); CSRW(mhpmcounter7, 0); CSRW(mhpmcounter8, 0);   /* Verilator: random reset values */
#endif
    CSRW(satp, c[C_SATP]);
    asm volatile("sfence.vma zero, zero" ::: "memory");
    /* mstatus: MPP=U, FS=dirty, MPIE=1 */
    u64 ms = CSRR(mstatus);
    ms &= ~(3UL << 11); ms |= (3UL << 13) | (1UL << 7);
    CSRW(mstatus, ms);
    CSRW(mepc, c[C_PC]);
    restore_fp(&c[C_F]);
    CSRW(fcsr, c[C_FCSR]);
    for (int i = 0; i < 32; i++) frame[i] = c[C_X + i];
    frame[0] = 0;
    next_cmp = *CLINT_MTIME + tick / rtc_ratio;
    *CLINT_MTIMECMP = next_cmp;
    CSRW(mie, 1UL << 7);
    enter_user(frame);
}
