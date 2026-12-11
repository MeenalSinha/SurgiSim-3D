cmake_minimum_required(VERSION 3.16)
if(POLICY CMP0141)
    cmake_policy(SET CMP0141 NEW)
    set(CMAKE_MSVC_DEBUG_INFORMATION_FORMAT "$<IF:$<AND:$<C_COMPILER_ID:MSVC>,$<CONFIG:Debug,RelWithDebInfo>>,Embedded,>")
endif()
project(surgisim_rt_qnx C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

if(MSVC)
    # Use /Z7 (embedded debug info) instead of /Zi to avoid mspdbsrv.exe named-pipe dependency
    string(REPLACE "/Zi" "/Z7" CMAKE_C_FLAGS_DEBUG "${CMAKE_C_FLAGS_DEBUG}")
    string(REPLACE "/Zi" "/Z7" CMAKE_C_FLAGS_RELWITHDEBINFO "${CMAKE_C_FLAGS_RELWITHDEBINFO}")
    add_compile_options(/W4 /WX /D_CRT_SECURE_NO_WARNINGS)
else()
    add_compile_definitions(_POSIX_C_SOURCE=200809L)
    add_compile_options(-Wall -Wextra -Werror)
endif()

include_directories(${CMAKE_CURRENT_SOURCE_DIR}/include)
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/tests)

set(SURGISIM_COMMON_SRCS
    src/status/status_codes.c
    src/common/lifecycle.c
    src/common/time_util.c
    src/logging/logger.c
    src/crypto/sha256.c
    src/crypto/hmac_sha256.c
    src/gateway/tcp_bridge.c
    src/config/json_min.c
    src/config/runtime_config.c
    src/config/policy_config.c
    src/protocol/ipc_validation.c
    src/supervisor/safety_engine.c
    src/rt/scheduler.c
    src/monitor/watchdog.c
    src/telemetry/telemetry.c
)

add_library(surgisim_common STATIC ${SURGISIM_COMMON_SRCS})
if(NOT WIN32)
    target_link_libraries(surgisim_common PUBLIC m)
endif()

enable_testing()
add_executable(test_foundation tests/unit/test_foundation.c)
target_link_libraries(test_foundation surgisim_common)
add_test(NAME test_foundation COMMAND test_foundation WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/..)

add_executable(test_protocol tests/unit/test_protocol.c)
target_link_libraries(test_protocol surgisim_common)
add_test(NAME test_protocol COMMAND test_protocol WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/..)

add_executable(test_safety_and_telemetry tests/unit/test_safety_and_telemetry.c)
target_link_libraries(test_safety_and_telemetry surgisim_common)
add_test(NAME test_safety_and_telemetry COMMAND test_safety_and_telemetry WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/..)

add_executable(test_gateway_bridge tests/unit/test_gateway_bridge.c)
target_link_libraries(test_gateway_bridge surgisim_common)
add_test(NAME test_gateway_bridge COMMAND test_gateway_bridge WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/..)

add_library(surgisim_ipc STATIC src/ipc/qnx_ipc.c)
target_link_libraries(surgisim_ipc surgisim_common)

add_executable(test_qnx_ipc tests/ipc/test_qnx_ipc.c)
target_link_libraries(test_qnx_ipc surgisim_ipc surgisim_common)
add_test(NAME test_qnx_ipc COMMAND test_qnx_ipc WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/..)
set_tests_properties(test_qnx_ipc PROPERTIES SKIP_RETURN_CODE 77)

add_executable(benchmark_safety_engine ../benchmarks/qnx/benchmark_safety_engine.c)
target_link_libraries(benchmark_safety_engine surgisim_common)

if(CMAKE_SYSTEM_NAME STREQUAL "QNX")
    add_executable(qnx_supervisor apps/qnx_supervisor/main.c)
    target_link_libraries(qnx_supervisor surgisim_ipc surgisim_common m)

    add_executable(qnx_gateway apps/qnx_gateway/main.c)
    target_link_libraries(qnx_gateway surgisim_ipc surgisim_common m)

    add_executable(qnx_monitor apps/qnx_monitor/main.c)
    target_link_libraries(qnx_monitor surgisim_ipc surgisim_common m)
endif()
