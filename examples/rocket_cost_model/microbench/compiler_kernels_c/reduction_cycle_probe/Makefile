RISCV_CC ?= riscv64-unknown-linux-gnu-gcc
QEMU ?= qemu-riscv64
OUT_DIR ?= /tmp/saturn-reduction-cycle-probe-v1
REPETITIONS ?= 2048
TRIALS ?= 7
QEMU_CPU ?= rv64,v=true,vlen=256,elen=64,vext_spec=v1.0

SRC := $(abspath cycle_probe.c)
BASE := -O3 -static -fno-lto -march=rv64gcv -mabi=lp64d -mrvv-vector-bits=scalable
SCALAR := -O3 -static -fno-lto -march=rv64gc -mabi=lp64d -mtune=rocket -fno-tree-vectorize -fno-tree-slp-vectorize -fno-tree-loop-distribute-patterns

.PHONY: all check clean
all: $(OUT_DIR)/scalar $(OUT_DIR)/rocket $(OUT_DIR)/saturn

$(OUT_DIR):
	mkdir -p $@

$(OUT_DIR)/scalar: $(SRC) ../bench.c | $(OUT_DIR)
	cd $(OUT_DIR) && $(RISCV_CC) $(SCALAR) -DREPETITIONS=$(REPETITIONS) -DTRIALS=$(TRIALS) -fopt-info-vec-all=scalar.vec.txt -fdump-tree-vect-details -o scalar $(SRC)
	cd $(OUT_DIR) && $(RISCV_CC) $(SCALAR) -DREPETITIONS=$(REPETITIONS) -DTRIALS=$(TRIALS) -S -o scalar.s $(SRC)

$(OUT_DIR)/rocket: $(SRC) ../bench.c | $(OUT_DIR)
	cd $(OUT_DIR) && $(RISCV_CC) $(BASE) -mtune=rocket -DREPETITIONS=$(REPETITIONS) -DTRIALS=$(TRIALS) -fopt-info-vec-all=rocket.vec.txt -fdump-tree-vect-details -o rocket $(SRC)
	cd $(OUT_DIR) && $(RISCV_CC) $(BASE) -mtune=rocket -DREPETITIONS=$(REPETITIONS) -DTRIALS=$(TRIALS) -S -o rocket.s $(SRC)

$(OUT_DIR)/saturn: $(SRC) ../bench.c | $(OUT_DIR)
	cd $(OUT_DIR) && $(RISCV_CC) $(BASE) -mtune=saturn-refv256d128 -DREPETITIONS=$(REPETITIONS) -DTRIALS=$(TRIALS) -fopt-info-vec-all=saturn.vec.txt -fdump-tree-vect-details -o saturn $(SRC)
	cd $(OUT_DIR) && $(RISCV_CC) $(BASE) -mtune=saturn-refv256d128 -DREPETITIONS=$(REPETITIONS) -DTRIALS=$(TRIALS) -S -o saturn.s $(SRC)

check: all
	$(QEMU) -cpu $(QEMU_CPU) $(OUT_DIR)/scalar
	$(QEMU) -cpu $(QEMU_CPU) $(OUT_DIR)/rocket
	$(QEMU) -cpu $(QEMU_CPU) $(OUT_DIR)/saturn

clean:
	rm -rf $(OUT_DIR)
