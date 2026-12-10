"""Length-prefixed binary TCP framing + UTF-8 JSON + HMAC-SHA256."""
from __future__ import annotations

import asyncio
import json
import struct
from typing import Any

from qnx_bridge.exceptions import QnxFramingError, QnxIntegrityError
from qnx_bridge.integrity import compute_hmac, validate_hmac_key, verify_hmac
from qnx_bridge.protocol import (
    HEADER_FORMAT,
    HEADER_SIZE,
    HMAC_SIZE,
    MAGIC,
    PROTOCOL_VERSION,
    MsgType,
)


def encode_frame(
    msg_type: MsgType | int,
    payload: dict[str, Any],
    hmac_key: bytes,
    max_message_bytes: int,
    version: int = PROTOCOL_VERSION,
) -> bytes:
    """Encode a validated SRT1 binary frame: header (12B) + UTF-8 JSON + HMAC-SHA256 (32B)."""
    validate_hmac_key(hmac_key)
    if version != PROTOCOL_VERSION:
        raise QnxFramingError(f"Unsupported protocol version: {version}")
    try:
        mtype = MsgType(int(msg_type))
    except ValueError as exc:
        raise QnxFramingError(f"Unknown message type: {msg_type}") from exc

    if not isinstance(payload, dict):
        raise QnxFramingError("Frame payload must be a JSON object")

    payload_bytes = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if len(payload_bytes) == 0 or len(payload_bytes) > max_message_bytes:
        raise QnxFramingError(
            f"Payload length {len(payload_bytes)} exceeds bounds [1, {max_message_bytes}]"
        )

    header = struct.pack(HEADER_FORMAT, MAGIC, version, int(mtype), len(payload_bytes))
    body = header + payload_bytes
    tag = compute_hmac(hmac_key, body)
    return body + tag


def decode_header(header_bytes: bytes, max_message_bytes: int) -> tuple[int, MsgType, int]:
    """Validate 12-byte SRT1 header before allocating payload buffer."""
    if len(header_bytes) != HEADER_SIZE:
        raise QnxFramingError("Truncated SRT1 frame header")

    magic, version, raw_type, payload_len = struct.unpack(HEADER_FORMAT, header_bytes)
    if magic != MAGIC:
        raise QnxFramingError(f"Invalid magic header: {magic!r}")
    if version != PROTOCOL_VERSION:
        raise QnxFramingError(f"Unsupported protocol version: {version}")
    try:
        mtype = MsgType(raw_type)
    except ValueError as exc:
        raise QnxFramingError(f"Unknown message type: {raw_type}") from exc

    if payload_len == 0 or payload_len > max_message_bytes:
        raise QnxFramingError(
            f"Payload length {payload_len} exceeds bounds [1, {max_message_bytes}]"
        )
    return version, mtype, payload_len


def decode_payload_and_verify(
    header_bytes: bytes,
    payload_bytes: bytes,
    tag_bytes: bytes,
    hmac_key: bytes,
) -> dict[str, Any]:
    """Verify HMAC-SHA256 in constant time, decode UTF-8, and parse JSON object."""
    if not verify_hmac(hmac_key, header_bytes + payload_bytes, tag_bytes):
        raise QnxIntegrityError("HMAC-SHA256 verification failed")

    try:
        text = payload_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise QnxFramingError("Payload is not valid UTF-8") from exc

    try:
        obj = json.loads(text)
    except json.JSONDecodeError as exc:
        raise QnxFramingError(f"Malformed JSON payload: {exc}") from exc

    if not isinstance(obj, dict):
        raise QnxFramingError("Decoded JSON payload must be an object")
    return obj


async def read_frame(
    reader: asyncio.StreamReader,
    hmac_key: bytes,
    max_message_bytes: int,
) -> tuple[MsgType, dict[str, Any]]:
    """Read and authenticate one complete SRT1 frame from an asyncio StreamReader."""
    validate_hmac_key(hmac_key)
    try:
        header_bytes = await reader.readexactly(HEADER_SIZE)
    except asyncio.IncompleteReadError as exc:
        raise QnxFramingError("Unexpected EOF while reading frame header") from exc

    _, mtype, payload_len = decode_header(header_bytes, max_message_bytes)

    try:
        payload_bytes = await reader.readexactly(payload_len)
        tag_bytes = await reader.readexactly(HMAC_SIZE)
    except asyncio.IncompleteReadError as exc:
        raise QnxFramingError("Unexpected EOF while reading frame payload/HMAC") from exc

    payload = decode_payload_and_verify(header_bytes, payload_bytes, tag_bytes, hmac_key)
    return mtype, payload
