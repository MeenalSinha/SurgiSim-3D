"""HMAC-SHA256 integrity helpers with constant-time verification."""
from __future__ import annotations

import hashlib
import hmac

from qnx_bridge.exceptions import QnxIntegrityError
from qnx_bridge.protocol import HMAC_SIZE, MIN_HMAC_KEY_BYTES


def validate_hmac_key(key: bytes) -> bytes:
    """Validate that an HMAC key is non-empty and meets minimum byte length."""
    if not isinstance(key, (bytes, bytearray)) or len(key) < MIN_HMAC_KEY_BYTES:
        raise QnxIntegrityError(
            f"HMAC key must be at least {MIN_HMAC_KEY_BYTES} bytes",
            reason_code="HMAC_KEY_MISSING_OR_WEAK",
        )
    return bytes(key)


def compute_hmac(key: bytes, data: bytes) -> bytes:
    """Compute 32-byte HMAC-SHA256 over header + payload bytes."""
    validated_key = validate_hmac_key(key)
    return hmac.new(validated_key, data, hashlib.sha256).digest()


def verify_hmac(key: bytes, data: bytes, tag: bytes) -> bool:
    """Constant-time verification of a 32-byte HMAC-SHA256 tag."""
    if not isinstance(tag, (bytes, bytearray)) or len(tag) != HMAC_SIZE:
        return False
    expected = compute_hmac(key, data)
    return hmac.compare_digest(expected, bytes(tag))
