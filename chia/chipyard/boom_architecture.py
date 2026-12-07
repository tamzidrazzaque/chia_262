"""Registered BOOM V3 configurations for controlled, target-specific experiments.

Facts are from config-mixins.scala at SOURCE_REVISION. Pooling execution ports
and uncalibrated latencies remain compiler approximations, not measured cycles.
"""

from copy import deepcopy

SOURCE_REVISION = '5223e44cfeb26f41380057a2eb4d651197475f69'
CHIPYARD_REVISION = '19a07f6b8d4d1db81f5561d9aeceb2cdc43407fe'
FIRESIM_REVISION = 'b7927ea504c501194eaec3e993c415f2270170f8'
PLATFORM = 'WithAutoILA_FRFCFS16GBQuadRankLLC4MB_BaseF2Config'
SOURCE_URL = ('https://github.com/riscv-boom/riscv-boom/blob/' + SOURCE_REVISION
              + '/src/main/scala/v3/common/config-mixins.scala')

_TARGETS = {
    'megaboom-v3': dict(config='MegaBoomV3Config', agfi='agfi-0f4582f3f39b9a8a4',
        afi='afi-035720f4e6ea4fc4a', decode_width=4, rob_entries=128,
        int_issue_width=4, mem_issue_width=2, fp_issue_width=2,
        int_queue_entries=40, mem_queue_entries=24, fp_queue_entries=32,
        int_physical_registers=128, fp_physical_registers=128,
        load_queue_entries=32, store_queue_entries=32, data_mshrs=8),
    'largeboom-v3': dict(config='LargeBoomV3Config', agfi='agfi-0ec7ae76159d3bfb6',
        afi='afi-03ff769c0af12cf85', decode_width=3, rob_entries=96,
        int_issue_width=3, mem_issue_width=1, fp_issue_width=1,
        int_queue_entries=32, mem_queue_entries=16, fp_queue_entries=24,
        int_physical_registers=100, fp_physical_registers=96,
        load_queue_entries=24, store_queue_entries=24, data_mshrs=4),
}


def descriptor(architecture_id):
    if not isinstance(architecture_id, str) or architecture_id not in _TARGETS:
        raise ValueError('unknown registered BOOM architecture')
    value = deepcopy(_TARGETS[architecture_id])
    value.update(architecture_id=architecture_id, boom_revision=SOURCE_REVISION,
        chipyard_revision=CHIPYARD_REVISION, firesim_revision=FIRESIM_REVISION,
        source_url=SOURCE_URL, int_multiply_latency=3, fp_fma_latency=4,
        isa='rv64imafdc', abi='lp64d',
        assumptions=['pooled execution ports', 'load-use latency3',
                     'divide/conversion latencies not calibrated'],
        interpretation='Pinned source facts; capacities are not measured occupancy or throughput.')
    return value


def validate_hardware(architecture_id, hardware):
    """Keep exact source/image/driver contracts for every registered target."""
    value = descriptor(architecture_id)
    target = 'WithDefaultFireSimBridges_WithFireSimTestChipConfigTweaks_chipyard.' + value['config']
    expected = dict(AGFI=value['agfi'], AFI=value['afi'], shell='0x10212415',
        Chipyard_revision=CHIPYARD_REVISION, FireSim_revision=FIRESIM_REVISION,
        quintuplet='f2-firesim-FireSim-' + target + '-' + PLATFORM,
        matching_source_verified=True)
    if any(hardware.get(k) != v for k, v in expected.items()):
        raise ValueError('hardware differs from the registered BOOM architecture')
    return value
