"""Binary framing protocol constants matching IPC_AND_COMMUNICATION_PROTOCOL.md."""
from enum import IntEnum

MAGIC = b"SRT1"  # 0x53525431
PROTOCOL_VERSION = 1
HEADER_FORMAT = "!4sHHI"  # magic (4s), protocol_version (H), msg_type (H), payload_len (I)
HEADER_SIZE = 12
HMAC_SIZE = 32
MIN_HMAC_KEY_BYTES = 32


class MsgType(IntEnum):
    ACTION_PROPOSAL = 1
    SAFETY_DECISION = 2
    HEALTH_REQ = 3
    HEALTH_RESP = 4
