GCC ?= /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc
PLUGIN_DIR := $(shell $(GCC) -print-file-name=plugin)
CXX ?= g++
BDP_DIR ?= /tmp
all: bdprof.so bdp_rt.o
bdprof.so: bdprof.cc
	$(CXX) -std=gnu++17 -shared -fPIC -fno-rtti -O2 -Wall -Wno-unused-parameter -I$(PLUGIN_DIR)/include -o $@ $<
bdp_rt.o: bdp_rt.c
	$(GCC) -O2 -march=rv64gc -mabi=lp64d -DBDP_DEFAULT_DIR=\"$(BDP_DIR)\" -c -o $@ $<
clean:
	rm -f bdprof.so bdp_rt.o
