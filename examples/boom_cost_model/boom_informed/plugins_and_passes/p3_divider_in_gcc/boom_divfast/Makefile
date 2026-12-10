GCC ?= /home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc
PLUGIN_DIR := $(shell $(GCC) -print-file-name=plugin)
CXX ?= g++
boom_divfast.so: boom_divfast.cc
	$(CXX) -std=gnu++17 -shared -fPIC -fno-rtti -O2 -Wall -Wno-unused-parameter -I$(PLUGIN_DIR)/include -o $@ $<
clean:
	rm -f boom_divfast.so
