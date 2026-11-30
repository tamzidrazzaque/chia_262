# Pinned source guide

These reports are source analyses, not measured instruction latency or a recovered FPGA netlist. All paths use portable aliases:

- `<repo>`: this CHIA repository.
- `<chipyard-source>`: Chipyard source checkout. The accepted source is [19a07f6b8d4d1db81f5561d9aeceb2cdc43407fe](https://github.com/ucb-bar/chipyard/tree/19a07f6b8d4d1db81f5561d9aeceb2cdc43407fe). The inspected local outer checkout was catalog publication f503763b; relevant wrapper files were compared with the accepted parent. It had incomplete dependencies, so the reports do not certify an entire buildable source tree.
- `<chipyard-source>/generators/saturn`: [Saturn dfe75de2a8868d51d42c20612821431a9fcf645e](https://github.com/ucb-bar/saturn-vectors/tree/dfe75de2a8868d51d42c20612821431a9fcf645e).
- `<chipyard-source>/generators/rocket-chip`: [Rocket 55bcad0f59436de98ea510334121de8546b9e9d7](https://github.com/chipsalliance/rocket-chip/tree/55bcad0f59436de98ea510334121de8546b9e9d7).
- `<gcc-source>/gcc`: GCC subdirectory of [revision 1b306039ac49f8ad91ca71d3de3150a3c9fa792a](https://github.com/gcc-mirror/gcc/tree/1b306039ac49f8ad91ca71d3de3150a3c9fa792a).

Local Saturn/Rocket HEADs matched these pins and were clean during inspection. The pristine GCC riscv.cc SHA-256 matched the wrapper record: `9c1ba4428cf65b884ae5b19e7d267760f77d5f22db5eac02a85df3ce31304f4f`.

The target is **FireSimREFV256D128RocketConfig**, not the earlier MIN smoke configuration. FireSim/source identities are also recorded in [the existing target manifest](../saturn-firesim-discovery.json). Original FPGA builder-netlist recovery, exact synthesized L2 parameters, and effective runtime memory timing remain evidence limits.

The parameter reports trace original GCC and HDL sources. The three verifier reports record challenges and corrections. The synthesis distinguishes structural facts, conditional service bounds, and uncalibrated heuristic weights. No MCF/NAB timing is used as justification for a new hardware cost. All files here are documentation and provenance metadata; no licensed workloads, binaries, raw manager logs or credentials are included.
