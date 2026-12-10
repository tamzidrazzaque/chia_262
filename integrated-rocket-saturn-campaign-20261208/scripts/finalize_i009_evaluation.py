#!/usr/bin/env python3
"""Build the frozen i009-vs-stock summary from accepted source evidence only."""
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SUITE = REPO / 'examples/rocket_cost_model/microbench/generic_c_lane_v1/integrated-campaign-i009-22case-v1.json'
EVID = REPO / 'examples/rocket_cost_model/hardware_review/characterization'
OUT = ROOT / 'performance-results.csv'
CHART = ROOT / 'final-i009-speedups.png'

PROFILE = 'rocket-saturn-integrated-memory-joint-entry16-load2-store0-v1'
PROFILE_SHA = '89fbe0839ca8722ea41abe1524209bfc777440f19428534879d8f4c7342da6b2'
STOCK_SHA = 'e46d71073c10417353a0718bff6bfadb818757b887da2622d353926a26700b0c'
XGCC_SHA = 'b5a44a6b3867c17e7b431dfa5456302e09cd5eb01baab4355854112d820d4022'
CC1_SHA = '3e058da2e2c7b2dd48220212e7364424cdfbe260342e56e4d8f6fee417c99929'
DRIVER_SHA = '5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd'
AGFI = 'agfi-012e92467d7d2149a'


def load(name):
    return json.loads((EVID / name).read_text())


def result(stock, integrated, changed, correctness='pass', validity='valid-target-single-sample', sample=0, notes='', worker='i-06397d31ea48ce801'):
    return {'stock_cycles': int(stock), 'proposed_cycles': int(integrated),
            'speedup': float(stock) / float(integrated), 'correctness_status': correctness,
            'measurement_validity': validity, 'sample_count': 1, 'sample_id': sample,
            'generated_code_changed': bool(changed), 'notes': notes,
            'hardware_worker': worker}


def evidence_rows():
    rows = {}
    div = load('integrated-campaign-i009-divrem-sample002-valid-20261209.json')
    for c in div['workloads']:
        rows[c['case']] = result(c['stock_cycles'], c['integrated_cycles'], c['generated_code_changed'],
                                 sample=2, notes='Accepted generic-C adapter; pre/post target scale gates passed; rdcycle not independently clock-cross-validated.')
    stride = load('integrated-campaign-i009-strided-sample000-valid-20261210.json')
    for c in stride['measurement']['cases']:
        rows[c['benchmark']] = result(c['stock_execution_cycles'], c['integrated_execution_cycles'],
                                      c['generated_code_changed'], sample=0,
                                      notes='Accepted generic-C adapter; single balanced role pair; pre/post target scale gates passed; rdcycle not independently clock-cross-validated.')
    memory = load('integrated-campaign-i009-memory-sample000-valid-20261210.json')
    for c in memory['measurement']['cases']:
        rows[c['benchmark']] = result(c['stock_execution_cycles'], c['integrated_execution_cycles'],
                                      c['generated_code_changed'], sample=0,
                                      notes='Accepted generic-C adapter; single balanced role pair; generated instructions identical or near-identical; pre/post target scale gates passed.')
    tsvc_a = load('integrated-campaign-i009-tsvc-a-sample001-partial-20261210.json')
    for case, c in tsvc_a['cases'].items():
        if case in ('tsvc_s000_original', 'tsvc_s111_original'):
            rows[case] = result(c['stock']['cycles'], c['integrated']['cycles'], c['generated_code_changed'],
                                sample=1, notes='Case-level correct matched pair from partial batch; pre/post counter scale gates passed; rdcycle not independently clock-cross-validated.')
    tsvc_b = load('integrated-campaign-i009-tsvc-b-sample000-partial-20261210.json')
    for c in tsvc_b['measurement']['cases']:
        name = c['case']
        if name in ('tsvc_s2102_original', 'tsvc_s31111_original'):
            stock = c['roles']['stock']; integrated = c['roles']['integrated']
            rows[name] = result(stock['raw_cycles'], integrated['raw_cycles'], c['generated_code_changed'],
                                sample=0, notes='Case-level correct matched pair from partial batch; pre/post target scale gates passed; rdcycle not independently clock-cross-validated.')
    s112 = load('integrated-campaign-i009-tsvc-s112-sample002-valid-20261210.json')
    rows['tsvc_s112_original'] = result(s112['measurement']['stock_cycles'], s112['measurement']['integrated_cycles'],
                                         s112['measurement']['generated_code_changed'], sample=2,
                                         notes='Accepted correctness retry; pre/post target scale gates passed; rdcycle not independently clock-cross-validated.')
    floating = load('integrated-campaign-i009-floating-sample002-valid-20261210.json')
    for case in floating['workloads']:
        rows[case['case']] = result(
            case['stock_cycles'], case['integrated_cycles'], case['generated_code_changed'],
            sample=2, worker=floating['target']['worker_id'],
            notes='Frozen i009 ELF pair measured on FireSim worker2; exact role hashes and correctness passed; pre/post target scale gates passed; clean shutdown and idle postflight. rdcycle not independently cross-validated.')
    return rows


def main():
    suite = json.loads(SUITE.read_text())
    cases = suite['campaign']['cases']
    measured = evidence_rows()
    fields = ['benchmark_id', 'family', 'configuration', 'stock_cycles', 'proposed_cycles', 'speedup',
              'correctness_status', 'measurement_validity', 'sample_count', 'sample_ids',
              'generated_code_changed', 'stock_compiler_sha256', 'proposed_xgcc_sha256',
              'proposed_cc1_sha256', 'profile_id', 'profile_sha256', 'hardware_worker', 'agfi',
              'driver_sha256', 'vlen_bits', 'dlen_bits', 'notes']
    outrows = []
    for c in cases:
        name = c['id']
        cfg = c.get('configuration', '')
        if name.startswith('stride'):
            cfg = {'stride176_store_n24': 'stride=176; direct store; N=24; calls=128',
                   'stride176_readwrite_n24': 'stride=176; read/write; N=24; calls=128',
                   'stride64_load_n16': 'stride=64; load; N=16; calls=128',
                   'stride512_load_n16': 'stride=512; load; N=16; calls=128',
                   'stride64_two-stream_n16': 'stride=64; two-stream load; N=16; calls=128'}[name]
        d = {'benchmark_id': name, 'family': c['family'], 'configuration': cfg}
        if name in measured:
            d.update(measured[name])
            d['measurement_validity'] = 'valid-case-level-single-pair'
            d['sample_ids'] = str(d.pop('sample_id'))
        elif name == 'tsvc_s122_original':
            d.update(stock_cycles='', proposed_cycles='', speedup='', correctness_status='stock-fail; integrated-pass',
                     measurement_validity='excluded-correctness-mismatch', sample_count=0, sample_ids='',
                     generated_code_changed=False,
                     notes='Stock output oracle failed (8 mismatches; actual FNV 74821b36f5440249 vs expected b0d10c9641df0f09); integrated passed. Source/index mapping and initialization match the full-array oracle; recovered i009 binaries have identical computational disassembly, with only frame-registration pointers differing. Target-only execution anomaly remains unresolved; no oracle tolerance was relaxed and no matched performance claim is made.')
        else:
            d.update(stock_cycles='', proposed_cycles='', speedup='', correctness_status='not-yet-measured',
                     measurement_validity='missing-valid-i009-hardware-result', sample_count=0, sample_ids='',
                     generated_code_changed='', notes='No valid i009 timing was found in the accepted records.')
        d.update(stock_compiler_sha256=STOCK_SHA, proposed_xgcc_sha256=XGCC_SHA, proposed_cc1_sha256=CC1_SHA,
                 profile_id=PROFILE, profile_sha256=PROFILE_SHA,
                 agfi=AGFI, driver_sha256=DRIVER_SHA, vlen_bits=256, dlen_bits=128)
        d.setdefault('hardware_worker', 'i-06397d31ea48ce801')
        outrows.append(d)
    with OUT.open('w', newline='') as stream:
        w = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n'); w.writeheader(); w.writerows(outrows)
    valid = [r for r in outrows if isinstance(r.get('speedup'), float)]
    groups = {}
    for r in valid: groups.setdefault(r['family'], []).append(r['speedup'])
    category_gms = {k: (math.exp(sum(math.log(x) for x in groups[k]) / len(groups[k])) if k in groups else None)
                    for k in sorted({c['family'] for c in cases})}
    evaluated_category_gms = [x for x in category_gms.values() if x is not None]
    family_balanced_gm = math.exp(sum(math.log(x) for x in evaluated_category_gms) / len(evaluated_category_gms))
    raw_workload_gm = math.exp(sum(math.log(r['speedup']) for r in valid) / len(valid))
    improved = sum(r['speedup'] > 1.01 for r in valid)
    regressed = sum(r['speedup'] < .99 for r in valid)
    unchanged = len(valid) - improved - regressed
    print(f'valid={len(valid)}/{len(cases)}; missing={sum(r["correctness_status"]=="not-yet-measured" for r in outrows)}; excluded={sum(r["measurement_validity"]=="excluded-correctness-mismatch" for r in outrows)}; improved={improved}; unchanged={unchanged}; regressed={regressed}')
    print('category_geometric_means=' + json.dumps(category_gms, sort_keys=True))
    print(f'family_balanced_geometric_mean={family_balanced_gm:.6f}; raw_case_geometric_mean={raw_workload_gm:.6f}')
    try:
        import matplotlib.pyplot as plt
        labels = [r['benchmark_id'] for r in outrows]
        vals = [float(r['speedup']) if r.get('speedup') != '' else float('nan') for r in outrows]
        colors = ['#2878B5' if v > 1.01 else '#D9534F' if v < .99 else '#777777' for v in vals]
        fig, ax = plt.subplots(figsize=(12, 8))
        y = list(range(len(labels)))
        ax.barh(y, [0 if math.isnan(v) else v for v in vals], color=colors, edgecolor='black', linewidth=.3)
        ax.axvline(1.0, color='black', linewidth=1.2, linestyle='--', label='stock GCC = 1.0×')
        for i, v in enumerate(vals):
            if math.isnan(v): ax.text(.03, i, 'N/A', va='center', fontsize=8)
        ax.set_yticks(y, labels); ax.invert_yaxis(); ax.set_xlabel('Speedup vs unmodified stock GCC (stock cycles / i009 cycles)')
        ax.set_title('Frozen i009 vs stock GCC — 21 valid single-pair cases; s122 excluded')
        ax.grid(axis='x', alpha=.2); ax.legend(loc='lower right'); fig.tight_layout(); fig.savefig(CHART, dpi=180)
        print(f'chart={CHART}')
    except ImportError:
        print('matplotlib unavailable; CSV remains complete for currently valid rows')
    print(f'csv={OUT}')

if __name__ == '__main__': main()
