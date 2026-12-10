"""Centralized typed contracts for the 7-agent analytical pipeline."""
from __future__ import annotations

import math
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class ActionInputContract(BaseModel):
    x: float
    y: float
    z: float
    type: str = "incision"

    @field_validator("x", "y", "z")
    @classmethod
    def must_be_finite(cls, v: float) -> float:
        if isinstance(v, bool) or not math.isfinite(float(v)):
            raise ValueError("Non-finite coordinate value")
        return float(v)


class ReasoningStepContract(BaseModel):
    step: int = Field(..., ge=1)
    label: str
    detail: str


class StructureAnalysisItemContract(BaseModel):
    structure: str
    why_dangerous: str
    distance: str
    severity: Literal["critical", "high", "moderate", "low"]
    risk_contribution: str
    clinical_impact: str
    status: str


class ExplanationContract(BaseModel):
    schema_version: str = "1.0.0"
    primary_explanation: str
    action_summary: str
    reasoning_chain: list[ReasoningStepContract]
    structure_analysis: list[StructureAnalysisItemContract]
    safer_alternatives: list[str]
    patient_risk_factors: list[str]
    risk_context: dict[str, Any]
    compliance_context: dict[str, Any]
    reason_codes: list[str]
    inference_meta: dict[str, Any]
    agent: str = "ExplainabilityAgent"
