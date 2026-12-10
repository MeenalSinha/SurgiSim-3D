# Override GNU Make's built-in default 'cc' so qcc is actually selected
ifeq ($(origin CC),default)
    CC := qcc
endif

TARGET_ARCH ?= gcc_ntox86_64
BUILD_TYPE ?= release
CFLAGS_BASE := -V$(TARGET_ARCH) -Iinclude -Wall -Wextra -Werror -std=c11

ifeq ($(BUILD_TYPE),debug)
    CFLAGS := $(CFLAGS_BASE) -g -O0 -DDEBUG
else
    CFLAGS := $(CFLAGS_BASE) -O2 -DNDEBUG
endif

# Tests must NEVER have assertions disabled via -DNDEBUG
TEST_CFLAGS := $(CFLAGS_BASE) -g -O1 -UNDEBUG
LDFLAGS := -lm

OUT_DIR := build/$(BUILD_TYPE)

COMMON_SRCS := \
	src/status/status_codes.c \
	src/common/lifecycle.c \
	src/common/time_util.c \
	src/logging/logger.c \
	src/crypto/sha256.c \
	src/crypto/hmac_sha256.c \
	src/gateway/tcp_bridge.c \
	src/config/json_min.c \
	src/config/runtime_config.c \
	src/config/policy_config.c \
	src/protocol/ipc_validation.c \
	src/supervisor/safety_engine.c \
	src/rt/scheduler.c \
	src/monitor/watchdog.c \
	src/telemetry/telemetry.c

IPC_SRCS := src/ipc/qnx_ipc.c

APPS := \
	$(OUT_DIR)/qnx_supervisor \
	$(OUT_DIR)/qnx_gateway \
	$(OUT_DIR)/qnx_monitor

TESTS := \
	$(OUT_DIR)/test_foundation \
	$(OUT_DIR)/test_protocol \
	$(OUT_DIR)/test_safety_and_telemetry \
	$(OUT_DIR)/test_gateway_bridge \
	$(OUT_DIR)/test_qnx_ipc

.PHONY: all clean check-env tests

all: check-env $(APPS) $(TESTS)

tests: check-env $(TESTS)

check-env:
ifndef QNX_HOST
	$(error QNX_HOST is not set. Source qnxsdp-env.sh first.)
endif
ifndef QNX_TARGET
	$(error QNX_TARGET is not set. Source qnxsdp-env.sh first.)
endif
ifeq ($(filter %qcc,$(CC)),)
	$(error CC='$(CC)' is not QNX qcc. Set CC=qcc or do not override CC with a host compiler.)
endif
	@command -v $(CC) >/dev/null 2>&1 || { echo "ERROR: $(CC) not found on PATH"; exit 1; }

$(OUT_DIR):
	mkdir -p $(OUT_DIR)

$(OUT_DIR)/qnx_supervisor: apps/qnx_supervisor/main.c $(COMMON_SRCS) $(IPC_SRCS) | $(OUT_DIR)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

$(OUT_DIR)/qnx_gateway: apps/qnx_gateway/main.c $(COMMON_SRCS) $(IPC_SRCS) | $(OUT_DIR)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

$(OUT_DIR)/qnx_monitor: apps/qnx_monitor/main.c $(COMMON_SRCS) $(IPC_SRCS) | $(OUT_DIR)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

$(OUT_DIR)/test_foundation: tests/unit/test_foundation.c $(COMMON_SRCS) | $(OUT_DIR)
	$(CC) $(TEST_CFLAGS) -o $@ $^ $(LDFLAGS)

$(OUT_DIR)/test_protocol: tests/unit/test_protocol.c $(COMMON_SRCS) | $(OUT_DIR)
	$(CC) $(TEST_CFLAGS) -o $@ $^ $(LDFLAGS)

$(OUT_DIR)/test_safety_and_telemetry: tests/unit/test_safety_and_telemetry.c $(COMMON_SRCS) | $(OUT_DIR)
	$(CC) $(TEST_CFLAGS) -o $@ $^ $(LDFLAGS)

$(OUT_DIR)/test_qnx_ipc: tests/ipc/test_qnx_ipc.c $(COMMON_SRCS) $(IPC_SRCS) | $(OUT_DIR)
	$(CC) $(TEST_CFLAGS) -o $@ $^ $(LDFLAGS)

clean:
	rm -rf build
