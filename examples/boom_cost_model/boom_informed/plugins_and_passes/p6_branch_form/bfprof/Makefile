QEMU_SRC ?= /path/to/qemu-9.2.x
libbfprof.so: bfprof.c
	gcc -O2 -Wall -Wno-misleading-indentation -shared -fPIC $(shell pkg-config --cflags glib-2.0) -I$(QEMU_SRC)/include/qemu -o $@ $<
