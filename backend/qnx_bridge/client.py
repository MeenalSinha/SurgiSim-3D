"""Asynchronous TCP client for FastAPI-to-QNX Gateway communication."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Optional

from pydantic import ValidationError

from core.logging import get_logger
from qnx_bridge.exceptions import (
    QnxBridgeError,
    QnxFramingError,
    QnxIntegrityError,
    QnxPolicyMismatchError,
    QnxTimeoutError,
    QnxUnavailableError,
)
from qnx_bridge.framing import encode_frame, read_frame
from qnx_bridge.health import BridgeHealthStatus, ReplayProtectionCache
from qnx_bridge.integrity import validate_hmac_key
from qnx_bridge.models import ActionProposal, QnxHealthResponse, QnxSafetyDecision
from qnx_bridge.protocol import MsgType

log = get_logger("surgisim.qnx_bridge")


class QnxBridgeClient:
    """Asyncio TCP client implementing SRT1 binary framing + HMAC-SHA256 + replay protection."""

    def __init__(
        self,
        host: str,
        port: int,
        hmac_key: Optional[bytes],
        connect_timeout_ms: int = 500,
        request_timeout_ms: int = 1000,
        max_message_bytes: int = 16384,
        reconnect_backoff_ms: int = 200,
        replay_cache_capacity: int = 4096,
        expected_policy_version: Optional[str] = "1.0.0",
        expected_policy_sha256: Optional[str] = None,
    ) -> None:
        self.host = host
        self.port = port
        self._hmac_key = hmac_key
        self.connect_timeout_s = connect_timeout_ms / 1000.0
        self.request_timeout_s = request_timeout_ms / 1000.0
        self.max_message_bytes = max_message_bytes
        self.reconnect_backoff_s = reconnect_backoff_ms / 1000.0
        self.expected_policy_version = expected_policy_version
        self.expected_policy_sha256 = expected_policy_sha256

        self._reader: Optional[asyncio.StreamReader] = None
        self._writer: Optional[asyncio.StreamWriter] = None
        self._lock = asyncio.Lock()
        self.replay_cache = ReplayProtectionCache(max_capacity=replay_cache_capacity)
        self.health = BridgeHealthStatus()

    def _require_hmac_key(self) -> bytes:
        if self._hmac_key is None:
            raise QnxIntegrityError(
                "QNX_IPC_HMAC_KEY is not configured; failing closed",
                reason_code="HMAC_KEY_MISSING",
            )
        return validate_hmac_key(self._hmac_key)

    async def _connect_locked(self) -> None:
        if self._writer is not None and not self._writer.is_closing():
            return
        try:
            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port),
                timeout=self.connect_timeout_s,
            )
            self.health.connected = True
        except asyncio.TimeoutError as exc:
            self.health.connected = False
            raise QnxTimeoutError(
                f"Timed out connecting to QNX gateway at {self.host}:{self.port}"
            ) from exc
        except OSError as exc:
            self.health.connected = False
            raise QnxUnavailableError(
                f"Cannot reach QNX gateway at {self.host}:{self.port}: {exc}"
            ) from exc

    async def _reset_connection_locked(self) -> None:
        writer = self._writer
        self._reader = None
        self._writer = None
        self.health.connected = False
        if writer is not None:
            try:
                writer.close()
                await asyncio.wait_for(writer.wait_closed(), timeout=0.2)
            except Exception:
                pass

    async def close(self) -> None:
        async with self._lock:
            await self._reset_connection_locked()

    async def _exchange_locked(
        self,
        req_type: MsgType,
        expected_resp_type: MsgType,
        payload: dict,
    ) -> dict:
        key = self._require_hmac_key()
        frame = encode_frame(req_type, payload, key, self.max_message_bytes)
        await self._connect_locked()
        assert self._writer is not None and self._reader is not None

        try:
            self._writer.write(frame)
            await asyncio.wait_for(self._writer.drain(), timeout=self.request_timeout_s)
            resp_type, resp_payload = await asyncio.wait_for(
                read_frame(self._reader, key, self.max_message_bytes),
                timeout=self.request_timeout_s,
            )
        except asyncio.TimeoutError as exc:
            await self._reset_connection_locked()
            raise QnxTimeoutError("QNX gateway request timed out") from exc
        except QnxBridgeError:
            await self._reset_connection_locked()
            raise
        except OSError as exc:
            await self._reset_connection_locked()
            raise QnxUnavailableError(f"QNX gateway socket error: {exc}") from exc

        if resp_type != expected_resp_type:
            await self._reset_connection_locked()
            raise QnxFramingError(
                f"Unexpected response msg_type {resp_type}; expected {expected_resp_type}"
            )
        return resp_payload

    async def send_action_proposal(self, proposal: ActionProposal) -> QnxSafetyDecision:
        """Send a validated ActionProposal to QNX gateway and validate the QnxSafetyDecision."""
        async with self._lock:
            self.health.total_requests += 1
            try:
                self.replay_cache.register_outbound(
                    proposal.request_id, proposal.session_id, proposal.sequence_num
                )
                raw = await self._exchange_locked(
                    MsgType.ACTION_PROPOSAL,
                    MsgType.SAFETY_DECISION,
                    proposal.model_dump(mode="json"),
                )
                try:
                    decision = QnxSafetyDecision.model_validate(raw)
                except ValidationError as exc:
                    raise QnxFramingError(f"Invalid QnxSafetyDecision schema: {exc}") from exc

                self.replay_cache.verify_inbound(
                    proposal.request_id,
                    proposal.sequence_num,
                    decision.request_id,
                    decision.sequence_num,
                )

                if (
                    self.expected_policy_version is not None
                    and decision.policy_version != self.expected_policy_version
                ):
                    raise QnxPolicyMismatchError(
                        f"Policy version mismatch: expected {self.expected_policy_version}, got {decision.policy_version}"
                    )
                if (
                    self.expected_policy_sha256 is not None
                    and decision.policy_sha256.lower() != self.expected_policy_sha256.lower()
                ):
                    raise QnxPolicyMismatchError("Policy SHA-256 mismatch with QNX supervisor")

                self.health.supervisor_health = decision.supervisor_health
                self.health.policy_version = decision.policy_version
                self.health.policy_sha256 = decision.policy_sha256
                self.health.last_error = None
                self.health.last_reason_code = None
                self.health.last_checked_utc = datetime.now(timezone.utc).isoformat()
                return decision
            except QnxBridgeError as exc:
                self.health.total_failures += 1
                self.health.last_error = str(exc)
                self.health.last_reason_code = exc.reason_code
                self.health.last_checked_utc = datetime.now(timezone.utc).isoformat()
                log.warning(
                    "qnx_bridge.fail_closed",
                    extra={"reason_code": exc.reason_code, "error": str(exc)},
                )
                raise

    async def check_health(self, request_id: str) -> QnxHealthResponse:
        """Send HEALTH_REQ to QNX gateway and return validated QnxHealthResponse."""
        async with self._lock:
            try:
                raw = await self._exchange_locked(
                    MsgType.HEALTH_REQ,
                    MsgType.HEALTH_RESP,
                    {"protocol_version": 1, "request_id": request_id},
                )
                try:
                    resp = QnxHealthResponse.model_validate(raw)
                except ValidationError as exc:
                    raise QnxFramingError(f"Invalid QnxHealthResponse schema: {exc}") from exc

                if resp.request_id != request_id:
                    raise QnxFramingError("Stale HEALTH_RESP request_id mismatch")
                self.health.supervisor_health = resp.supervisor_health
                self.health.policy_version = resp.policy_version
                self.health.policy_sha256 = resp.policy_sha256
                self.health.last_checked_utc = datetime.now(timezone.utc).isoformat()
                return resp
            except QnxBridgeError as exc:
                self.health.last_error = str(exc)
                self.health.last_reason_code = exc.reason_code
                self.health.last_checked_utc = datetime.now(timezone.utc).isoformat()
                raise
