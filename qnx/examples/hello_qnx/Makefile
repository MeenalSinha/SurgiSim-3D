# Override GNU Make's built-in default 'cc' so qcc is actually selected
ifeq ($(origin CC),default)
    CC := qcc
endif

TARGET_ARCH ?= gcc_ntox86_64
CFLAGS ?= -V$(TARGET_ARCH) -Wall -Wextra -Werror -O2 -std=c11
OUT_DIR ?= build
TARGET := $(OUT_DIR)/hello_qnx

.PHONY: all clean check-env

all: check-env $(TARGET)

check-env:
ifndef QNX_HOST
	$(error QNX_HOST is not set. Source qnxsdp-env.sh before building.)
endif
ifndef QNX_TARGET
	$(error QNX_TARGET is not set. Source qnxsdp-env.sh before building.)
endif
ifeq ($(filter %qcc,$(CC)),)
	$(error CC='$(CC)' is not QNX qcc.)
endif
	@command -v $(CC) >/dev/null 2>&1 || { echo "ERROR: $(CC) not found on PATH"; exit 1; }

$(OUT_DIR):
	mkdir -p $(OUT_DIR)

$(TARGET): src/main.c | $(OUT_DIR)
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -rf $(OUT_DIR)
