"""Explicit fail-closed exceptions for the FastAPI-to-QNX communication bridge."""


class QnxBridgeError(Exception):
    """Base exception for all QNX bridge failures (always triggers fail-closed)."""

    reason_code: str = "QNX_BRIDGE_ERROR"

    def __init__(self, message: str, reason_code: str | None = None) -> None:
        super().__init__(message)
        if reason_code:
            self.reason_code = reason_code


class QnxUnavailableError(QnxBridgeError):
    reason_code = "QNX_UNAVAILABLE"


class QnxTimeoutError(QnxBridgeError):
    reason_code = "QNX_TIMEOUT"


class QnxFramingError(QnxBridgeError):
    reason_code = "PROTOCOL_FRAMING_ERROR"


class QnxIntegrityError(QnxBridgeError):
    reason_code = "PROTOCOL_HMAC_INVALID"


class QnxReplayError(QnxBridgeError):
    reason_code = "PROTOCOL_REPLAY_OR_STALE"


class QnxPolicyMismatchError(QnxBridgeError):
    reason_code = "POLICY_VERSION_MISMATCH"
