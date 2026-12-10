"""CoreySource: Corey's Saturn parameter exploration (28 vector cost fields, 6 structural --param coefficients) as a CandidateSource.

Wrapped semantics (from vector_cost_model / saturn_adaptive_loop): proposals are small `changes` dicts over documented fields (ints
1..64, structural 0..64) with a hypothesis, mechanism (his schema enum), falsification condition and prediction; the isolated tune
must be active; numeric profiles edit shared tables so effects are not field-attributable (recorded in `risk`). Level-1 (numeric vector
fields) is CONVENTIONAL; level-2 structural coefficients exist only because of Corey's reviewed hooks, so they are tagged
conventional=False (microarchitecture-aware: model Saturn's indexed/strided memory unit and integer divider)."""
from __future__ import annotations

import random

from ..._compat import Proposal, ProposalContext
from . import space

SOURCE_ID = "corey"
# Corey's structural-proposal mechanism enum (saturn_structural_proposal.schema.json) for each knob family.
MECHANISM = {
    "gather_load": "indexed-strided-memory", "scatter_store": "indexed-strided-memory", "sat_indexed_setup_per_vector_op": "indexed-strided-memory",
    "sat_direct_strided_issue": "direct-strided-memory", "sat_direct_strided_request": "direct-strided-memory", "sat_direct_strided_entry": "direct-strided-memory",
    "sat_int_div_issue": "integer-arithmetic", "sat_int_div_element": "integer-arithmetic", "int_stmt": "integer-arithmetic", "fp_stmt": "fp-arithmetic",
    "permute": "permutation", "vec_to_scalar": "scalar-vector-transfer", "scalar_to_vec": "scalar-vector-transfer",
    "gr_to_vr": "scalar-vector-transfer", "fr_to_vr": "scalar-vector-transfer", "vr_to_gr": "scalar-vector-transfer", "vr_to_fr": "scalar-vector-transfer",
    "align_load": "contiguous-memory", "align_store": "contiguous-memory", "unalign_load": "contiguous-memory", "unalign_store": "contiguous-memory",
}


def mechanism_of(kid: str) -> str:
    base = kid[2:] if kid.startswith("v_") else kid
    if base.startswith("segment_permute"):
        return "segmented-memory"
    return MECHANISM.get(base) or MECHANISM.get(kid, "other")


class CoreySource:
    source_id = SOURCE_ID
    conventional = False  # mixed; per-proposal flag is set below

    def __init__(self, seed: int = 5, max_fields: int = 2):
        self.rng = random.Random(seed)
        self.max_fields = max_fields

    def candidates(self, ctx: ProposalContext, k: int) -> list[Proposal]:
        kb = space.knob_by_id(ctx)
        defaults = {i: kk["default"] for i, kk in kb.items()}
        mine = [kk for kk in kb.values() if kk["source"] == "corey" and kk.get("enabled") is not False and kk["type"] == "int"]
        if not mine:
            return []
        anchor = space.anchor_assignment(ctx)
        seen = space.history_keys(ctx, defaults)
        out: list[Proposal] = []
        # Corey's numeric profiles are one- or two-field changes around the base table; structural params move one at a time.
        order = sorted(mine, key=lambda kk: (kk["group"] != "param", kk["id"]))
        tries = 0
        while len(out) < k and tries < 200:
            tries += 1
            n = 1 if self.rng.random() < 0.6 else min(self.max_fields, len(order))
            picks = self.rng.sample(order, n) if n > 1 else [order[len(out) % len(order)] if tries < len(order) + 1 else self.rng.choice(order)]
            c = dict(anchor)
            for kk in picks:
                cur = c.get(kk["id"], kk["default"])
                nb = space.neighbors(kk, cur)
                if not nb:
                    break
                c[kk["id"]] = self.rng.choice(nb)
            else:
                key = space.key_of(c, defaults)
                if key in seen or key == space.key_of(anchor, defaults):
                    continue
                seen.add(key)
                changed = {kk["id"]: c[kk["id"]] for kk in picks}
                structural = any(kk["group"] == "param" for kk in picks)
                mech = "; ".join(sorted({mechanism_of(kk["id"]) for kk in picks}))
                out.append(Proposal(
                    knob_assignment=c,
                    rationale=f"Corey {'structural coefficient' if structural else 'numeric vector-cost'} move {changed} (mechanism {mech}). "
                              f"Falsifier: no static change in the vector loops that use this cost, or no cycle change beyond layout noise.",
                    prediction={"expected_speedup": 1.0, "mechanism": mech, "expected_insn_delta": 0.0,
                                "risk": "numeric profiles edit shared generic_vector_cost tables: effects not field-attributable (Corey 11-28); "
                                        "isolated tune saturn-refv256d128 must be the ACTIVE tune",
                                "falsification": "identical ELF hash or no change in generated vector instructions"},
                    source_id=SOURCE_ID, conventional=not structural))
        return out
