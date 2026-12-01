RISCV_CC ?= riscv64-unknown-linux-gnu-gcc
SATURN_X1_CC ?= $(RISCV_CC)
SATURN_X2_CC ?= $(SATURN_X1_CC)
SATURN_X2_PREFIX ?=
SATURN_X2_LINK_CC ?= $(RISCV_CC)
OUT_DIR ?= /tmp/saturn-memory-c-autovec-build-v2
PROFILE_DIR := $(abspath ../../candidates/saturn-memory-cost-profile-v1)
PROFILE_TOOL := $(abspath profile_to_flags.py)
SRC_DIR := $(abspath src)
SCALAR_FLAGS := -O3 -march=rv64gc -mabi=lp64d -mtune=rocket -fno-tree-loop-vectorize -fno-tree-slp-vectorize -fno-lto
ROCKET_FLAGS := -O3 -march=rv64gcv_zvbb -mabi=lp64d -mtune=rocket -mrvv-vector-bits=scalable -fvect-cost-model=dynamic -fno-lto
SATURN_FLAGS := -O3 -march=rv64gcv_zvbb -mabi=lp64d -mtune=saturn-refv256d128 -mrvv-vector-bits=scalable -fvect-cost-model=dynamic -fno-lto

.PHONY: all scalar rocket saturn-x1 saturn-x2 saturn-issue-only saturn-profiles saturn-fixed-x1 saturn-fixed-x2 boundary-scalar boundary-rocket boundary-x1 boundary-x2
all: scalar rocket
saturn-profiles: saturn-x1 saturn-x2 saturn-issue-only

# These use already-built fixed-profile compilers. They are an interim
# comparison path while the independently tunable --param compiler is under
# review/build. The standard saturn-x* targets below use JSON profiles.
saturn-fixed-x1:
	mkdir -p $(OUT_DIR)/saturn-x1-surrogate
	cd $(OUT_DIR)/saturn-x1-surrogate && $(SATURN_X1_CC) $(SATURN_FLAGS) -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -c $(SRC_DIR)/kernels.c -o kernels.o
	$(SATURN_X1_CC) $(SATURN_FLAGS) -c $(SRC_DIR)/main.c -o $(OUT_DIR)/saturn-x1-surrogate/main.o
	$(SATURN_X1_CC) -static -fno-lto $(SATURN_FLAGS) -o $(OUT_DIR)/saturn-x1-surrogate/memory-kernels $(OUT_DIR)/saturn-x1-surrogate/main.o $(OUT_DIR)/saturn-x1-surrogate/kernels.o
	cd $(OUT_DIR)/saturn-x1-surrogate && $(SATURN_X1_CC) $(SATURN_FLAGS) -S $(SRC_DIR)/kernels.c -o kernels.s

saturn-fixed-x2:
	mkdir -p $(OUT_DIR)/saturn-x2-exact
	cd $(OUT_DIR)/saturn-x2-exact && $(SATURN_X2_CC) $(SATURN_X2_PREFIX) $(SATURN_FLAGS) -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -c $(SRC_DIR)/kernels.c -o kernels.o
	$(SATURN_X2_CC) $(SATURN_X2_PREFIX) $(SATURN_FLAGS) -c $(SRC_DIR)/main.c -o $(OUT_DIR)/saturn-x2-exact/main.o
	$(SATURN_X2_LINK_CC) -static -fno-lto -march=rv64gcv_zvbb -mabi=lp64d -o $(OUT_DIR)/saturn-x2-exact/memory-kernels $(OUT_DIR)/saturn-x2-exact/main.o $(OUT_DIR)/saturn-x2-exact/kernels.o
	cd $(OUT_DIR)/saturn-x2-exact && $(SATURN_X2_CC) $(SATURN_X2_PREFIX) $(SATURN_FLAGS) -S $(SRC_DIR)/kernels.c -o kernels.s

boundary-x1:
	mkdir -p $(OUT_DIR)/boundary-x1-surrogate
	cd $(OUT_DIR)/boundary-x1-surrogate && $(SATURN_X1_CC) $(SATURN_FLAGS) -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -S $(SRC_DIR)/fixed_strided_boundary.c -o kernels.s
	$(SATURN_X1_CC) $(SATURN_FLAGS) -c $(SRC_DIR)/fixed_strided_boundary.c -o $(OUT_DIR)/boundary-x1-surrogate/kernels.o
	$(SATURN_X1_CC) -O2 -static -fno-lto -march=rv64gcv_zvbb -mabi=lp64d -mtune=saturn-refv256d128 -o $(OUT_DIR)/boundary-x1-surrogate/boundary-check $(SRC_DIR)/fixed_boundary_main.c $(OUT_DIR)/boundary-x1-surrogate/kernels.o

boundary-scalar:
	mkdir -p $(OUT_DIR)/boundary-scalar
	cd $(OUT_DIR)/boundary-scalar && $(RISCV_CC) $(SCALAR_FLAGS) -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -S $(SRC_DIR)/fixed_strided_boundary.c -o kernels.s
	$(RISCV_CC) $(SCALAR_FLAGS) -c $(SRC_DIR)/fixed_strided_boundary.c -o $(OUT_DIR)/boundary-scalar/kernels.o
	$(RISCV_CC) -O2 -static -fno-lto -march=rv64gcv_zvbb -mabi=lp64d -mtune=rocket -o $(OUT_DIR)/boundary-scalar/boundary-check $(SRC_DIR)/fixed_boundary_main.c $(OUT_DIR)/boundary-scalar/kernels.o

boundary-rocket:
	mkdir -p $(OUT_DIR)/boundary-rocket
	cd $(OUT_DIR)/boundary-rocket && $(RISCV_CC) $(ROCKET_FLAGS) -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -S $(SRC_DIR)/fixed_strided_boundary.c -o kernels.s
	$(RISCV_CC) $(ROCKET_FLAGS) -c $(SRC_DIR)/fixed_strided_boundary.c -o $(OUT_DIR)/boundary-rocket/kernels.o
	$(RISCV_CC) -O2 -static -fno-lto -march=rv64gcv_zvbb -mabi=lp64d -mtune=rocket -o $(OUT_DIR)/boundary-rocket/boundary-check $(SRC_DIR)/fixed_boundary_main.c $(OUT_DIR)/boundary-rocket/kernels.o

boundary-x2:
	mkdir -p $(OUT_DIR)/boundary-x2-exact
	cd $(OUT_DIR)/boundary-x2-exact && $(SATURN_X2_CC) $(SATURN_X2_PREFIX) $(SATURN_FLAGS) -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -S $(SRC_DIR)/fixed_strided_boundary.c -o kernels.s
	$(SATURN_X2_CC) $(SATURN_X2_PREFIX) $(SATURN_FLAGS) -c $(SRC_DIR)/fixed_strided_boundary.c -o $(OUT_DIR)/boundary-x2-exact/kernels.o
	$(SATURN_X2_LINK_CC) -O2 -static -fno-lto -march=rv64gcv_zvbb -mabi=lp64d -o $(OUT_DIR)/boundary-x2-exact/boundary-check $(SRC_DIR)/fixed_boundary_main.c $(OUT_DIR)/boundary-x2-exact/kernels.o

scalar:
	mkdir -p $(OUT_DIR)/scalar
	cd $(OUT_DIR)/scalar && $(RISCV_CC) $(SCALAR_FLAGS) -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -c $(SRC_DIR)/kernels.c -o kernels.o
	$(RISCV_CC) $(SCALAR_FLAGS) -c $(SRC_DIR)/main.c -o $(OUT_DIR)/scalar/main.o
	$(RISCV_CC) -static -fno-lto -march=rv64gc -mabi=lp64d -mtune=rocket -o $(OUT_DIR)/scalar/memory-kernels $(OUT_DIR)/scalar/main.o $(OUT_DIR)/scalar/kernels.o
	cd $(OUT_DIR)/scalar && $(RISCV_CC) $(SCALAR_FLAGS) -S $(SRC_DIR)/kernels.c -o kernels.s

rocket:
	mkdir -p $(OUT_DIR)/rocket
	cd $(OUT_DIR)/rocket && $(RISCV_CC) $(ROCKET_FLAGS) -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -c $(SRC_DIR)/kernels.c -o kernels.o
	$(RISCV_CC) -O3 -static -fno-lto -march=rv64gcv_zvbb -mabi=lp64d -mtune=rocket -mrvv-vector-bits=scalable -fvect-cost-model=dynamic -c $(SRC_DIR)/main.c -o $(OUT_DIR)/rocket/main.o
	$(RISCV_CC) -static -fno-lto -march=rv64gcv_zvbb -mabi=lp64d -mtune=rocket -mrvv-vector-bits=scalable -fvect-cost-model=dynamic -o $(OUT_DIR)/rocket/memory-kernels $(OUT_DIR)/rocket/main.o $(OUT_DIR)/rocket/kernels.o
	cd $(OUT_DIR)/rocket && $(RISCV_CC) $(ROCKET_FLAGS) -S $(SRC_DIR)/kernels.c -o kernels.s

saturn-x1:
	mkdir -p $(OUT_DIR)/saturn-x1
	profile_flags=$$($(PROFILE_TOOL) --profile $(PROFILE_DIR)/profile-x1.json --tune saturn-refv256d128) && test -n "$$profile_flags" && cd $(OUT_DIR)/saturn-x1 && $(RISCV_CC) $(SATURN_FLAGS) $$profile_flags -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -c $(SRC_DIR)/kernels.c -o kernels.o
	$(RISCV_CC) $(SATURN_FLAGS) $$($(PROFILE_TOOL) --profile $(PROFILE_DIR)/profile-x1.json --tune saturn-refv256d128) -c $(SRC_DIR)/main.c -o $(OUT_DIR)/saturn-x1/main.o
	$(RISCV_CC) -static -fno-lto $(SATURN_FLAGS) $$($(PROFILE_TOOL) --profile $(PROFILE_DIR)/profile-x1.json --tune saturn-refv256d128) -o $(OUT_DIR)/saturn-x1/memory-kernels $(OUT_DIR)/saturn-x1/main.o $(OUT_DIR)/saturn-x1/kernels.o
	cd $(OUT_DIR)/saturn-x1 && $(RISCV_CC) $(SATURN_FLAGS) $$($(PROFILE_TOOL) --profile $(PROFILE_DIR)/profile-x1.json --tune saturn-refv256d128) -S $(SRC_DIR)/kernels.c -o kernels.s

saturn-x2:
	mkdir -p $(OUT_DIR)/saturn-x2
	profile_flags=$$($(PROFILE_TOOL) --profile $(PROFILE_DIR)/profile-x2.json --tune saturn-refv256d128) && test -n "$$profile_flags" && cd $(OUT_DIR)/saturn-x2 && $(RISCV_CC) $(SATURN_FLAGS) $$profile_flags -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -c $(SRC_DIR)/kernels.c -o kernels.o
	$(RISCV_CC) $(SATURN_FLAGS) $$($(PROFILE_TOOL) --profile $(PROFILE_DIR)/profile-x2.json --tune saturn-refv256d128) -c $(SRC_DIR)/main.c -o $(OUT_DIR)/saturn-x2/main.o
	$(RISCV_CC) -static -fno-lto $(SATURN_FLAGS) $$($(PROFILE_TOOL) --profile $(PROFILE_DIR)/profile-x2.json --tune saturn-refv256d128) -o $(OUT_DIR)/saturn-x2/memory-kernels $(OUT_DIR)/saturn-x2/main.o $(OUT_DIR)/saturn-x2/kernels.o
	cd $(OUT_DIR)/saturn-x2 && $(RISCV_CC) $(SATURN_FLAGS) $$($(PROFILE_TOOL) --profile $(PROFILE_DIR)/profile-x2.json --tune saturn-refv256d128) -S $(SRC_DIR)/kernels.c -o kernels.s

saturn-issue-only:
	mkdir -p $(OUT_DIR)/saturn-issue-only
	profile_flags=$$($(PROFILE_TOOL) --profile profile-direct-strided-issue-only.json --tune saturn-refv256d128) && test -n "$$profile_flags" && cd $(OUT_DIR)/saturn-issue-only && $(RISCV_CC) $(SATURN_FLAGS) $$profile_flags -fopt-info-vec-all=vectorization.txt -fdump-tree-vect-details -c $(SRC_DIR)/kernels.c -o kernels.o
	$(RISCV_CC) $(SATURN_FLAGS) $$($(PROFILE_TOOL) --profile profile-direct-strided-issue-only.json --tune saturn-refv256d128) -c $(SRC_DIR)/main.c -o $(OUT_DIR)/saturn-issue-only/main.o
	$(RISCV_CC) -static -fno-lto $(SATURN_FLAGS) $$($(PROFILE_TOOL) --profile profile-direct-strided-issue-only.json --tune saturn-refv256d128) -o $(OUT_DIR)/saturn-issue-only/memory-kernels $(OUT_DIR)/saturn-issue-only/main.o $(OUT_DIR)/saturn-issue-only/kernels.o
	cd $(OUT_DIR)/saturn-issue-only && $(RISCV_CC) $(SATURN_FLAGS) $$($(PROFILE_TOOL) --profile profile-direct-strided-issue-only.json --tune saturn-refv256d128) -S $(SRC_DIR)/kernels.c -o kernels.s
