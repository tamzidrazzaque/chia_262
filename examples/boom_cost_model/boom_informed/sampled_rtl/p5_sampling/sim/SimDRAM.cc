#include <vpi_user.h>
#include <svdpi.h>
#include <stdint.h>
#include <cassert>
#include <sys/mman.h>
#include <fesvr/memif.h>
#include <fesvr/elfloader.h>

#include "mm_dramsim2.h"
#include <map>
// ---- p5-sampling FASED-like model (see mm_fased_model.inc) ----
// mm_fased_model.inc (p5-sampling): an LLC + DDR3 FR-FCFS *latency* model for the chipyard SimDRAM harness,
// written to approximate FireSim's FASED "FRFCFS16GBQuadRankLLC4MB" hardware-default settings:
//   LLC 4096 sets x 8 ways x 128 B (4 MiB), random replacement, 8 MSHRs, write-allocate (partial-block writes refill),
//   DDR3 quad-rank x 8 banks, open-page, FR-FCFS with an 8-entry window, timings in memory-clock cycles
//   (FASED defaults "sg093, x8, 2048Mb, 1 GHz": tCAS 14 tRCD 14 tRP 14 tRAS 33 tCCD 4 tCWD 10 tWR 15 tWTR 8
//   tRTP 8 tRRD 8 tFAW 25 tREFI 7800 tRFC 160), backend latency 2, address map bank@13 (3b) rank@16 (2b) row@18.
// It is NOT a port of FASED's RTL; it is an event-level approximation (one CAS per transaction, data bus
// occupancy block/16 B per cycle, LLC as a 2-cycle-occupancy server). Every parameter is a plusarg
// (+fased_<name>=V). Functional data are read at AR acceptance and written at W acceptance (ordering at acceptance),
// so only timing changes. Inlined into SimDRAM.cc because only listed resource files are copied into the build.
// Enabled with +fased; without it SimDRAM behaves exactly as upstream (mm_magic_t or +dramsim).
// Contains no SPEC material.
#include <deque>
#include <unordered_set>
#include <vector>
#include <algorithm>
#include <random>
#include <cstdio>
#include <cstdlib>
#include <string>

struct fased_cfg_t {
  long llc_sets = 4096, llc_ways = 8, llc_block = 128, llc_mshrs = 8, llc_hit = 2, llc_occ = 2, llc_on = 1;
  long tCAS = 14, tRCD = 14, tRP = 14, tRAS = 33, tCCD = 4, tCWD = 10, tWR = 15, tWTR = 8, tRTP = 8, tRRD = 8,
       tFAW = 25, tREFI = 7800, tRFC = 160, backend = 2, ranks = 4, banks = 8, bank_off = 13, rank_off = 16,
       row_off = 18, window = 8, open_page = 1, bytes_per_cycle = 16, qdepth = 8, extra = 0, stats = 1,
       ft_hit = 0;  // ft_hit=1: first touch of a block in this run counts as an LLC hit (warm-LLC bound)
};

class mm_fased_t : public mm_t {
 public:
  fased_cfg_t c;
  mm_fased_t(size_t mem_base, size_t mem_sz, size_t word_sz, size_t line_sz, backing_data_t& dat, int argc, char** argv)
      : mm_t(mem_base, mem_sz, word_sz, line_sz, dat) {
    for (int i = 1; i < argc; i++) {
      std::string a(argv[i]);
      if (a.rfind("+fased_", 0) != 0) continue;
      size_t eq = a.find('=');
      if (eq == std::string::npos) continue;
      std::string k = a.substr(7, eq - 7); long v = strtol(a.c_str() + eq + 1, 0, 0);
#define P(x) if (k == #x) c.x = v;
      P(llc_sets) P(llc_ways) P(llc_block) P(llc_mshrs) P(llc_hit) P(llc_occ) P(llc_on) P(tCAS) P(tRCD) P(tRP)
      P(tRAS) P(tCCD) P(tCWD) P(tWR) P(tWTR) P(tRTP) P(tRRD) P(tFAW) P(tREFI) P(tRFC) P(backend) P(ranks) P(banks)
      P(bank_off) P(rank_off) P(row_off) P(window) P(open_page) P(bytes_per_cycle) P(qdepth) P(extra) P(stats) P(ft_hit)
#undef P
    }
    tags.assign(c.llc_sets * c.llc_ways, ~0ULL); dirty.assign(c.llc_sets * c.llc_ways, 0);
    nb = c.ranks * c.banks; bk.assign(nb, bank_t()); racts.assign(c.ranks, std::deque<uint64_t>());
    next_ref = c.tREFI;
    fprintf(stderr, "[fased] LLC %ldx%ldx%ldB mshrs %ld hit %ld | DDR3 %ldr x %ldb tCAS %ld tRCD %ld tRP %ld tRAS %ld "
            "backend %ld window %ld open %ld extra %ld\n", c.llc_sets, c.llc_ways, c.llc_block, c.llc_mshrs, c.llc_hit,
            c.ranks, c.banks, c.tCAS, c.tRCD, c.tRP, c.tRAS, c.backend, c.window, c.open_page, c.extra);
    self = this; atexit(&mm_fased_t::dump);
  }
  static mm_fased_t* self;
  static void dump() {
    if (!self || !self->c.stats) return;
    mm_fased_t* m = self;
    fprintf(stderr, "[fased-stats] reads=%llu writes=%llu llc_rhit=%llu llc_rmiss=%llu llc_wmiss=%llu wb=%llu "
            "dram_rd=%llu dram_wr=%llu rowhit=%llu rowmiss=%llu rowempty=%llu lat_sum=%llu refresh=%llu fthit=%llu\n",
            (unsigned long long)m->n_rd, (unsigned long long)m->n_wr, (unsigned long long)m->n_rhit,
            (unsigned long long)m->n_rmiss, (unsigned long long)m->n_wmiss, (unsigned long long)m->n_wb,
            (unsigned long long)m->n_drd, (unsigned long long)m->n_dwr, (unsigned long long)m->n_rowhit,
            (unsigned long long)m->n_rowmiss, (unsigned long long)m->n_rowempty, (unsigned long long)m->lat_sum,
            (unsigned long long)m->n_ref, (unsigned long long)m->n_fthit);
  }

  virtual bool ar_ready() { return inq.size() < (size_t)c.qdepth; }
  virtual bool aw_ready() { return !store_inflight && inq.size() < (size_t)c.qdepth; }
  virtual bool w_ready() { return store_inflight; }
  virtual bool b_valid() { return !bout.empty() && bout.front().first <= now; }
  virtual uint64_t b_resp() { return 0; }
  virtual uint64_t b_id() { return b_valid() ? bout.front().second : 0; }
  virtual bool r_valid() { return !rresp.empty(); }
  virtual uint64_t r_resp() { return 0; }
  virtual uint64_t r_id() { return r_valid() ? rresp.front().id : 0; }
  virtual void* r_data() { return r_valid() ? (void*)&rresp.front().data[0] : (void*)data; }
  virtual bool r_last() { return r_valid() ? rresp.front().last : false; }

  virtual void tick(bool reset, bool ar_valid, uint64_t ar_addr, uint64_t ar_id, uint64_t ar_size, uint64_t ar_len,
                    bool aw_valid, uint64_t aw_addr, uint64_t aw_id, uint64_t aw_size, uint64_t aw_len, bool w_valid,
                    uint64_t w_strb, void* w_data, bool w_last, bool r_ready, bool b_ready) {
    bool ar_fire = !reset && ar_valid && ar_ready();
    bool aw_fire = !reset && aw_valid && aw_ready();
    bool w_fire = !reset && w_valid && w_ready();
    bool r_fire = !reset && r_valid() && r_ready;
    bool b_fire = !reset && b_valid() && b_ready;
    if (reset) { clear(); now = 0; return; }
    if (ar_fire) {
      req_t q; q.id = ar_id; q.addr = ar_addr; q.is_wr = false; q.arr = now; q.seq = seq++;
      uint64_t start = (ar_addr / word_size) * word_size;
      for (uint64_t i = 0; i <= ar_len; i++) q.beats.push_back(read(start + i * word_size));
      rd_order[ar_id].push_back(q.seq);  // AXI: same-ID read responses must return in request order
      inq.push_back(q); n_rd++;
    }
    if (aw_fire) { store_addr = aw_addr; store_id = aw_id; store_count = aw_len + 1; store_size = 1 << aw_size;
                   store_inflight = true; store_first = aw_addr; }
    if (w_fire) {
      write(store_addr, (uint8_t*)w_data, w_strb, store_size);
      store_addr += store_size;
      if (--store_count == 0) {
        store_inflight = false;
        req_t q; q.id = store_id; q.addr = store_first; q.is_wr = true; q.arr = now; q.seq = seq++;
        inq.push_back(q); n_wr++;
      }
    }
    if (b_fire) bout.pop_front();
    if (r_fire) rresp.pop_front();
    step();
    now++;
  }

 private:
  struct req_t { uint64_t id, addr, arr, seq; bool is_wr; std::vector<std::vector<char>> beats; };
  struct resp_t { uint64_t ready, seq, id, arr; std::vector<std::vector<char>> beats; };
  struct dreq_t { uint64_t addr, arr, seq; bool is_wr; int mshr; };  // DRAM transaction (one LLC block)
  struct bank_t { int64_t row = -1; uint64_t busy = 0, act = 0, pre_ok = 0, cas_ok = 0; };
  struct mshr_t { bool valid = false; uint64_t done = ~0ULL; std::vector<resp_t> waiters; };

  uint64_t now = 0, seq = 0, llc_free = 0, bus_free = 0, next_ref = 0, last_wr_data = 0;
  bool store_inflight = false; uint64_t store_addr = 0, store_id = 0, store_size = 0, store_count = 0, store_first = 0;
  std::deque<req_t> inq;
  std::deque<std::pair<uint64_t, uint64_t>> bout;  // (ready, id), kept in ready order
  std::deque<mm_rresp_t> rresp;
  std::vector<resp_t> rpend;                       // read responses waiting for their ready time
  std::deque<dreq_t> dq;                           // DRAM queue
  std::vector<mshr_t> mshrs;
  std::vector<uint64_t> tags; std::vector<char> dirty; std::unordered_set<uint64_t> touched; uint64_t n_fthit = 0;
  std::vector<bank_t> bk; std::vector<std::deque<uint64_t>> racts; int nb = 0;
  std::vector<std::pair<uint64_t, int>> dinflight;  // (done, mshr) for reads
  std::mt19937 rng{12345};
  std::map<uint64_t, std::deque<uint64_t>> rd_order;  // per-ID accepted-but-undelivered read seqs, oldest first
  uint64_t n_rd = 0, n_wr = 0, n_rhit = 0, n_rmiss = 0, n_wmiss = 0, n_wb = 0, n_drd = 0, n_dwr = 0, n_rowhit = 0,
           n_rowmiss = 0, n_rowempty = 0, lat_sum = 0, n_ref = 0;

  void clear() { rd_order.clear(); inq.clear(); bout.clear(); rresp.clear(); rpend.clear(); dq.clear(); dinflight.clear();
                 mshrs.assign(c.llc_mshrs, mshr_t()); store_inflight = false; }

  uint64_t blk(uint64_t a) { return a / c.llc_block; }
  // returns true on hit; on miss installs the block (random victim) and reports a dirty victim address
  bool llc_access(uint64_t a, bool wr, bool* wb, uint64_t* wb_addr) {
    uint64_t b = blk(a), set = b % c.llc_sets; uint64_t* t = &tags[set * c.llc_ways]; char* d = &dirty[set * c.llc_ways];
    *wb = false;
    for (int w = 0; w < c.llc_ways; w++) if (t[w] == b) { if (wr) d[w] = 1; return true; }
    int v = -1;
    for (int w = 0; w < c.llc_ways; w++) if (t[w] == ~0ULL) { v = w; break; }
    if (v < 0) { v = rng() % c.llc_ways; if (d[v]) { *wb = true; *wb_addr = t[v] * c.llc_block; } }
    t[v] = b; d[v] = wr ? 1 : 0;
    return false;
  }

  void step() {
    if (mshrs.size() != (size_t)c.llc_mshrs) mshrs.assign(c.llc_mshrs, mshr_t());
    // 0. LLC refill has priority (FASED llc_idle: can_refill first): data array busy for a block, response released
    for (size_t i = 0; i < dinflight.size(); i++) {
      if (dinflight[i].first <= now && now >= llc_free) {
        mshr_t& m = mshrs[dinflight[i].second];
        for (auto& w : m.waiters) { w.ready = now + c.backend + c.extra; rpend.push_back(std::move(w)); }
        m.waiters.clear(); m.valid = false;
        dinflight.erase(dinflight.begin() + i);
        llc_free = now + c.llc_block / word_size + 1;
        break;
      }
    }
    // 1. LLC front end, one request at a time in order (FASED state machine: idle -> mdaccess -> daccess beats);
    //    head-of-line blocks when MSHRs are full
    if (!inq.empty() && now >= llc_free) {
      req_t& q = inq.front();
      uint64_t nbeats = q.is_wr ? last_wlen / word_size : q.beats.size();
      if (!c.llc_on) {
        int m = free_mshr();
        if (m >= 0) {
          if (q.is_wr) { dq.push_back(dreq_t{q.addr, now, seq++, true, -1}); push_b(now + c.llc_hit + c.backend + c.extra, q.id); }
          else issue_miss(q, m);
          inq.pop_front(); llc_free = now + c.llc_occ;
        }
      } else {
        bool wb; uint64_t wba;
        bool hit = probe(q.addr);
        if (!hit && c.ft_hit && touched.insert(blk(q.addr)).second) { hit = true; n_fthit++; }
        else if (c.ft_hit) touched.insert(blk(q.addr));
        bool need_refill = !hit && (!q.is_wr || last_wlen < (uint64_t)c.llc_block);
        int m = need_refill ? free_mshr() : -2;
        if (m != -1) {
          llc_access(q.addr, q.is_wr, &wb, &wba);
          uint64_t occ = c.llc_occ + (hit || q.is_wr ? nbeats : 0);
          if (wb) { dq.push_back(dreq_t{wba, now, seq++, true, -1}); n_wb++; occ += c.llc_block / word_size; }
          if (q.is_wr) {
            if (!hit) n_wmiss++;
            if (need_refill) { mshrs[m].valid = true; mshrs[m].waiters.clear(); dq.push_back(dreq_t{q.addr, now, seq++, false, m}); }
            push_b(now + c.llc_occ + nbeats + c.backend + c.extra, q.id);
          } else if (hit) {
            n_rhit++;
            resp_t r{now + c.llc_hit + c.backend + c.extra, q.seq, q.id, q.arr, std::move(q.beats)};
            rpend.push_back(std::move(r));
          } else {
            n_rmiss++;
            issue_miss(q, m);
          }
          inq.pop_front(); llc_free = now + occ;
        }
      }
    }
    // 2. DRAM scheduler (FR-FCFS over the first `window` entries), refresh
    if (now >= next_ref) {
      for (auto& b : bk) { b.row = -1; b.busy = std::max(b.busy, now) + c.tRFC; }
      next_ref += c.tREFI; n_ref++;
    }
    dram_issue();
    // 4. deliver one ready read response (oldest ready; per-ID order kept by request sequence)
    if (rresp.empty() && !rpend.empty()) {
      int best = -1;
      for (size_t i = 0; i < rpend.size(); i++) {
        resp_t& r = rpend[i];
        if (r.ready > now) continue;
        // p5 fix (2026-11-28): the old check only looked at rpend, so a later same-ID LLC hit overtook an older
        // same-ID miss still waiting in an MSHR -> the TL<->AXI4 ID yanker handed data to the wrong TL source
        // (corrupted execution in +fased runs). Now only the oldest outstanding read of an ID may be delivered.
        if (rd_order[r.id].empty() || rd_order[r.id].front() != r.seq) continue;
        if (best < 0 || r.ready < rpend[best].ready || (r.ready == rpend[best].ready && r.seq < rpend[best].seq)) best = i;
      }
      if (best >= 0) {
        resp_t& r = rpend[best];
        lat_sum += now - r.arr;
        for (size_t i = 0; i < r.beats.size(); i++) rresp.push_back(mm_rresp_t(r.id, r.beats[i], i + 1 == r.beats.size()));
        rd_order[r.id].pop_front();
        rpend.erase(rpend.begin() + best);
      }
    }
  }

  uint64_t last_wlen = 64;  // L2 writebacks are full 64-B lines
  bool probe(uint64_t a) {
    uint64_t b = blk(a), set = b % c.llc_sets; uint64_t* t = &tags[set * c.llc_ways];
    for (int w = 0; w < c.llc_ways; w++) if (t[w] == b) return true;
    return false;
  }
  int free_mshr() { for (int i = 0; i < c.llc_mshrs; i++) if (!mshrs[i].valid) return i; return -1; }
  void issue_miss(req_t& q, int m) {
    mshrs[m].valid = true; mshrs[m].waiters.clear();
    mshrs[m].waiters.push_back(resp_t{~0ULL, q.seq, q.id, q.arr, std::move(q.beats)});
    dq.push_back(dreq_t{q.addr, now, seq++, false, m});
  }
  void push_b(uint64_t t, uint64_t id) {
    if (!bout.empty() && bout.back().first > t) t = bout.back().first;
    bout.push_back(std::make_pair(t, id));
  }
  void map(uint64_t a, int* bank, int* rank, int64_t* row) {
    *bank = (a >> c.bank_off) & (c.banks - 1); *rank = (a >> c.rank_off) & (c.ranks - 1); *row = a >> c.row_off;
  }
  void dram_issue() {
    if (dq.empty()) return;
    int pick = -1, lim = std::min<int>(dq.size(), c.window);
    for (int pass = 0; pass < 2 && pick < 0; pass++)
      for (int i = 0; i < lim; i++) {
        int b, r; int64_t row; map(dq[i].addr, &b, &r, &row); bank_t& B = bk[r * c.banks + b];
        if (B.busy > now) continue;
        if (pass == 0 && !(c.open_page && B.row == row)) continue;
        pick = i; break;
      }
    if (pick < 0) return;
    dreq_t d = dq[pick]; dq.erase(dq.begin() + pick);
    int b, r; int64_t row; map(d.addr, &b, &r, &row); bank_t& B = bk[r * c.banks + b];
    uint64_t tcas;
    if (c.open_page && B.row == row) { tcas = std::max(now, B.cas_ok); n_rowhit++; }
    else {
      uint64_t tact;
      if (B.row >= 0) { uint64_t tpre = std::max(std::max(now, B.act + c.tRAS), B.pre_ok); tact = tpre + c.tRP; n_rowmiss++; }
      else { tact = now; n_rowempty++; }
      std::deque<uint64_t>& ra = racts[r];
      if (!ra.empty()) tact = std::max(tact, ra.back() + c.tRRD);
      if (ra.size() >= 4) tact = std::max(tact, ra[ra.size() - 4] + c.tFAW);
      ra.push_back(tact); if (ra.size() > 4) ra.pop_front();
      B.act = tact; B.row = row; tcas = tact + c.tRCD;
    }
    uint64_t burst = std::max<long>(1, c.llc_on ? c.llc_block / c.bytes_per_cycle : line_size / c.bytes_per_cycle);
    uint64_t tdata;
    if (d.is_wr) {
      tdata = std::max(tcas + c.tCWD, bus_free); bus_free = tdata + burst; last_wr_data = bus_free;
      B.pre_ok = std::max(B.pre_ok, tdata + burst + c.tWR); n_dwr++;
    } else {
      tcas = std::max(tcas, last_wr_data + c.tWTR);
      tdata = std::max(tcas + c.tCAS, bus_free); bus_free = tdata + burst;
      B.pre_ok = std::max(B.pre_ok, tcas + c.tRTP); n_drd++;
      if (d.mshr >= 0) dinflight.push_back(std::make_pair(tdata + burst, d.mshr));
    }
    B.cas_ok = tcas + c.tCCD; B.busy = tcas;  // the bank accepts its next command after this CAS
    if (!c.open_page) { B.row = -1; B.busy = std::max(B.busy, B.pre_ok) + c.tRP; }
  }
};
mm_fased_t* mm_fased_t::self = nullptr;

// ---- end p5 model ----

bool use_dramsim = false;
bool use_fased = false;  // p5: +fased selects mm_fased_t
std::string ini_dir = "dramsim2_ini";
std::string loadmem_file = "";
std::vector<std::map<long long int, backing_data_t>> backing_mem_data = {};

// TODO FIX: This doesn't properly handle striped memory across multiple channels
// The full memory range is duplicated across each channel
extern "C" void *memory_init(
                             int chip_id,
                             long long int mem_size,
                             long long int word_size,
                             long long int line_size,
                             long long int id_bits,
                             long long int clock_hz,
                             long long int mem_base,
                             int addr_bits
			     )
{
    // in xcelium, while mem_base is a 40b unsigned param, when passed into a long long int DPI variable it becomes signed.
    // mask off the upper address bits (since we enforce that only address bits worth of address space is available).
    uint64_t mem_base_mask = (1ULL << addr_bits) - 1;
    mem_base &= mem_base_mask;

    mm_t *mm;
    s_vpi_vlog_info info;

    std::string memory_ini = "DDR3_micron_64M_8B_x4_sg15.ini";
    std::string system_ini = "system.ini";
    std::string ini_dir = "dramsim2_ini";

    if (!vpi_get_vlog_info(&info))
      abort();

    for (int i = 1; i < info.argc; i++) {
      std::string arg(info.argv[i]);

      if (arg == "+dramsim")
        use_dramsim = true;
      if (arg == "+fased")
        use_fased = true;
      if (arg.find("+dramsim_ini_dir=") == 0)
        ini_dir = arg.substr(strlen("+dramsim_ini_dir="));
      if (arg.find("+loadmem=") == 0)
        loadmem_file = arg.substr(strlen("+loadmem="));
    }

    while (chip_id >= backing_mem_data.size()) {
      backing_mem_data.push_back(std::map<long long int, backing_data_t>());
    }

    if (backing_mem_data[chip_id].find(mem_base) != backing_mem_data[chip_id].end()) {
      assert(backing_mem_data[chip_id][mem_base].size == mem_size);
    } else {
      uint8_t* data = (uint8_t*) mmap(NULL, mem_size, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);

      class loadmem_memif_t : public memif_t {
      public:
        loadmem_memif_t(uint8_t* _data, size_t _start) : memif_t(nullptr), data(_data), start(_start) {}
        void write(addr_t taddr, size_t len, const void* src) override
        {
          addr_t addr = taddr - start;
          memcpy(data + addr, src, len);
        }
        void read(addr_t taddr, size_t len, void* bytes) override {
          assert(false);
        }
        endianness_t get_target_endianness() const override {
          return endianness_little;
        }
      private:
        uint8_t* data;
        size_t start;
      } loadmem_memif(data, mem_base);
      if (loadmem_file != "") {
        reg_t entry;
        load_elf(loadmem_file.c_str(), &loadmem_memif, &entry, 0);
      }

      backing_mem_data[chip_id][mem_base] = {data, mem_size};
    }

    if (use_fased)
      mm = (mm_t *) (new mm_fased_t(mem_base, mem_size, word_size, line_size,
                                    backing_mem_data[chip_id][mem_base], info.argc, info.argv));
    else if (use_dramsim)
      mm = (mm_t *) (new mm_dramsim2_t(mem_base, mem_size, word_size, line_size,
                                       backing_mem_data[chip_id][mem_base],
                                       memory_ini, system_ini, ini_dir,
                                       1 << id_bits, clock_hz));
    else
      mm = (mm_t *) (new mm_magic_t(mem_base, mem_size, word_size, line_size,
                                    backing_mem_data[chip_id][mem_base]));


    return mm;
}

extern "C" void memory_tick(
        void *channel,

        unsigned char reset,

        unsigned char ar_valid,
        unsigned char *ar_ready,
        long long int ar_addr,
        int ar_id,
        int ar_size,
        int ar_len,

        unsigned char aw_valid,
        unsigned char *aw_ready,
        long long int aw_addr,
        int aw_id,
        int aw_size,
        int aw_len,

        unsigned char w_valid,
        unsigned char *w_ready,
        int w_strb,
        const svOpenArrayHandle w_data,
        unsigned char w_last,

        unsigned char *r_valid,
        unsigned char r_ready,
        int *r_id,
        int *r_resp,
        const svOpenArrayHandle r_data,
        unsigned char *r_last,

        unsigned char *b_valid,
        unsigned char b_ready,
        int *b_id,
        int *b_resp)
{
    mm_t *mm = (mm_t *) channel;

    int w_data_bytes = svSize(w_data, 1);
    unsigned char *w_data_arr = (unsigned char *) malloc(w_data_bytes * sizeof(char));
    for (int i = 0; i < w_data_bytes; i++) {
        const unsigned char* elem_ptr = static_cast<const unsigned char*>(svGetArrElemPtr1(w_data, i));
        assert(elem_ptr != nullptr);
        w_data_arr[i] = *elem_ptr;
    }

    mm->tick(
        reset,

        ar_valid,
        ar_addr,
        ar_id,
        ar_size,
        ar_len,

        aw_valid,
        aw_addr,
        aw_id,
        aw_size,
        aw_len,

        w_valid,
        w_strb,
        w_data_arr,
        w_last,

        r_ready,
        b_ready);

    free(w_data_arr);

    *ar_ready = mm->ar_ready();
    *aw_ready = mm->aw_ready();
    *w_ready = mm->w_ready();
    *r_valid = mm->r_valid();
    *r_id = mm->r_id();
    *r_resp = mm->r_resp();

    int r_data_bytes = svSize(r_data, 1);
    #ifdef VERILATOR
        for (int i = 0; i < r_data_bytes; i++) {
            svPutBitArrElemVecVal(r_data, (const uint32_t *)(((char *) mm->r_data()) + i), i);
        }
    #else
        for (int i = 0; i < r_data_bytes; i++) {
            svPutBitArrElem(r_data, ((unsigned char *) mm->r_data())[i], i);
        }
    #endif

    *r_last = mm->r_last();
    *b_valid = mm->b_valid();
    *b_id = mm->b_id();
    *b_resp = mm->b_resp();
}
