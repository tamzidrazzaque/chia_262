RISCV_CC ?= riscv64-unknown-linux-gnu-gcc
OUT_DIR ?= /tmp/saturn-data-movement-c-autovec-v1
QEMU ?= qemu-riscv64-static
SYSROOT ?= $(shell $(RISCV_CC) -print-sysroot)
BASE := -O3 -fno-lto -march=rv64gcv_zvbb -mabi=lp64d -mrvv-vector-bits=scalable
SCALAR := -O3 -fno-lto -march=rv64gc -mabi=lp64d -mtune=rocket -fno-tree-vectorize -fno-tree-slp-vectorize
HARNESS := -O2 -fno-lto -march=rv64gc -mabi=lp64d -mtune=rocket -fno-tree-vectorize -fno-tree-slp-vectorize -fno-tree-loop-distribute-patterns
SRC := $(abspath src/probe.c)
MAIN := $(abspath src/main.c)

.PHONY: all check clean
all: $(OUT_DIR)/scalar/data-movement $(OUT_DIR)/rocket/data-movement $(OUT_DIR)/saturn/data-movement
$(OUT_DIR)/common/main.o: $(MAIN)
	mkdir -p $(OUT_DIR)/common
	$(RISCV_CC) $(HARNESS) -c $(MAIN) -o $@
$(OUT_DIR)/scalar/data-movement: $(SRC) $(OUT_DIR)/common/main.o
	mkdir -p $(OUT_DIR)/scalar
	cd $(OUT_DIR)/scalar && $(RISCV_CC) $(SCALAR) -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -S $(SRC) -o kernels.s
	$(RISCV_CC) $(SCALAR) -c $(SRC) -o $(OUT_DIR)/scalar/kernels.o
	$(RISCV_CC) -static -fno-lto -march=rv64gc -mabi=lp64d -mtune=rocket -o $@ $(OUT_DIR)/common/main.o $(OUT_DIR)/scalar/kernels.o
$(OUT_DIR)/rocket/data-movement: $(SRC) $(OUT_DIR)/common/main.o
	mkdir -p $(OUT_DIR)/rocket
	cd $(OUT_DIR)/rocket && $(RISCV_CC) $(BASE) -mtune=rocket -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -S $(SRC) -o kernels.s
	$(RISCV_CC) $(BASE) -mtune=rocket -c $(SRC) -o $(OUT_DIR)/rocket/kernels.o
	$(RISCV_CC) -static $(BASE) -mtune=rocket -o $@ $(OUT_DIR)/common/main.o $(OUT_DIR)/rocket/kernels.o
$(OUT_DIR)/saturn/data-movement: $(SRC) $(OUT_DIR)/common/main.o
	mkdir -p $(OUT_DIR)/saturn
	cd $(OUT_DIR)/saturn && $(RISCV_CC) $(BASE) -mtune=saturn-refv256d128 -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -S $(SRC) -o kernels.s
	$(RISCV_CC) $(BASE) -mtune=saturn-refv256d128 -c $(SRC) -o $(OUT_DIR)/saturn/kernels.o
	$(RISCV_CC) -static $(BASE) -mtune=saturn-refv256d128 -o $@ $(OUT_DIR)/common/main.o $(OUT_DIR)/saturn/kernels.o
check: all
	$(QEMU) -cpu rv64,v=true,vlen=256,elen=64,zvbb=true -L $(SYSROOT) $(OUT_DIR)/scalar/data-movement
	$(QEMU) -cpu rv64,v=true,vlen=256,elen=64,zvbb=true -L $(SYSROOT) $(OUT_DIR)/rocket/data-movement
	$(QEMU) -cpu rv64,v=true,vlen=256,elen=64,zvbb=true -L $(SYSROOT) $(OUT_DIR)/saturn/data-movement
clean:
	rm -rf $(OUT_DIR)
