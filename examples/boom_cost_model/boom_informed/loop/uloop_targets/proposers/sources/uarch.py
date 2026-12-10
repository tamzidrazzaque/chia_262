"""UarchSource: microarchitecture-aware candidates (decision-file hooks) generated from ANALYSIS FEATURES, not from a parameter
search. ctx.features (from S5: PC profile, HPM per-site rates, static divide census) must contain any of:
  hot_branches: [{key, mispredict_pki, taken_frac}]       -> bform per-site branch form (cond-add / select / force non-short-circuit)
  hot_loops:    [{key, mean_trip, hot_frac, mispredict_pki}] -> per-loop runtime-unroll veto/factor (TAGE-aware: loop-exit mispredicts)
  hot_divides:  [{key, hot_frac, divisor_const, range_bits}] -> divide form (invariant / range / win-rate on the FP divider)
Rules are the ones the BOOM research measured, with their evidence; predictions are deliberately small (0.2-1%) and each proposal
is conventional=False and MUST go through the S10 novelty ablation (FDO/LTO/-fno-unroll-loops often match)."""
from __future__ import annotations

from ..._compat import Proposal, ProposalContext
from . import space

SOURCE_ID = "uarch"


class UarchSource:
    source_id = SOURCE_ID
    conventional = False

    def __init__(self, min_hot_frac: float = 0.02, mispredict_pki: float = 5.0, seed: int = 0):
        self.min_hot, self.mp = min_hot_frac, mispredict_pki

    def candidates(self, ctx: ProposalContext, k: int) -> list[Proposal]:
        kb = space.knob_by_id(ctx)
        defaults = {i: kk["default"] for i, kk in kb.items()}
        f = ctx.features or {}
        anchor = space.anchor_assignment(ctx)
        seen = space.history_keys(ctx, defaults)
        out: list[Proposal] = []

        def add(assign, rationale, mech, speed, delta, risk, ev):
            if space.key_of(assign, defaults) in seen:
                return
            seen.add(space.key_of(assign, defaults))
            out.append(Proposal(knob_assignment=assign, rationale=rationale + f" Evidence: {ev}",
                                prediction={"expected_speedup": speed, "mechanism": mech, "expected_insn_delta": delta, "risk": risk},
                                source_id=SOURCE_ID, conventional=False))

        if "bform_decisions" in kb and f.get("hot_branches"):
            sites = [b for b in f["hot_branches"] if b.get("mispredict_pki", 0) >= self.mp]
            if sites:
                dec = {b["key"]: "condadd" for b in sorted(sites, key=lambda b: -b["mispredict_pki"])[:8]}
                add({**anchor, "bform_decisions": dec},
                    f"Convert {len(dec)} hard-to-predict branches (>= {self.mp} mispredicts/kinsn) to branch-free form on a 4-wide OoO core with branch_cost 12.",
                    "fewer mispredict flushes at the cost of extra ALU ops", 1.003, +0.01,
                    "deepsjeng P/HP within noise; exchange2 gain mostly from existing -ftree-loop-if-convert", "p6-branch-form, survey3 table")
        if "unroll_decisions" in kb and f.get("hot_loops"):
            veto = {l["key"]: 0 for l in f["hot_loops"] if l.get("mean_trip", 99) <= 8 and l.get("mispredict_pki", 0) >= self.mp and l.get("hot_frac", 0) >= self.min_hot}
            if veto:
                add({**anchor, "unroll_decisions": veto},
                    f"Veto runtime unrolling on {len(veto)} short-trip hot loops: unrolled remainders cost loop-exit direction/target mispredicts (leela: 49%+14% of the unroll loss).",
                    "TAGE-aware loop-exit cost vs front-end gain", 1.004, -0.005,
                    "per-loop; existing -fno-unroll-loops may already capture it (F**ru == F** on 5 benchmarks)", "p6-trip-unroll, HPM leela")
        if "divide_decisions" in kb and f.get("hot_divides"):
            dec = {d["key"]: ("invariant" if d.get("divisor_const") else "range") for d in f["hot_divides"] if d.get("hot_frac", 0) >= self.min_hot}
            if dec:
                add({**anchor, "divide_decisions": dec},
                    f"Select divide form for {len(dec)} hot sites (iterative divider has 3-67 cycle early-out latency).",
                    "avoid hardware divide on small/invariant operands", 1.002, +0.002,
                    "FDO/LTO beat the pass on mcf and nab hot sites; gain on leela only 0.23-0.36%", "p6-divide-context, invariant-div-pass")
        if "condinc" in kb and f.get("cond_increment_sites", 0) >= 4 and anchor.get("condinc", "off") == "off":
            add({**anchor, "condinc": "on"},
                "Enable the conditional-increment plugin (cond-add if-conversion) where predicated increments dominate.",
                "branch-free conditional increments", 1.01, 0.0,
                "existing -ftree-loop-if-convert + logical-op-non-short-circuit=0 get most of exchange2 (Slt 0.883-0.897)", "p3-uarch-opps")
        return out[:k]
