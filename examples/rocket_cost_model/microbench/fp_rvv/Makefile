RISCV_CC ?= riscv64-unknown-linux-gnu-gcc
OUT ?= fp-rvv-microbench
CFLAGS ?= -O2 -static -march=rv64gcv_zvbb -mabi=lp64d -mrvv-vector-bits=scalable

.PHONY: all clean
all: $(OUT)

$(OUT): fp_microbench.c fp_kernels.S
	$(RISCV_CC) $(CFLAGS) -o $@ $^

clean:
	rm -f $(OUT)
