RISCV_CC ?= riscv64-unknown-linux-gnu-gcc
RISCV_SYSROOT ?= $(shell $(RISCV_CC) -print-sysroot)
OUT_DIR ?= /tmp/saturn-compiler-kernels-c
TARGET_FLAGS ?= -march=rv64gcv -mabi=lp64d -mrvv-vector-bits=scalable
BASE_FLAGS ?= -O3 -static $(TARGET_FLAGS)
SRC := bench.c

.PHONY: all clean
all: $(OUT_DIR)/scalar $(OUT_DIR)/rocket $(OUT_DIR)/saturn

$(OUT_DIR):
	mkdir -p $@

$(OUT_DIR)/scalar: $(SRC) | $(OUT_DIR)
	$(RISCV_CC) $(BASE_FLAGS) -mtune=rocket -fno-tree-vectorize -fno-tree-slp-vectorize -fno-tree-loop-distribute-patterns -o $@ $< -lm
	$(RISCV_CC) $(BASE_FLAGS) -mtune=rocket -fno-tree-vectorize -fno-tree-slp-vectorize -fno-tree-loop-distribute-patterns -fopt-info-vec-all=$@.vec.txt -S -o $@.s $<

$(OUT_DIR)/rocket: $(SRC) | $(OUT_DIR)
	$(RISCV_CC) $(BASE_FLAGS) -mtune=rocket -fopt-info-vec-all=$@.vec.txt -o $@ $< -lm
	$(RISCV_CC) $(BASE_FLAGS) -mtune=rocket -fopt-info-vec-all=$@.asm-vec.txt -S -o $@.s $<

$(OUT_DIR)/saturn: $(SRC) | $(OUT_DIR)
	$(RISCV_CC) $(BASE_FLAGS) -mtune=saturn-refv256d128 -fopt-info-vec-all=$@.vec.txt -o $@ $< -lm
	$(RISCV_CC) $(BASE_FLAGS) -mtune=saturn-refv256d128 -fopt-info-vec-all=$@.asm-vec.txt -S -o $@.s $<

clean:
	rm -rf $(OUT_DIR)
