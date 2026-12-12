# SPDX-License-Identifier: GPL-2.0-only
# Invoke from repository root with make -C userspace/kernel-id <target>.
CROSS_CC ?= aarch64-linux-gnu-gcc
CROSS_READELF ?= aarch64-linux-gnu-readelf
QEMU ?= qemu-aarch64
OUT ?= out
FLAGS = -std=c11 -Os -Wall -Wextra -Werror -fno-ident
STATIC_FLAGS = -static -Wl,--build-id=none
WRAPS = -Wl,--wrap=getpid,--wrap=uname,--wrap=nanosleep,--wrap=reboot,--wrap=pause
TEST = ../../tests/userspace/test_kernel_id.c

.PHONY: all host-test arm-test verify clean
all: $(OUT)/init verify

$(OUT):
	mkdir -p $@

$(OUT)/init: init.c | $(OUT)
	$(CROSS_CC) $(FLAGS) $(STATIC_FLAGS) -s -o $@ $<

verify: $(OUT)/init
	$(CROSS_READELF) -h -l -d $< > $(OUT)/init.elf.txt
	grep -E 'Machine:.*AArch64' $(OUT)/init.elf.txt
	grep -E 'Class:.*ELF64' $(OUT)/init.elf.txt
	! grep -E 'INTERP|NEEDED|DYNAMIC' $(OUT)/init.elf.txt

$(OUT)/host-init.o: init.c | $(OUT)
	$(CC) $(FLAGS) -Dmain=diag_main -c -o $@ $<

$(OUT)/host-test: $(TEST) $(OUT)/host-init.o
	$(CC) $(FLAGS) -o $@ $^ $(WRAPS)

host-test: $(OUT)/host-test
	./$(OUT)/host-test

$(OUT)/arm-init.o: init.c | $(OUT)
	$(CROSS_CC) $(FLAGS) -Dmain=diag_main -c -o $@ $<

$(OUT)/arm-test: $(TEST) $(OUT)/arm-init.o
	$(CROSS_CC) $(FLAGS) $(STATIC_FLAGS) -o $@ $^ $(WRAPS)

arm-test: $(OUT)/arm-test
	$(QEMU) ./$(OUT)/arm-test

clean:
	rm -rf -- $(OUT)
