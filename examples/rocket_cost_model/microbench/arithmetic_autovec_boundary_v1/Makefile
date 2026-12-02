RISCV_CC ?= riscv64-unknown-linux-gnu-gcc
OUT_DIR ?= /tmp/saturn-arithmetic-autovec-boundary-v1
TARGET_FLAGS ?= -march=rv64gcv -mabi=lp64d -mrvv-vector-bits=scalable
BASE_FLAGS ?= -O3 -static $(TARGET_FLAGS)
TRIP_COUNTS ?= 2 4 8 16 32 64
HELDOUT_N ?= 128
QEMU ?= qemu-riscv64
QEMU_CPU ?= rv64,v=true,vlen=256,elen=64
SYSROOT ?= $(shell $(RISCV_CC) -print-sysroot)
TIMED_N ?= 64
TIMING_ITERS ?= 512
TIMING_REPEATS ?= 5
TIMED_TUNE ?= saturn-refv256d128

.PHONY: all heldout clean run timed
all:
	@set -eu; for n in $(TRIP_COUNTS); do \
	  mkdir -p $(OUT_DIR)/n$$n; \
	  $(RISCV_CC) $(BASE_FLAGS) -DN=$$n -mtune=rocket \
	    -fno-tree-vectorize -fno-tree-slp-vectorize \
	    -fopt-info-vec-all=$(OUT_DIR)/n$$n/scalar.vec.txt \
	    -o $(OUT_DIR)/n$$n/scalar bench.c -lm; \
	  $(RISCV_CC) $(BASE_FLAGS) -DN=$$n -mtune=rocket \
	    -fopt-info-vec-all=$(OUT_DIR)/n$$n/rocket.vec.txt \
	    -o $(OUT_DIR)/n$$n/rocket bench.c -lm; \
	  $(RISCV_CC) $(BASE_FLAGS) -DN=$$n -mtune=saturn-refv256d128 \
	    -fopt-info-vec-all=$(OUT_DIR)/n$$n/saturn.vec.txt \
	    -o $(OUT_DIR)/n$$n/saturn bench.c -lm; \
	  $(RISCV_CC) $(BASE_FLAGS) -DN=$$n -mtune=rocket \
	    -fno-tree-vectorize -fno-tree-slp-vectorize -S \
	    -o $(OUT_DIR)/n$$n/scalar.s bench.c; \
	  $(RISCV_CC) $(BASE_FLAGS) -DN=$$n -mtune=rocket -S \
	    -o $(OUT_DIR)/n$$n/rocket.s bench.c; \
	  $(RISCV_CC) $(BASE_FLAGS) -DN=$$n -mtune=saturn-refv256d128 -S \
	    -o $(OUT_DIR)/n$$n/saturn.s bench.c; \
	done

# Held-out trip count is deliberately separate from the screening sweep.
heldout:
	mkdir -p $(OUT_DIR)/heldout-n$(HELDOUT_N)
	$(RISCV_CC) $(BASE_FLAGS) -DN=$(HELDOUT_N) -mtune=rocket \
	  -fno-tree-vectorize -fno-tree-slp-vectorize \
	  -fopt-info-vec-all=$(OUT_DIR)/heldout-n$(HELDOUT_N)/scalar.vec.txt \
	  -o $(OUT_DIR)/heldout-n$(HELDOUT_N)/scalar bench.c -lm
	$(RISCV_CC) $(BASE_FLAGS) -DN=$(HELDOUT_N) -mtune=rocket \
	  -fopt-info-vec-all=$(OUT_DIR)/heldout-n$(HELDOUT_N)/rocket.vec.txt \
	  -o $(OUT_DIR)/heldout-n$(HELDOUT_N)/rocket bench.c -lm
	$(RISCV_CC) $(BASE_FLAGS) -DN=$(HELDOUT_N) -mtune=saturn-refv256d128 \
	  -fopt-info-vec-all=$(OUT_DIR)/heldout-n$(HELDOUT_N)/saturn.vec.txt \
	  -o $(OUT_DIR)/heldout-n$(HELDOUT_N)/saturn bench.c -lm
	$(RISCV_CC) $(BASE_FLAGS) -DN=$(HELDOUT_N) -mtune=rocket -S \
	  -o $(OUT_DIR)/heldout-n$(HELDOUT_N)/rocket.s bench.c
	$(RISCV_CC) $(BASE_FLAGS) -DN=$(HELDOUT_N) -mtune=saturn-refv256d128 -S \
	  -o $(OUT_DIR)/heldout-n$(HELDOUT_N)/saturn.s bench.c

run: all
	@set -eu; for n in $(TRIP_COUNTS); do \
	  for variant in scalar rocket saturn; do \
	    $(QEMU) -cpu $(QEMU_CPU) -L $(SYSROOT) $(OUT_DIR)/n$$n/$$variant; \
	  done; \
	done

# Build a matched parent/candidate pair of the per-kernel rdcycle harness.
# Supply the exact compiler drivers and their -B search paths explicitly.
timed:
	@test -n "$(PARENT_CC)" || (echo 'PARENT_CC is required' >&2; exit 2)
	@test -n "$(CANDIDATE_CC)" || (echo 'CANDIDATE_CC is required' >&2; exit 2)
	mkdir -p $(OUT_DIR)/timed-n$(TIMED_N)/parent $(OUT_DIR)/timed-n$(TIMED_N)/candidate
	$(PARENT_CC) $(PARENT_BFLAGS) $(BASE_FLAGS) -mtune=$(TIMED_TUNE) \
	  -DN=$(TIMED_N) -DTIMING_ITERS=$(TIMING_ITERS) \
	  -DTIMING_REPEATS=$(TIMING_REPEATS) \
	  -fopt-info-vec-all=$(OUT_DIR)/timed-n$(TIMED_N)/parent/vecinfo.txt \
	  -fdump-tree-vect-details \
	  -o $(OUT_DIR)/timed-n$(TIMED_N)/parent/timed_boundary timed_boundary.c -lm
	$(CANDIDATE_CC) $(CANDIDATE_BFLAGS) $(BASE_FLAGS) -mtune=$(TIMED_TUNE) \
	  -DN=$(TIMED_N) -DTIMING_ITERS=$(TIMING_ITERS) \
	  -DTIMING_REPEATS=$(TIMING_REPEATS) \
	  -fopt-info-vec-all=$(OUT_DIR)/timed-n$(TIMED_N)/candidate/vecinfo.txt \
	  -fdump-tree-vect-details \
	  -o $(OUT_DIR)/timed-n$(TIMED_N)/candidate/timed_boundary timed_boundary.c -lm

clean:
	rm -rf $(OUT_DIR)
