CROSS ?= riscv64-unknown-linux-gnu-
CC = $(CROSS)gcc
CFLAGS = -O2 -march=rv64imafdc -mabi=lp64 -mcmodel=medany -mno-relax -ffreestanding -fno-builtin -nostdlib -nostartfiles -static -fno-pic -Wall
stub.elf: start.S stub.c stub.ld
	$(CC) $(CFLAGS) -T stub.ld start.S stub.c -o $@ -lgcc
clean:
	rm -f stub.elf
stub_hpm.elf: start.S stub.c stub.ld
	$(CC) $(CFLAGS) -DRVS_HPM -T stub.ld start.S stub.c -o $@ -lgcc
