# SPDX-License-Identifier: GPL-2.0-only
# Invoke from repository root with make -C userspace/adapter-status <target>.
CROSS_CC ?= aarch64-linux-gnu-gcc
CROSS_READELF ?= aarch64-linux-gnu-readelf
QEMU ?= qemu-aarch64
OUT ?= out
# Mandatory explicit input, no guessed/default kernel release.
RELEASE_FILE ?=
PYTHON ?= python3
FLAGS = -std=c11 -Os -Wall -Wextra -Werror -fno-ident
RELEASE_HEADER = $(OUT)/expected-release.h
STATIC_FLAGS = -static -Wl,--build-id=none
WRAPS = -Wl,--wrap=getpid,--wrap=uname,--wrap=clock_gettime,--wrap=clock_nanosleep,--wrap=nanosleep,--wrap=reboot,--wrap=pause,--wrap=fstatfs,--wrap=statx,--wrap=mount,--wrap=readdir,--wrap=open,--wrap=pipe2,--wrap=fork,--wrap=poll,--wrap=read,--wrap=kill,--wrap=waitpid,--wrap=__read_chk,--wrap=__poll_chk
TEST = ../../tests/userspace/test_adapter_status.c

.PHONY: all host-test sanitizer-test arm-test verify clean FORCE release-test
all: $(OUT)/init verify

$(OUT):
	mkdir -p $@

FORCE:

$(RELEASE_HEADER): FORCE configure-release.py | $(OUT)
	@test -n "$(RELEASE_FILE)" || { echo "RELEASE_FILE required"; exit 1; }
	$(PYTHON) configure-release.py "$(RELEASE_FILE)" "$(OUT)"

release-test:
	$(PYTHON) configure-release.py --self-test

$(OUT)/init: init.c $(RELEASE_HEADER) | $(OUT)
	$(CROSS_CC) $(FLAGS) -I$(OUT) $(STATIC_FLAGS) -s -o $@ $<

verify: $(OUT)/init
	$(CROSS_READELF) -h -l -d $< > $(OUT)/init.elf.txt
	grep -E 'Machine:.*AArch64' $(OUT)/init.elf.txt
	grep -E 'Class:.*ELF64' $(OUT)/init.elf.txt
	! grep -E 'INTERP|NEEDED|DYNAMIC' $(OUT)/init.elf.txt

$(OUT)/host-test: $(TEST) init.c $(RELEASE_HEADER) | $(OUT)
	$(CC) $(FLAGS) -I$(OUT) -o $@ $(TEST) $(WRAPS)

host-test: $(OUT)/host-test
	./$(OUT)/host-test

$(OUT)/sanitizer-test: $(TEST) init.c $(RELEASE_HEADER) | $(OUT)
	$(CC) $(FLAGS) -I$(OUT) -O1 -g -fno-pie -no-pie -fsanitize=address,undefined -fno-omit-frame-pointer -o $@ $(TEST) $(WRAPS)

sanitizer-test: $(OUT)/sanitizer-test
	ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 ./$(OUT)/sanitizer-test

$(OUT)/arm-test: $(TEST) init.c $(RELEASE_HEADER) | $(OUT)
	$(CROSS_CC) $(FLAGS) -I$(OUT) $(STATIC_FLAGS) -o $@ $(TEST) $(WRAPS)

arm-test: $(OUT)/arm-test
	$(QEMU) ./$(OUT)/arm-test

clean:
	rm -rf -- $(OUT)
