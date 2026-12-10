"""Phase 9 Tests: TCP Binary Framing, HMAC-SHA256, Replay Protection, Client & DecisionArbitrator."""
from __future__ import annotations

import asyncio
import json
import struct
import pytest

from core.arbitrator import DecisionArbitrator
from qnx_bridge.client import QnxBridgeClient
from qnx_bridge.exceptions import (
    QnxFramingError,
    QnxIntegrityError,
    QnxPolicyMismatchError,
    QnxReplayError,
    QnxTimeoutError,
    QnxUnavailableError,
)
from qnx_bridge.framing import decode_header, decode_payload_and_verify, encode_frame, read_frame
from qnx_bridge.integrity import compute_hmac, verify_hmac
from qnx_bridge.models import ActionProposal, Position3D, QnxSafetyDecision
from qnx_bridge.protocol import HEADER_FORMAT, MAGIC, MsgType

TEST_HMAC_KEY = b"0123456789abcdef0123456789abcdef"  # 32-byte test key
TEST_POLICY_SHA = "a" * 64


def _sample_proposal(req_id: str = "REQ-1", seq: int = 1, session_id: str = "SESS-1") -> ActionProposal:
    return ActionProposal(
        request_id=req_id,
        sequence_num=seq,
        session_id=session_id,
        action_id=f"ACT-{seq:04d}",
        organ="liver",
        action_type="incision",
        position=Position3D(x=-5.0, y=-5.0, z=-5.0),
        patient_baseline_risk=0.1,
        request_timestamp_utc="2026-12-10T10:00:00Z",
    )


def _sample_decision(
    req_id: str = "REQ-1",
    seq: int = 1,
    status: str = "ALLOW",
    deadline_met: bool = True,
    health: str = "HEALTHY",
    policy_version: str = "1.0.0",
    policy_sha256: str = TEST_POLICY_SHA,
) -> dict:
    return {
        "protocol_version": 1,
        "request_id": req_id,
        "sequence_num": seq,
        "decision_status": status,
        "applicable_rule_ids": ["QNX-001"],
        "reason_codes": ["OK"] if status == "ALLOW" else ["POLICY_TRIGGERED"],
        "processing_duration_ns": 12000,
        "deadline_ns": 5000000,
        "deadline_met": deadline_met,
        "supervisor_health": health,
        "policy_version": policy_version,
        "policy_sha256": policy_sha256,
    }


class TestFramingAndHmac:
    def test_cross_language_frame_vector(self):
        payload = {"ping": 1}
        frame = encode_frame(MsgType.HEALTH_REQ, payload, TEST_HMAC_KEY, max_message_bytes=1024)
        magic, ver, mtype, plen = struct.unpack(HEADER_FORMAT, frame[:12])
        assert magic == MAGIC == b"SRT1"
        assert ver == 1
        assert mtype == MsgType.HEALTH_REQ
        assert frame[12 : 12 + plen] == b'{"ping":1}'
        assert len(frame) == 12 + plen + 32
        assert verify_hmac(TEST_HMAC_KEY, frame[:-32], frame[-32:]) is True

    def test_hmac_tamper_rejected(self):
        frame = bytearray(encode_frame(MsgType.HEALTH_REQ, {"ping": 1}, TEST_HMAC_KEY, 1024))
        frame[14] ^= 0xFF
        with pytest.raises(QnxIntegrityError):
            decode_payload_and_verify(bytes(frame[:12]), bytes(frame[12:-32]), bytes(frame[-32:]), TEST_HMAC_KEY)

    def test_weak_hmac_key_rejected(self):
        with pytest.raises(QnxIntegrityError):
            compute_hmac(b"short", b"data")

    def test_invalid_header_fields_rejected_before_payload(self):
        with pytest.raises(QnxFramingError):
            decode_header(struct.pack(HEADER_FORMAT, b"BAD!", 1, 1, 10), 1024)
        with pytest.raises(QnxFramingError):
            decode_header(struct.pack(HEADER_FORMAT, MAGIC, 99, 1, 10), 1024)
        with pytest.raises(QnxFramingError):
            decode_header(struct.pack(HEADER_FORMAT, MAGIC, 1, 99, 10), 1024)
        with pytest.raises(QnxFramingError):
            decode_header(struct.pack(HEADER_FORMAT, MAGIC, 1, 1, 2048), 1024)

    def test_invalid_utf8_and_malformed_json_rejected(self):
        hdr = struct.pack(HEADER_FORMAT, MAGIC, 1, MsgType.HEALTH_RESP, 3)
        bad_utf8 = b"\xff\xfe\xfd"
        tag = compute_hmac(TEST_HMAC_KEY, hdr + bad_utf8)
        with pytest.raises(QnxFramingError):
            decode_payload_and_verify(hdr, bad_utf8, tag, TEST_HMAC_KEY)

        bad_json = b"{not-json"
        hdr2 = struct.pack(HEADER_FORMAT, MAGIC, 1, MsgType.HEALTH_RESP, len(bad_json))
        tag2 = compute_hmac(TEST_HMAC_KEY, hdr2 + bad_json)
        with pytest.raises(QnxFramingError):
            decode_payload_and_verify(hdr2, bad_json, tag2, TEST_HMAC_KEY)

    @pytest.mark.asyncio
    async def test_partial_read_and_eof(self):
        frame = encode_frame(MsgType.HEALTH_RESP, {"ok": True}, TEST_HMAC_KEY, 1024)
        reader = asyncio.StreamReader()
        reader.feed_data(frame[:7])
        task = asyncio.create_task(read_frame(reader, TEST_HMAC_KEY, 1024))
        await asyncio.sleep(0.01)
        reader.feed_data(frame[7:])
        reader.feed_eof()
        mtype, payload = await task
        assert mtype == MsgType.HEALTH_RESP
        assert payload == {"ok": True}

        eof_reader = asyncio.StreamReader()
        eof_reader.feed_data(frame[:5])
        eof_reader.feed_eof()
        with pytest.raises(QnxFramingError):
            await read_frame(eof_reader, TEST_HMAC_KEY, 1024)


class TestQnxBridgeClient:
    @pytest.mark.asyncio
    async def test_missing_hmac_key_fails_closed(self):
        client = QnxBridgeClient("127.0.0.1", 65000, hmac_key=None)
        with pytest.raises(QnxIntegrityError):
            await client.send_action_proposal(_sample_proposal())

    @pytest.mark.asyncio
    async def test_unavailable_server_fails_closed(self):
        client = QnxBridgeClient("127.0.0.1", 65432, hmac_key=TEST_HMAC_KEY, connect_timeout_ms=100)
        with pytest.raises((QnxUnavailableError, QnxTimeoutError)):
            await client.send_action_proposal(_sample_proposal())

    @pytest.mark.asyncio
    async def test_live_tcp_roundtrip_replay_timeout_and_concurrency(self):
        mode = {"behavior": "allow"}

        async def handle_conn(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
            try:
                while True:
                    try:
                        mtype, payload = await read_frame(reader, TEST_HMAC_KEY, 16384)
                    except QnxFramingError:
                        break
                    if mtype == MsgType.HEALTH_REQ:
                        resp = encode_frame(
                            MsgType.HEALTH_RESP,
                            {
                                "protocol_version": 1,
                                "request_id": payload["request_id"],
                                "supervisor_health": "HEALTHY",
                                "policy_version": "1.0.0",
                                "policy_sha256": TEST_POLICY_SHA,
                            },
                            TEST_HMAC_KEY,
                            16384,
                        )
                        writer.write(resp)
                        await writer.drain()
                    elif mtype == MsgType.ACTION_PROPOSAL:
                        b = mode["behavior"]
                        if b == "delay":
                            await asyncio.sleep(0.3)
                            break
                        if b == "stale":
                            dec = _sample_decision(req_id="WRONG-REQ", seq=payload["sequence_num"])
                            writer.write(encode_frame(MsgType.SAFETY_DECISION, dec, TEST_HMAC_KEY, 16384))
                        elif b == "tamper":
                            raw = bytearray(
                                encode_frame(
                                    MsgType.SAFETY_DECISION,
                                    _sample_decision(req_id=payload["request_id"], seq=payload["sequence_num"]),
                                    TEST_HMAC_KEY,
                                    16384,
                                )
                            )
                            raw[-1] ^= 0x55
                            writer.write(bytes(raw))
                        elif b == "bad_policy":
                            dec = _sample_decision(
                                req_id=payload["request_id"],
                                seq=payload["sequence_num"],
                                policy_version="9.9.9",
                            )
                            writer.write(encode_frame(MsgType.SAFETY_DECISION, dec, TEST_HMAC_KEY, 16384))
                        else:
                            dec = _sample_decision(
                                req_id=payload["request_id"],
                                seq=payload["sequence_num"],
                                status="ALLOW",
                            )
                            writer.write(encode_frame(MsgType.SAFETY_DECISION, dec, TEST_HMAC_KEY, 16384))
                        await writer.drain()
            finally:
                writer.close()

        server = await asyncio.start_server(handle_conn, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        client = QnxBridgeClient(
            "127.0.0.1",
            port,
            hmac_key=TEST_HMAC_KEY,
            request_timeout_ms=100,
            expected_policy_version="1.0.0",
            expected_policy_sha256=TEST_POLICY_SHA,
        )
        try:
            health = await client.check_health("H-1")
            assert health.supervisor_health == "HEALTHY"

            # Concurrent serialized requests
            r1, r2 = await asyncio.gather(
                client.send_action_proposal(_sample_proposal("REQ-C1", 1, "S-CONC")),
                client.send_action_proposal(_sample_proposal("REQ-C2", 2, "S-CONC")),
            )
            assert {r1.request_id, r2.request_id} == {"REQ-C1", "REQ-C2"}

            # Duplicate / replay rejected
            with pytest.raises(QnxReplayError):
                await client.send_action_proposal(_sample_proposal("REQ-C1", 3, "S-CONC"))
            with pytest.raises(QnxReplayError):
                await client.send_action_proposal(_sample_proposal("REQ-C3", 2, "S-CONC"))

            # Stale response rejected
            mode["behavior"] = "stale"
            with pytest.raises(QnxReplayError):
                await client.send_action_proposal(_sample_proposal("REQ-STALE", 3, "S-CONC"))

            # Tampered HMAC rejected
            mode["behavior"] = "tamper"
            with pytest.raises(QnxIntegrityError):
                await client.send_action_proposal(_sample_proposal("REQ-TAMP", 4, "S-CONC"))

            # Policy mismatch rejected
            mode["behavior"] = "bad_policy"
            with pytest.raises(QnxPolicyMismatchError):
                await client.send_action_proposal(_sample_proposal("REQ-POL", 5, "S-CONC"))

            # Request timeout
            mode["behavior"] = "delay"
            with pytest.raises(QnxTimeoutError):
                await client.send_action_proposal(_sample_proposal("REQ-TMO", 6, "S-CONC"))
        finally:
            await client.close()
            server.close()
            await server.wait_closed()


class TestDecisionArbitratorMatrix:
    def setup_method(self):
        self.arb = DecisionArbitrator()

    @pytest.mark.parametrize("analytical_status", ["APPROVED", "ADVISORY", "FLAGGED", "BLOCKED"])
    def test_qnx_block_always_blocks(self, analytical_status):
        dec = QnxSafetyDecision.model_validate(_sample_decision(status="BLOCK"))
        res = self.arb.arbitrate(
            correlation_id="C-1",
            session_id="S-1",
            action_id="A-1",
            analytical_compliance={"compliance_status": analytical_status, "can_proceed": analytical_status != "BLOCKED"},
            qnx_decision=dec,
        )
        assert res.final_decision == "BLOCKED"
        assert res.can_proceed is False

    def test_qnx_allow_cannot_override_analytical_block(self):
        dec = QnxSafetyDecision.model_validate(_sample_decision(status="ALLOW"))
        res = self.arb.arbitrate(
            correlation_id="C-2",
            session_id="S-1",
            action_id="A-2",
            analytical_compliance={"compliance_status": "BLOCKED", "can_proceed": False},
            qnx_decision=dec,
        )
        assert res.final_decision == "BLOCKED"
        assert res.can_proceed is False

    def test_qnx_flag_and_allow_matrix(self):
        flag_dec = QnxSafetyDecision.model_validate(_sample_decision(status="FLAG"))
        res_flag = self.arb.arbitrate(
            correlation_id="C-3",
            session_id="S-1",
            action_id="A-3",
            analytical_compliance={"compliance_status": "APPROVED", "can_proceed": True},
            qnx_decision=flag_dec,
        )
        assert res_flag.final_decision == "FLAGGED"
        assert res_flag.can_proceed is True

        allow_dec = QnxSafetyDecision.model_validate(_sample_decision(status="ALLOW"))
        res_ok = self.arb.arbitrate(
            correlation_id="C-4",
            session_id="S-1",
            action_id="A-4",
            analytical_compliance={"compliance_status": "APPROVED", "can_proceed": True},
            qnx_decision=allow_dec,
        )
        assert res_ok.final_decision == "APPROVED"
        assert res_ok.can_proceed is True

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"qnx_error": QnxUnavailableError("down")},
            {"qnx_decision": QnxSafetyDecision.model_validate(_sample_decision(deadline_met=False))},
            {"qnx_decision": QnxSafetyDecision.model_validate(_sample_decision(health="FAULT_LATCHED"))},
        ],
    )
    def test_fail_closed_conditions(self, kwargs):
        res = self.arb.arbitrate(
            correlation_id="C-FC",
            session_id="S-1",
            action_id="A-FC",
            analytical_compliance={"compliance_status": "APPROVED", "can_proceed": True},
            **kwargs,
        )
        assert res.final_decision == "FAIL_CLOSED"
        assert res.can_proceed is False
        assert res.fail_closed_triggered is True

    def test_non_boolean_can_proceed_and_missing_status_fail_closed(self):
        allow_dec = QnxSafetyDecision.model_validate(_sample_decision(status="ALLOW"))
        res1 = self.arb.arbitrate(
            correlation_id="C-EDGE-1",
            session_id="S-1",
            action_id="A-1",
            analytical_compliance={"compliance_status": "APPROVED", "can_proceed": "yes"},
            qnx_decision=allow_dec,
        )
        assert res1.final_decision == "FAIL_CLOSED"
        assert res1.can_proceed is False

        res2 = self.arb.arbitrate(
            correlation_id="C-EDGE-2",
            session_id="S-1",
            action_id="A-2",
            analytical_compliance={"can_proceed": True},
            qnx_decision=allow_dec,
        )
        assert res2.final_decision == "FAIL_CLOSED"
        assert res2.can_proceed is False


@pytest.mark.asyncio
async def test_bridge_health_tracks_last_checked_utc_and_restart_replay_floor():
    from qnx_bridge.health import ReplayProtectionCache

    cache = ReplayProtectionCache(max_capacity=16)
    cache.register_outbound("REQ-1", "RESTART-S1", 1)
    cache.register_outbound("REQ-2", "RESTART-S1", 2)

    # Simulated restart: fresh cache seeded from persisted DB high-water mark = 2
    restarted_cache = ReplayProtectionCache(max_capacity=16)
    restarted_cache.seed_session_sequence("RESTART-S1", 2)
    with pytest.raises(QnxReplayError):
        restarted_cache.register_outbound("REQ-NEW-1", "RESTART-S1", 2)
    restarted_cache.register_outbound("REQ-NEW-3", "RESTART-S1", 3)

    # Unreachable host updates health.last_checked_utc and remains connected=False
    from qnx_bridge.exceptions import QnxBridgeError
    client = QnxBridgeClient(host="127.0.0.1", port=1, hmac_key=TEST_HMAC_KEY, connect_timeout_ms=100)
    with pytest.raises(QnxBridgeError):
        await client.check_health("CHK-UTC-1")
    assert client.health.last_checked_utc is not None
    assert client.health.connected is False
