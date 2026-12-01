RISCV_CC ?= riscv64-unknown-linux-gnu-gcc
OUT ?= saturn-memory-rvv-microbench
CFLAGS ?= -O2 -static -fno-tree-vectorize -fno-tree-slp-vectorize -march=rv64gcv_zvbb -mabi=lp64d -mrvv-vector-bits=scalable

.PHONY: all clean
all: $(OUT)

$(OUT): memory_microbench.c memory_kernels.S
	$(RISCV_CC) $(CFLAGS) -o $@ $^

OUT_NAB_STRIDE176 ?= saturn-memory-nab-stride176

.PHONY: nab-stride176
nab-stride176: $(OUT_NAB_STRIDE176)

$(OUT_NAB_STRIDE176): memory_nab_stride176.c memory_nab_stride176.S
	$(RISCV_CC) $(CFLAGS) -o $@ $^

clean:
	rm -f $(OUT) $(OUT_NAB_STRIDE176)
