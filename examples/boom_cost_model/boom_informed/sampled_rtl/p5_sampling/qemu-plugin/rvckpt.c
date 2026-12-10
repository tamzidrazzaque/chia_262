/*
 * rvckpt: QEMU (>= 9.2) linux-user plugin for riscv64 that
 *   - counts guest instructions exactly (per executed TB),
 *   - optionally emits SimPoint-style basic-block vectors every `interval` instructions,
 *   - logs every syscall with the instruction count at which it happened,
 *   - tracks the guest address space (ELF segments, brk heap, mmaps, stack, vDSO) and open files,
 *   - at each requested instruction count dumps an architectural checkpoint:
 *       <out>/ckpt_<k>/meta.txt  (icount, pc, x/f registers, fcsr, regions, fds)
 *       <out>/ckpt_<k>/pages.bin (records: u64 vaddr, 4096 bytes; non-zero pages only)
 *
 * Checkpoints are taken at the start of the first translation block whose execution would cross
 * the requested count, so the recorded icount is exact and <= the request by less than one TB.
 *
 * Arguments (key=value): out=DIR (required), interval=N (BBV interval, 0 = off),
 *   targets=FILE (one decimal instruction count per line, ascending), maxpages=N (abort a dump
 *   above this many non-zero pages, default 65536 = 256 MiB).
 *
 * Contains no SPEC material.  SPDX-License-Identifier: GPL-2.0-or-later (links against QEMU API).
 */
#include <glib.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
#include <qemu-plugin.h>

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

#define PG 4096ULL
#define TH (1ULL << 62)

typedef struct { uint64_t count; uint64_t trig; uint64_t bbvc; } Vcpu;
typedef struct { uint64_t vaddr; struct qemu_plugin_scoreboard *cnt; unsigned idx; unsigned n; uint64_t pc; uint64_t tot; } Bb;
typedef struct { uint64_t lo, hi; char kind[8]; } Region;
typedef struct { int fd; char path[1024]; uint64_t pos; int flags; } Fd;

static struct qemu_plugin_scoreboard *vcpus;
static GHashTable *bbs;
static char *outdir;
static uint64_t interval;
static uint64_t *targets; static size_t ntargets, tnext;
static uint64_t maxpages = 65536;
static FILE *sysf, *bbvf;
static GArray *regs_desc;          /* qemu_plugin_reg_descriptor */
static int started;
static uint64_t init_sp, stack_top, vdso, brk_lo, brk_hi;
static GArray *regions;            /* Region: elf, mmap */
static GArray *fds;                /* Fd */
static char cwd[1024];
static uint64_t sys_pending[7];
/* markers: execution counts of selected instruction addresses; every `mevery`-th hit of marker 0 is logged with
   the instruction count at the start of its TB plus the marker's offset inside the TB (exact) */
#define MAXM 16
static uint64_t mpc[MAXM], mhits[MAXM]; static int nm; static uint64_t mevery = 1000; static FILE *mf_out;
/* mall=CAP (p5 addition): every marker m is logged to markers_all.txt as "m hit icount" whenever hit % E_m == 0;
   E_m starts at 1 and doubles whenever hit >= CAP * E_m, so each marker keeps between CAP/2 and CAP points per
   level while the file stays complete for the final E_m (multiples of the final E_m were logged at every level).
   Two binaries are matched by filtering both logs to hit % max(E_m) == 0. */
static uint64_t mall_cap, mall_e[MAXM]; static FILE *ma_out;
typedef struct { int m; unsigned off; Bb *bb; } Mk;

static qemu_plugin_u64 cnt_u64(void) { return qemu_plugin_scoreboard_u64_in_struct(vcpus, Vcpu, count); }
static qemu_plugin_u64 trig_u64(void) { return qemu_plugin_scoreboard_u64_in_struct(vcpus, Vcpu, trig); }
static qemu_plugin_u64 bbvc_u64(void) { return qemu_plugin_scoreboard_u64_in_struct(vcpus, Vcpu, bbvc); }

static int rd(uint64_t a, void *buf, size_t n)
{
    GByteArray *b = g_byte_array_new();
    bool ok = qemu_plugin_read_memory_vaddr(a, b, n);
    if (ok) memcpy(buf, b->data, n);
    g_byte_array_free(b, TRUE);
    return ok ? 0 : -1;
}
static uint64_t rd64(uint64_t a) { uint64_t v = 0; rd(a, &v, 8); return v; }

static void add_region(uint64_t lo, uint64_t hi, const char *k)
{
    Region r; r.lo = lo & ~(PG - 1); r.hi = (hi + PG - 1) & ~(PG - 1);
    if (r.hi <= r.lo) return;
    snprintf(r.kind, sizeof r.kind, "%s", k);
    g_array_append_val(regions, r);
}
static void del_region(uint64_t lo, uint64_t hi)
{
    /* split/trim mmap regions overlapping [lo,hi) */
    lo &= ~(PG - 1); hi = (hi + PG - 1) & ~(PG - 1);
    for (guint i = 0; i < regions->len; i++) {
        Region *r = &g_array_index(regions, Region, i);
        if (strcmp(r->kind, "mmap") || r->hi <= lo || r->lo >= hi) continue;
        if (r->lo < lo && r->hi > hi) { Region t = *r; t.lo = hi; r->hi = lo; g_array_append_val(regions, t); }
        else if (r->lo < lo) r->hi = lo;
        else if (r->hi > hi) r->lo = hi;
        else { g_array_remove_index(regions, i); i--; }
    }
}

/* read registers into x[32], f[32], fcsr; pc */
static void read_regs(uint64_t *x, uint64_t *f, uint64_t *fcsr, uint64_t *pc)
{
    static const char *xn[32] = {"zero","ra","sp","gp","tp","t0","t1","t2","fp","s1","a0","a1","a2","a3","a4","a5",
        "a6","a7","s2","s3","s4","s5","s6","s7","s8","s9","s10","s11","t3","t4","t5","t6"};
    static const char *fn[32] = {"ft0","ft1","ft2","ft3","ft4","ft5","ft6","ft7","fs0","fs1","fa0","fa1","fa2","fa3",
        "fa4","fa5","fa6","fa7","fs2","fs3","fs4","fs5","fs6","fs7","fs8","fs9","fs10","fs11","ft8","ft9","ft10","ft11"};
    GByteArray *b = g_byte_array_new();
    memset(x, 0, 32 * 8); memset(f, 0, 32 * 8); *fcsr = 0; *pc = 0;
    for (guint i = 0; i < regs_desc->len; i++) {
        qemu_plugin_reg_descriptor *d = &g_array_index(regs_desc, qemu_plugin_reg_descriptor, i);
        g_byte_array_set_size(b, 0);
        int n = qemu_plugin_read_register(d->handle, b);
        if (n <= 0) continue;
        uint64_t v = 0; memcpy(&v, b->data, n > 8 ? 8 : n);
        if (!strcmp(d->name, "pc")) { *pc = v; continue; }
        if (!strcmp(d->name, "fcsr")) { *fcsr = v; continue; }
        if (!strcmp(d->name, "s0")) { x[8] = v; continue; }
        for (int k = 0; k < 32; k++) {
            if (!strcmp(d->name, xn[k])) x[k] = v;
            if (!strcmp(d->name, fn[k])) f[k] = v;
        }
    }
    g_byte_array_free(b, TRUE);
}

static void first_tb(void)
{
    uint64_t x[32], f[32], fcsr, pc;
    read_regs(x, f, &fcsr, &pc);
    init_sp = x[2];
    /* walk argc/argv/envp/auxv */
    uint64_t p = init_sp; uint64_t argc = rd64(p); p += 8 * (argc + 2);
    while (rd64(p)) p += 8;
    p += 8;
    uint64_t phdr = 0, phnum = 0, phent = 56;
    for (int i = 0; i < 64; i++, p += 16) {
        uint64_t t = rd64(p), v = rd64(p + 8);
        if (t == 0) break;
        if (t == 3) phdr = v; if (t == 4) phent = v; if (t == 5) phnum = v; if (t == 33) vdso = v;
    }
    for (uint64_t i = 0; i < phnum; i++) {
        uint8_t ph[64]; if (rd(phdr + i * phent, ph, 56)) break;
        uint32_t type; uint64_t va, msz; memcpy(&type, ph, 4); memcpy(&va, ph + 16, 8); memcpy(&msz, ph + 40, 8);
        if (type == 1) add_region(va, va + msz, "elf");
    }
    /* stack: probe up from sp to the top of the mapping */
    uint8_t t[8]; uint64_t a = init_sp & ~(PG - 1);
    while (rd(a, t, 1) == 0) a += PG;
    stack_top = a;
    if (vdso) { uint64_t e = vdso; while (rd(e, t, 1) == 0 && e - vdso < 64 * PG) e += PG; add_region(vdso, e, "vdso"); }
    if (!getcwd(cwd, sizeof cwd)) cwd[0] = 0;
    fprintf(sysf, "# start pc=0x%" PRIx64 " sp=0x%" PRIx64 " stack_top=0x%" PRIx64 " vdso=0x%" PRIx64 " cwd=%s\n",
            pc, init_sp, stack_top, vdso, cwd);
}

static int is_zero(const uint8_t *p) { for (int i = 0; i < (int)PG; i++) if (p[i]) return 0; return 1; }

static void dump(uint64_t icount, uint64_t tbpc)
{
    uint64_t x[32], f[32], fcsr, pc;
    read_regs(x, f, &fcsr, &pc);
    char dir[2048]; snprintf(dir, sizeof dir, "%s/ckpt_%" PRIu64, outdir, icount);
    mkdir(dir, 0700);
    char fnm[2100]; snprintf(fnm, sizeof fnm, "%s/pages.bin", dir);
    FILE *pf = fopen(fnm, "wb");
    snprintf(fnm, sizeof fnm, "%s/meta.txt", dir);
    FILE *mf = fopen(fnm, "w");
    /* the stack region: probe down from the current sp */
    uint8_t t[8]; uint64_t lo = x[2] & ~(PG - 1);
    while (lo > PG && rd(lo - PG, t, 1) == 0 && stack_top - lo < (64ULL << 20)) lo -= PG;
    GArray *all = g_array_new(FALSE, FALSE, sizeof(Region));
    for (guint i = 0; i < regions->len; i++) g_array_append_val(all, g_array_index(regions, Region, i));
    Region s = { lo, stack_top, "stack" }; g_array_append_val(all, s);
    if (brk_hi > brk_lo) { Region b = { brk_lo & ~(PG - 1), (brk_hi + PG - 1) & ~(PG - 1), "brk" }; g_array_append_val(all, b); }
    fprintf(mf, "icount %" PRIu64 "\npc 0x%" PRIx64 "\nenvpc 0x%" PRIx64 "\nfcsr 0x%" PRIx64 "\n", icount, tbpc, pc, fcsr);
    for (int i = 0; i < 32; i++) fprintf(mf, "x%d 0x%" PRIx64 "\n", i, x[i]);
    for (int i = 0; i < 32; i++) fprintf(mf, "f%d 0x%" PRIx64 "\n", i, f[i]);
    fprintf(mf, "brk 0x%" PRIx64 " 0x%" PRIx64 "\n", brk_lo, brk_hi);
    uint8_t *buf = g_malloc(PG);
    uint64_t nz = 0, nzero = 0, nmiss = 0;
    for (guint i = 0; i < all->len; i++) {
        Region *r = &g_array_index(all, Region, i);
        fprintf(mf, "region %s 0x%" PRIx64 " 0x%" PRIx64 "\n", r->kind, r->lo, r->hi);
        for (uint64_t a = r->lo; a < r->hi; a += PG) {
            if (rd(a, buf, PG)) { nmiss++; continue; }
            if (is_zero(buf)) { nzero++; continue; }
            if (nz >= maxpages) continue;
            fwrite(&a, 8, 1, pf); fwrite(buf, PG, 1, pf); nz++;
        }
    }
    for (guint i = 0; i < fds->len; i++) {
        Fd *d = &g_array_index(fds, Fd, i);
        fprintf(mf, "fd %d 0x%x %" PRIu64 " %s\n", d->fd, d->flags, d->pos, d->path);
    }
    fprintf(mf, "pages_nonzero %" PRIu64 "\npages_zero %" PRIu64 "\npages_unmapped %" PRIu64 "\n", nz, nzero, nmiss);
    if (nz >= maxpages) fprintf(mf, "TRUNCATED maxpages=%" PRIu64 "\n", maxpages);
    fclose(pf); fclose(mf); g_free(buf); g_array_free(all, TRUE);
    fprintf(sysf, "# ckpt icount=%" PRIu64 " pc=0x%" PRIx64 " pages=%" PRIu64 "\n", icount, tbpc, nz);
    fflush(sysf);
}

static void tb_cond(unsigned int vcpu_index, void *udata)
{
    Bb *bb = udata;
    Vcpu *v = qemu_plugin_scoreboard_find(vcpus, vcpu_index);
    uint64_t before = v->count - bb->n;
    if (!started) { started = 1; first_tb(); }
    while (tnext < ntargets && targets[tnext] <= v->count) {
        dump(before, bb->pc);
        tnext++;
    }
    v->trig = tnext < ntargets ? TH - targets[tnext] + v->count : 0;
}

static void bbv_exec(unsigned int vcpu_index, void *udata)
{
    Vcpu *v = qemu_plugin_scoreboard_find(vcpus, vcpu_index);
    GHashTableIter it; void *val;
    v->bbvc -= interval;
    fputc('T', bbvf);
    g_hash_table_iter_init(&it, bbs);
    while (g_hash_table_iter_next(&it, NULL, &val)) {
        Bb *bb = val; uint64_t c = qemu_plugin_u64_get(qemu_plugin_scoreboard_u64(bb->cnt), vcpu_index);
        if (!c) continue;
        bb->tot += c;
        fprintf(bbvf, ":%u:%" PRIu64 " ", bb->idx + 1, c);
        qemu_plugin_u64_set(qemu_plugin_scoreboard_u64(bb->cnt), vcpu_index, 0);
    }
    fputc('\n', bbvf);
}

static void mark_exec(unsigned int vcpu_index, void *udata)
{
    Mk *k = udata;
    Vcpu *v = qemu_plugin_scoreboard_find(vcpus, vcpu_index);
    uint64_t h = ++mhits[k->m];
    if (k->m == 0 && h % mevery == 0)
        fprintf(mf_out, "%" PRIu64 " %" PRIu64 "\n", h, v->count - k->bb->n + k->off);
    if (ma_out) {
        if (h >= mall_cap * mall_e[k->m]) mall_e[k->m] *= 2;
        if (h % mall_e[k->m] == 0)
            fprintf(ma_out, "%d %" PRIu64 " %" PRIu64 "\n", k->m, h, v->count - k->bb->n + k->off);
    }
}

static void tb_trans(qemu_plugin_id_t id, struct qemu_plugin_tb *tb)
{
    uint64_t n = qemu_plugin_tb_n_insns(tb), va = qemu_plugin_tb_vaddr(tb);
    /* key BBs by (vaddr, n) so that re-translations of different length are distinct */
    uint64_t key = va ^ (n << 56);
    Bb *bb = g_hash_table_lookup(bbs, &key);
    if (!bb) {
        bb = g_new0(Bb, 1); bb->vaddr = key; bb->pc = va; bb->n = n; bb->idx = g_hash_table_size(bbs);
        bb->cnt = qemu_plugin_scoreboard_new(sizeof(uint64_t));
        g_hash_table_replace(bbs, &bb->vaddr, bb);
    }
    /* store the real pc for the callback */
    Bb *cb = bb;
    qemu_plugin_register_vcpu_tb_exec_inline_per_vcpu(tb, QEMU_PLUGIN_INLINE_ADD_U64, cnt_u64(), n);
    qemu_plugin_register_vcpu_tb_exec_inline_per_vcpu(tb, QEMU_PLUGIN_INLINE_ADD_U64, trig_u64(), n);
    if (interval) {
        qemu_plugin_register_vcpu_tb_exec_inline_per_vcpu(tb, QEMU_PLUGIN_INLINE_ADD_U64, bbvc_u64(), n);
        qemu_plugin_register_vcpu_tb_exec_inline_per_vcpu(tb, QEMU_PLUGIN_INLINE_ADD_U64,
                                                           qemu_plugin_scoreboard_u64(bb->cnt), n);
        qemu_plugin_register_vcpu_tb_exec_cond_cb(tb, bbv_exec, QEMU_PLUGIN_CB_NO_REGS, QEMU_PLUGIN_COND_GE,
                                                  bbvc_u64(), interval, NULL);
    }
    qemu_plugin_register_vcpu_tb_exec_cond_cb(tb, tb_cond, QEMU_PLUGIN_CB_R_REGS, QEMU_PLUGIN_COND_GE,
                                              trig_u64(), TH, cb);
    if (nm) {
        for (size_t i = 0; i < n; i++) {
            struct qemu_plugin_insn *in = qemu_plugin_tb_get_insn(tb, i);
            uint64_t a = qemu_plugin_insn_vaddr(in);
            for (int m = 0; m < nm; m++) if (a == mpc[m]) {
                Mk *k = g_new0(Mk, 1); k->m = m; k->off = i; k->bb = bb;
                qemu_plugin_register_vcpu_insn_exec_cb(in, mark_exec, QEMU_PLUGIN_CB_NO_REGS, k);
            }
        }
    }
    (void)va;
}

static void vcpu_init(qemu_plugin_id_t id, unsigned int vcpu_index)
{
    regs_desc = qemu_plugin_get_registers();
    Vcpu *v = qemu_plugin_scoreboard_find(vcpus, vcpu_index);
    v->trig = TH; /* fire on the very first TB (records the start state) */
}

static void sys_cb(qemu_plugin_id_t id, unsigned int vcpu_index, int64_t num, uint64_t a1, uint64_t a2,
                   uint64_t a3, uint64_t a4, uint64_t a5, uint64_t a6, uint64_t a7, uint64_t a8)
{
    sys_pending[0] = num; sys_pending[1] = a1; sys_pending[2] = a2; sys_pending[3] = a3;
    sys_pending[4] = a4; sys_pending[5] = a5; sys_pending[6] = a6;
}

static Fd *find_fd(int fd)
{
    for (guint i = 0; i < fds->len; i++) if (g_array_index(fds, Fd, i).fd == fd) return &g_array_index(fds, Fd, i);
    return NULL;
}

static void sys_ret_cb(qemu_plugin_id_t id, unsigned int vcpu_idx, int64_t num, int64_t ret)
{
    Vcpu *v = qemu_plugin_scoreboard_find(vcpus, vcpu_idx);
    uint64_t *a = sys_pending + 1;
    fprintf(sysf, "%" PRIu64 " %" PRId64 " 0x%" PRIx64 " 0x%" PRIx64 " 0x%" PRIx64 " %" PRId64 "\n", v->count, num,
            a[0], a[1], a[2], ret);
    switch (num) {
    case 214: /* brk */
        if (!brk_lo && a[0] == 0) brk_lo = brk_hi = ret;
        else if (ret > 0) brk_hi = ret;
        break;
    case 222: /* mmap */
        if (ret > 0 && (uint64_t)ret < (1ULL << 56)) add_region(ret, ret + a[1], "mmap");
        break;
    case 215: /* munmap */
        if (ret == 0) del_region(a[0], a[0] + a[1]);
        break;
    case 216: /* mremap */
        if (ret > 0) { del_region(a[0], a[0] + a[1]); add_region(ret, ret + a[2], "mmap"); }
        break;
    case 56: /* openat */
        if (ret >= 0) {
            Fd d = { (int)ret, "", 0, (int)a[2] }; char p[1024] = {0};
            for (int i = 0; i < 1023; i++) { if (rd(a[1] + i, p + i, 1) || !p[i]) break; }
            if (p[0] == '/' || !cwd[0]) snprintf(d.path, sizeof d.path, "%s", p);
            else snprintf(d.path, sizeof d.path, "%s/%s", cwd, p);
            Fd *o = find_fd(d.fd); if (o) *o = d; else g_array_append_val(fds, d);
        }
        break;
    case 57: /* close */
        for (guint i = 0; i < fds->len; i++) if (g_array_index(fds, Fd, i).fd == (int)a[0]) { g_array_remove_index(fds, i); break; }
        break;
    case 63: case 64: { /* read, write */
        Fd *d = find_fd((int)a[0]); if (d && ret > 0) d->pos += ret; break; }
    case 62: { Fd *d = find_fd((int)a[0]); if (d && ret >= 0) d->pos = ret; break; }
    default: break;
    }
}

static void at_exit(qemu_plugin_id_t id, void *p)
{
    Vcpu *v = qemu_plugin_scoreboard_find(vcpus, 0);
    fprintf(sysf, "# exit icount=%" PRIu64 "\n", v->count);
    for (int m = 0; m < nm; m++) fprintf(sysf, "# marker 0x%" PRIx64 " hits=%" PRIu64 "\n", mpc[m], mhits[m]);
    for (int m = 0; ma_out && m < nm; m++) fprintf(sysf, "# mall %d 0x%" PRIx64 " hits=%" PRIu64 " every=%" PRIu64 "\n", m, mpc[m], mhits[m], mall_e[m]);
    if (mf_out) fclose(mf_out);
    if (ma_out) fclose(ma_out);
    fclose(sysf);
    if (bbvf) {
        /* whole-run instruction counts per TB (idx pc n_insns insns_executed): per-function profiles */
        char fn[4096]; snprintf(fn, sizeof fn, "%s/bbmap.txt", outdir);
        FILE *f = fopen(fn, "w");
        GHashTableIter it; void *val;
        g_hash_table_iter_init(&it, bbs);
        while (f && g_hash_table_iter_next(&it, NULL, &val)) {
            Bb *bb = val;
            uint64_t c = bb->tot + qemu_plugin_u64_get(qemu_plugin_scoreboard_u64(bb->cnt), 0);
            if (c) fprintf(f, "%u 0x%" PRIx64 " %u %" PRIu64 "\n", bb->idx + 1, bb->pc, bb->n, c);
        }
        if (f) fclose(f);
        fclose(bbvf);
    }
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv)
{
    char *tfile = NULL;
    for (int i = 0; i < argc; i++) {
        g_auto(GStrv) t = g_strsplit(argv[i], "=", 2);
        if (!t[1]) return -1;
        if (!strcmp(t[0], "out")) outdir = g_strdup(t[1]);
        else if (!strcmp(t[0], "interval")) interval = g_ascii_strtoull(t[1], NULL, 10);
        else if (!strcmp(t[0], "targets")) tfile = g_strdup(t[1]);
        else if (!strcmp(t[0], "maxpages")) maxpages = g_ascii_strtoull(t[1], NULL, 10);
        else if (!strcmp(t[0], "mevery")) mevery = g_ascii_strtoull(t[1], NULL, 10);
        else if (!strcmp(t[0], "mall")) mall_cap = g_ascii_strtoull(t[1], NULL, 10);
        else if (!strcmp(t[0], "markers")) {
            g_auto(GStrv) ps = g_strsplit(t[1], ":", MAXM);
            for (int k = 0; ps[k] && nm < MAXM; k++) mpc[nm++] = g_ascii_strtoull(ps[k], NULL, 16);
        }
        else { fprintf(stderr, "rvckpt: bad option %s\n", argv[i]); return -1; }
    }
    if (!outdir) { fprintf(stderr, "rvckpt: out= required\n"); return -1; }
    mkdir(outdir, 0700);
    if (tfile) {
        FILE *f = fopen(tfile, "r"); size_t cap = 16; targets = g_new(uint64_t, cap);
        unsigned long long t;
        while (f && fscanf(f, "%llu", &t) == 1) { if (ntargets == cap) targets = g_renew(uint64_t, targets, cap *= 2); targets[ntargets++] = t; }
        if (f) fclose(f);
    }
    char fn[2048];
    snprintf(fn, sizeof fn, "%s/syscalls.txt", outdir); sysf = fopen(fn, "w");
    if (interval) { snprintf(fn, sizeof fn, "%s/bbv.txt", outdir); bbvf = fopen(fn, "w"); }
    if (nm) { snprintf(fn, sizeof fn, "%s/markers.txt", outdir); mf_out = fopen(fn, "w"); }
    if (nm && mall_cap) { snprintf(fn, sizeof fn, "%s/markers_all.txt", outdir); ma_out = fopen(fn, "w");
        for (int m = 0; m < MAXM; m++) mall_e[m] = 1; }
    bbs = g_hash_table_new(g_int64_hash, g_int64_equal);
    vcpus = qemu_plugin_scoreboard_new(sizeof(Vcpu));
    regions = g_array_new(FALSE, FALSE, sizeof(Region));
    fds = g_array_new(FALSE, FALSE, sizeof(Fd));
    qemu_plugin_register_vcpu_init_cb(id, vcpu_init);
    qemu_plugin_register_vcpu_tb_trans_cb(id, tb_trans);
    qemu_plugin_register_vcpu_syscall_cb(id, sys_cb);
    qemu_plugin_register_vcpu_syscall_ret_cb(id, sys_ret_cb);
    qemu_plugin_register_atexit_cb(id, at_exit, NULL);
    return 0;
}
