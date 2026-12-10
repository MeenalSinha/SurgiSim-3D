"""Strict Pydantic v2 request/response contracts for Host-to-QNX communication."""
from __future__ import annotations

import math
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class Position3D(BaseModel):
    x: float = Field(..., ge=-10.0, le=10.0)
    y: float = Field(..., ge=-10.0, le=10.0)
    z: float = Field(..., ge=-10.0, le=10.0)

    @field_validator("x", "y", "z")
    @classmethod
    def check_finite(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("Coordinate must be finite")
        return float(v)


class ActionProposal(BaseModel):
    protocol_version: int = Field(default=1, ge=1, le=1)
    request_id: str = Field(..., min_length=1, max_length=64)
    sequence_num: int = Field(..., ge=1)
    session_id: str = Field(..., min_length=1, max_length=64)
    action_id: str = Field(..., min_length=1, max_length=64)
    organ: str = Field(..., pattern=r"^(liver|brain|kidney)$")
    action_type: str = Field(..., pattern=r"^(incision|probe|biopsy|cauterize)$")
    position: Position3D
    coordinate_frame: str = Field(default="organ_local_cartesian", min_length=1, max_length=64)
    anatomy_version: str = Field(default="1.0.0", min_length=1, max_length=32)
    policy_version: str = Field(default="1.0.0", min_length=1, max_length=32)
    patient_baseline_risk: float = Field(..., ge=0.0, le=1.0)
    request_timestamp_utc: str = Field(..., min_length=10, max_length=64)

    @field_validator("patient_baseline_risk")
    @classmethod
    def check_risk_finite(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("patient_baseline_risk must be finite")
        return float(v)


class QnxSafetyDecision(BaseModel):
    protocol_version: int = Field(default=1, ge=1, le=1)
    request_id: str = Field(..., min_length=1, max_length=64)
    sequence_num: int = Field(..., ge=1)
    decision_status: Literal["ALLOW", "FLAG", "BLOCK"]
    applicable_rule_ids: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)
    processing_duration_ns: int = Field(..., ge=0)
    deadline_ns: int = Field(..., gt=0)
    deadline_met: bool
    supervisor_health: Literal["HEALTHY", "DEGRADED", "FAULT_LATCHED", "INITIALIZING", "UNKNOWN"]
    policy_version: str = Field(..., min_length=1, max_length=32)
    policy_sha256: str = Field(..., min_length=64, max_length=64)


class QnxHealthResponse(BaseModel):
    protocol_version: int = Field(default=1, ge=1, le=1)
    request_id: str = Field(..., min_length=1, max_length=64)
    supervisor_health: str = Field(..., min_length=1, max_length=32)
    gateway_health: str = Field(default="HEALTHY", min_length=1, max_length=32)
    monitor_health: str = Field(default="HEALTHY", min_length=1, max_length=32)
    policy_version: str = Field(..., min_length=1, max_length=32)
    policy_sha256: Optional[str] = Field(default=None, min_length=64, max_length=64)
    uptime_ms: int = Field(default=0, ge=0)
