QEMU_INC ?= ../../work/qemu
libdivprof.so: divprof.c
	gcc -O2 -shared -fPIC -Wall -I$(QEMU_INC) $(shell pkg-config --cflags glib-2.0) -o $@ $< $(shell pkg-config --libs glib-2.0)
clean:
	rm -f libdivprof.so
