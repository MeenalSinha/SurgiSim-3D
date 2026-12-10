CC ?= qcc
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

$(OUT_DIR):
	mkdir -p $(OUT_DIR)

$(TARGET): src/main.c | $(OUT_DIR)
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -rf $(OUT_DIR)
