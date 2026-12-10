#include "surgisim/status/status_codes.h"

const char *surgisim_status_str(surgisim_status_t status) {
    switch (status) {
        case SURGISIM_OK:                   return "OK";
        case SURGISIM_ERR_INVALID_ARG:      return "ERR_INVALID_ARG";
        case SURGISIM_ERR_CONFIG_MISSING:   return "ERR_CONFIG_MISSING";
        case SURGISIM_ERR_CONFIG_PARSE:     return "ERR_CONFIG_PARSE";
        case SURGISIM_ERR_CONFIG_INVALID:   return "ERR_CONFIG_INVALID";
        case SURGISIM_ERR_POLICY_MISSING:   return "ERR_POLICY_MISSING";
        case SURGISIM_ERR_POLICY_INVALID:   return "ERR_POLICY_INVALID";
        case SURGISIM_ERR_IO:               return "ERR_IO";
        case SURGISIM_ERR_NOMEM:            return "ERR_NOMEM";
        case SURGISIM_ERR_IPC_CONNECT:      return "ERR_IPC_CONNECT";
        case SURGISIM_ERR_IPC_SEND:         return "ERR_IPC_SEND";
        case SURGISIM_ERR_IPC_RECEIVE:      return "ERR_IPC_RECEIVE";
        case SURGISIM_ERR_IPC_REPLY:        return "ERR_IPC_REPLY";
        case SURGISIM_ERR_IPC_TIMEOUT:      return "ERR_IPC_TIMEOUT";
        case SURGISIM_ERR_PROTOCOL_VERSION: return "ERR_PROTOCOL_VERSION";
        case SURGISIM_ERR_PROTOCOL_INVALID: return "ERR_PROTOCOL_INVALID";
        case SURGISIM_ERR_NOT_READY:        return "ERR_NOT_READY";
        case SURGISIM_ERR_SHUTDOWN:         return "ERR_SHUTDOWN";
        default:                            return "ERR_UNKNOWN";
    }
}
