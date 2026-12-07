"""Bounded treatments, C++ hook behavior and frozen compiler controls."""
from copy import deepcopy
import hashlib
import shutil
import subprocess

import pytest

from chia.chipyard import boom_model
from examples.boom_cost_model import autopilot, refinement_proposals
from examples.boom_cost_model.adaptive_proposals import AdaptiveProposals


def anchor():
    p = refinement_proposals.seed_profiles()[0]
    p['policy'] = {'pressure_algorithm': 2, 'ira_loop_pressure': True, 'growth_budget': 'unroll'}
    return p


def test_eight_isolated_profiles_keep_the_exact_control():
    original = anchor()
    seeds = autopilot.branch_layout_seeds(original)
    assert len(seeds) == 8
    for p in seeds:
        restored = deepcopy(p)
        restored['policy']['growth_budget'] = 'unroll'
        restored['rationale'] = original['rationale']
        assert restored == original
        boom_model.validate_policy(p['policy'])
    config = {'anchor_proposal':original, 'adaptive_seeds':[original,*seeds],
        'hypothesis_family':'branch-layout', 'cost_axes':{},
        'policy_axes':{'growth_budget':[original['policy']['growth_budget'],
            *[p['policy']['growth_budget'] for p in seeds]]}}
    assert len(AdaptiveProposals(config).seed_profiles()) == 9
    with pytest.raises(ValueError):
        AdaptiveProposals({**config, 'hypothesis_family':'other'})


@pytest.mark.parametrize('name,budget',list(boom_model.NOCE_BUDGETS.items()))
def test_real_cpp_hook_preserves_predictable_rocket_and_explicit_costs(tmp_path,name,budget):
    compiler = shutil.which('g++')
    if compiler is None:
        pytest.skip('C++ compiler unavailable')
    policy = {**anchor()['policy'], 'growth_budget':name}
    hook = boom_model.noce_hook_fragment(policy)
    source = '''#include <cassert>
#include <cstdio>
struct Edge { bool predictable; }; using edge = Edge*;
struct Tune {} boom_tune_info, rocket;
const Tune* tune_param;
bool param_max_rtl_if_conversion_predictable_cost_set = false;
bool param_max_rtl_if_conversion_unpredictable_cost_set = false;
#define OPTION_SET_P(name) name##_set
FILE* dump_file = nullptr;
bool predictable_edge_p(edge e) { return e->predictable; }
unsigned default_max_noce_ifcvt_seq_cost(edge e) {
  if (e->predictable) return OPTION_SET_P(param_max_rtl_if_conversion_predictable_cost) ? 19 : 24;
  return OPTION_SET_P(param_max_rtl_if_conversion_unpredictable_cost) ? 137 : 144;
}
HOOK
int main() {
  Edge p = {true}, u = {false};
  tune_param = &rocket;
  assert(riscv_boom_max_noce_ifcvt_seq_cost(&u) == 144);
  tune_param = &boom_tune_info;
  assert(riscv_boom_max_noce_ifcvt_seq_cost(&p) == 24);
  assert(riscv_boom_max_noce_ifcvt_seq_cost(&u) == BUDGET);
  param_max_rtl_if_conversion_predictable_cost_set = true;
  param_max_rtl_if_conversion_unpredictable_cost_set = true;
  assert(riscv_boom_max_noce_ifcvt_seq_cost(&p) == 19);
  assert(riscv_boom_max_noce_ifcvt_seq_cost(&u) == 137);
}
'''.replace('HOOK',hook).replace('BUDGET',str(budget))
    p = tmp_path/'check.cc';p.write_text(source)
    subprocess.run([compiler,'-std=c++11','-Wall','-Werror',str(p),'-o',str(tmp_path/'check')],check=True)
    subprocess.run([str(tmp_path/'check')],check=True)
    assert hashlib.sha256(hook.encode()).hexdigest() in boom_model.policy_fragment(policy)


def test_old_policies_emit_no_new_hook():
    assert boom_model.noce_hook_fragment(anchor()['policy']) == ''
    assert 'noce hook SHA256' not in boom_model.policy_fragment(anchor()['policy'])


@pytest.mark.parametrize('name',['unroll_loop_align16','unroll_loop_align32',
                                  'unroll_function_align16','unroll_function_align32'])
def test_alignment_is_a_bounded_quoted_default(name):
    p = {**anchor()['policy'], 'growth_budget':name}
    fragment = boom_model.policy_fragment(p)
    value = '16' if name.endswith('16') else '32'
    assert '"'+value+'"' in fragment
    assert 'if (tune_param == &boom_tune_info)' in fragment
    assert 'SET_OPTION_IF_UNSET' in fragment
    assert 'if (flag_align_' + ('loops' if '_loop_' in name else 'functions') + ')' in fragment
