"""Scenario 14: Invalid Configuration — mandatory startup validation rejects unsafe configs."""
from __future__ import annotations

from pathlib import Path
import pytest
from pydantic import ValidationError
from core.config import Settings
from agents.compliance_agent import ComplianceGuardrailAgent


def test_invalid_configuration_fails_closed(tmp_path):
    with pytest.raises(ValidationError):
        Settings(app_env="production", jwt_secret=None, qnx_bridge_enabled=False)
    with pytest.raises(ValidationError):
        Settings(app_env="production", jwt_secret="x" * 40, qnx_bridge_enabled=True, qnx_ipc_hmac_key=None)
    with pytest.raises(ValidationError):
        Settings(database_url="mysql+pymysql://localhost/db")
    with pytest.raises(ValidationError):
        Settings(jwt_algorithm="RS256")

    bad_rules = tmp_path / "empty_rules.json"
    bad_rules.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        ComplianceGuardrailAgent(rules_path=bad_rules)
