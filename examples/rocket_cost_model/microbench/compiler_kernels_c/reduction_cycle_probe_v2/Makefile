RISCV_CC ?= riscv64-unknown-linux-gnu-gcc
QEMU ?= qemu-riscv64
LIBGCC_PREFIX ?=
OUT_DIR ?= /tmp/saturn-reduction-cycle-v2
N ?= 8
REPETITIONS ?= 512
TRIALS ?= 5
QEMU_CPU ?= rv64,v=true,vlen=256,elen=64,vext_spec=v1.0

SRC := $(abspath cycle_probe.c)
BASE := -O3 -static -fno-lto -march=rv64gcv -mabi=lp64d -mrvv-vector-bits=scalable
SCALAR := -O3 -static -fno-lto -march=rv64gc -mabi=lp64d -mtune=rocket -fno-tree-vectorize -fno-tree-slp-vectorize -fno-tree-loop-distribute-patterns
LINK_PREFIX := $(if $(LIBGCC_PREFIX),-B$(LIBGCC_PREFIX),)

.PHONY: all check clean
all: $(OUT_DIR)/scalar $(OUT_DIR)/saturn

$(OUT_DIR):
	mkdir -p $@

$(OUT_DIR)/scalar: $(SRC) bench.c | $(OUT_DIR)
	cd $(OUT_DIR) && $(RISCV_CC) $(LINK_PREFIX) $(SCALAR) -DN=$(N) -DREPETITIONS=$(REPETITIONS) -DTRIALS=$(TRIALS) -o scalar $(SRC)

$(OUT_DIR)/saturn: $(SRC) bench.c | $(OUT_DIR)
	cd $(OUT_DIR) && $(RISCV_CC) $(LINK_PREFIX) $(BASE) -mtune=saturn-refv256d128 -DN=$(N) -DREPETITIONS=$(REPETITIONS) -DTRIALS=$(TRIALS) -o saturn $(SRC)

check: all
	$(QEMU) -cpu $(QEMU_CPU) $(OUT_DIR)/scalar
	$(QEMU) -cpu $(QEMU_CPU) $(OUT_DIR)/rocket
	$(QEMU) -cpu $(QEMU_CPU) $(OUT_DIR)/saturn

clean:
	rm -rf $(OUT_DIR)
