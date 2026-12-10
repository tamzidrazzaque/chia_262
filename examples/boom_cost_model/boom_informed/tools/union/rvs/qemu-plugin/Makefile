# Build: make QEMU_SRC=/path/to/qemu-9.2.x
QEMU_SRC ?= ../../qemu/qemu-9.2.4
CFLAGS = -O2 -fPIC -Wall -Wno-misleading-indentation $(shell pkg-config --cflags glib-2.0) -I$(QEMU_SRC)/include/qemu
librvckpt.so: rvckpt.c
	$(CC) $(CFLAGS) -shared -o $@ $< $(shell pkg-config --libs glib-2.0)
clean:
	rm -f librvckpt.so
