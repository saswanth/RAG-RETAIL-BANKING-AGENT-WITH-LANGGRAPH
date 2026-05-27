"""
Integration tests for the full loan origination workflow.
Uses unittest.mock to patch LLM calls so the suite runs without API keys.
"""
import json
from unittest.mock import MagicMock, patch

import pytest

from graph.state import LoanApplicationState
from graph.workflow import build_workflow


# ── Shared mock factories ────────────────────────────────────────────────────

def _llm_response(content: str) -> MagicMock:
    msg = MagicMock()
    msg.content = content
    return msg


# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture()
def base_state() -> LoanApplicationState:
    return {
        "application_id": "TEST-001",
        "form_first_name": "John",
        "form_last_name": "Doe",
        "form_dob": "1990-05-15",
        "form_id_number": "DL1234567890",
        "raw_ocr_text": "JOHN DOE DOB: 1990-05-15 DL1234567890 EXP: 2029-05-15",
        "monthly_income": 8000.0,
        "monthly_debts": 2200.0,
        "identity_verified": False,
        "credit_profile_fetched": False,
        "dti_calculated": False,
        "risk_tier": "",
        "human_review_required": False,
        "confidence_score": 0.0,
        "discrepancies_found": [],
        "audit_trail_commentary": "",
        "credit_score": 0,
        "monthly_debt_obligations": 0.0,
        "delinquency_flag": False,
        "data_source_utilized": "",
        "calculated_dti_ratio": 0.0,
        "underwriting_justification": "",
        "next_step": "",
        "routing_justification": "",
        "required_keys_missing": [],
        "final_decision": "",
        "error_message": None,
    }


# ── Happy path: LOW risk → AUTO_APPROVE ──────────────────────────────────────

@patch("agents.orchestrator.get_llm")
@patch("agents.document_verifier.get_llm")
@patch("agents.credit_profiler.get_llm")
@patch("agents.risk_assessor.get_llm")
def test_auto_approve_flow(
    mock_risk_llm,
    mock_credit_llm,
    mock_doc_llm,
    mock_orch_llm,
    base_state,
):
    """Full happy-path: verified identity + LOW risk → AUTO_APPROVE."""

    # Orchestrator LLM returns different decisions on each call
    orch_responses = [
        json.dumps({"next_step": "DOCUMENT_VERIFIER", "routing_justification": "Not verified", "required_keys_missing": []}),
        json.dumps({"next_step": "CREDIT_PROFILER", "routing_justification": "Identity ok", "required_keys_missing": []}),
        json.dumps({"next_step": "RISK_ASSESSOR", "routing_justification": "Credit fetched", "required_keys_missing": []}),
        json.dumps({"next_step": "AUTO_APPROVE", "routing_justification": "LOW risk", "required_keys_missing": []}),
    ]
    mock_orch_llm.return_value.invoke.side_effect = [
        _llm_response(r) for r in orch_responses
    ]

    mock_doc_llm.return_value.invoke.return_value = _llm_response(json.dumps({
        "identity_verified": True,
        "confidence_score": 0.97,
        "discrepancies_found": [],
        "audit_trail_commentary": "All fields match.",
    }))

    mock_credit_llm.return_value.invoke.return_value = _llm_response(json.dumps({
        "data_source_utilized": "PRIMARY",
        "credit_score": 740,
        "monthly_debt_obligations": 1700.0,
        "delinquency_flag": False,
        "error_message": None,
    }))

    mock_risk_llm.return_value.invoke.return_value = _llm_response(json.dumps({
        "calculated_dti_ratio": 0.2125,
        "risk_tier": "LOW",
        "human_review_required": False,
        "underwriting_justification": "DTI 0.2125 < 0.36 and score 740 >= 700.",
    }))

    graph = build_workflow()
    result = graph.invoke(base_state)

    assert result["final_decision"] == "AUTO_APPROVE"
    assert result["risk_tier"] == "LOW"
    assert result["identity_verified"] is True
    assert result["credit_score"] == 740


# ── HIGH risk → AUTO_DECLINE ─────────────────────────────────────────────────

@patch("agents.orchestrator.get_llm")
@patch("agents.document_verifier.get_llm")
@patch("agents.credit_profiler.get_llm")
@patch("agents.risk_assessor.get_llm")
def test_auto_decline_flow(
    mock_risk_llm,
    mock_credit_llm,
    mock_doc_llm,
    mock_orch_llm,
    base_state,
):
    """HIGH risk applicant → AUTO_DECLINE."""

    orch_responses = [
        json.dumps({"next_step": "DOCUMENT_VERIFIER", "routing_justification": "Not verified", "required_keys_missing": []}),
        json.dumps({"next_step": "CREDIT_PROFILER", "routing_justification": "Identity ok", "required_keys_missing": []}),
        json.dumps({"next_step": "RISK_ASSESSOR", "routing_justification": "Credit fetched", "required_keys_missing": []}),
        json.dumps({"next_step": "AUTO_DECLINE", "routing_justification": "HIGH risk", "required_keys_missing": []}),
    ]
    mock_orch_llm.return_value.invoke.side_effect = [
        _llm_response(r) for r in orch_responses
    ]

    mock_doc_llm.return_value.invoke.return_value = _llm_response(json.dumps({
        "identity_verified": True, "confidence_score": 0.95,
        "discrepancies_found": [], "audit_trail_commentary": "Match.",
    }))

    mock_credit_llm.return_value.invoke.return_value = _llm_response(json.dumps({
        "data_source_utilized": "PRIMARY", "credit_score": 540,
        "monthly_debt_obligations": 4000.0, "delinquency_flag": True, "error_message": None,
    }))

    mock_risk_llm.return_value.invoke.return_value = _llm_response(json.dumps({
        "calculated_dti_ratio": 0.50, "risk_tier": "HIGH",
        "human_review_required": False,
        "underwriting_justification": "DTI 0.50 > 0.45 and score 540 < 600.",
    }))

    graph = build_workflow()
    result = graph.invoke(base_state)

    assert result["final_decision"] == "AUTO_DECLINE"
    assert result["risk_tier"] == "HIGH"


# ── MEDIUM risk → HUMAN_REVIEW ───────────────────────────────────────────────

@patch("agents.orchestrator.get_llm")
@patch("agents.document_verifier.get_llm")
@patch("agents.credit_profiler.get_llm")
@patch("agents.risk_assessor.get_llm")
def test_human_review_flow(
    mock_risk_llm,
    mock_credit_llm,
    mock_doc_llm,
    mock_orch_llm,
    base_state,
):
    """MEDIUM risk applicant → HUMAN_REVIEW."""

    orch_responses = [
        json.dumps({"next_step": "DOCUMENT_VERIFIER", "routing_justification": "Not verified", "required_keys_missing": []}),
        json.dumps({"next_step": "CREDIT_PROFILER", "routing_justification": "Identity ok", "required_keys_missing": []}),
        json.dumps({"next_step": "RISK_ASSESSOR", "routing_justification": "Credit fetched", "required_keys_missing": []}),
        json.dumps({"next_step": "HUMAN_INTERVENTION_PAUSE", "routing_justification": "MEDIUM risk", "required_keys_missing": []}),
    ]
    mock_orch_llm.return_value.invoke.side_effect = [
        _llm_response(r) for r in orch_responses
    ]

    mock_doc_llm.return_value.invoke.return_value = _llm_response(json.dumps({
        "identity_verified": True, "confidence_score": 0.92,
        "discrepancies_found": [], "audit_trail_commentary": "Match.",
    }))

    mock_credit_llm.return_value.invoke.return_value = _llm_response(json.dumps({
        "data_source_utilized": "PRIMARY", "credit_score": 650,
        "monthly_debt_obligations": 3000.0, "delinquency_flag": False, "error_message": None,
    }))

    mock_risk_llm.return_value.invoke.return_value = _llm_response(json.dumps({
        "calculated_dti_ratio": 0.375, "risk_tier": "MEDIUM",
        "human_review_required": True,
        "underwriting_justification": "DTI 0.375 in 0.36–0.45 range.",
    }))

    graph = build_workflow()
    result = graph.invoke(base_state)

    assert result["final_decision"] == "HUMAN_REVIEW"
    assert result["risk_tier"] == "MEDIUM"
    assert result["human_review_required"] is True


# ── Fallback bureau used when primary is down ─────────────────────────────────

@patch("tools.bureau_client.requests.get")
def test_bureau_fallback_on_primary_failure(mock_get, base_state):
    """When the primary bureau returns 503, the fallback should be used."""
    from tools.bureau_client import fetch_credit_report
    import os

    os.environ["PRIMARY_BUREAU_URL"] = "http://primary.example.com"
    os.environ["FALLBACK_BUREAU_URL"] = "http://fallback.example.com"

    primary_resp = MagicMock()
    primary_resp.status_code = 503
    primary_resp.text = json.dumps({"error": "Service unavailable"})

    fallback_resp = MagicMock()
    fallback_resp.status_code = 200
    fallback_resp.text = json.dumps({"fico_score": 710, "recurring_monthly_obligations": 1800.0})

    mock_get.side_effect = [primary_resp, fallback_resp]

    status, primary_json, fallback_json = fetch_credit_report("TEST-001")

    assert status == 503
    assert "error" in json.loads(primary_json)
    assert json.loads(fallback_json)["fico_score"] == 710

    # Cleanup
    del os.environ["PRIMARY_BUREAU_URL"]
    del os.environ["FALLBACK_BUREAU_URL"]
