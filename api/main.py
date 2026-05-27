"""
FastAPI Application — Retail Banking Loan Origination API
──────────────────────────────────────────────────────────
Exposes the LangGraph multi-agent workflow as a REST service.

Start the server:
    uvicorn api.main:app --reload --port 8000
"""
import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from api.models import HealthResponse, LoanApplicationRequest, LoanApplicationResponse
from graph.workflow import loan_origination_graph

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Retail Banking Loan Origination AI Agent",
    description=(
        "Enterprise multi-agent system powered by LangGraph that automates the "
        "end-to-end retail loan origination lifecycle: identity verification → "
        "credit profiling → risk/DTI assessment → final underwriting decision."
    ),
    version="1.0.0",
)


# ── Health check ─────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    return HealthResponse(status="healthy", service="retail-banking-loan-origination")


# ── Loan origination endpoint ─────────────────────────────────────────────────

@app.post(
    "/loan/apply",
    response_model=LoanApplicationResponse,
    tags=["Loan Origination"],
    summary="Submit a new loan application",
    description=(
        "Runs the full multi-agent loan origination workflow synchronously and "
        "returns the final underwriting decision together with all intermediate "
        "agent outputs for audit purposes."
    ),
)
def apply_for_loan(request: LoanApplicationRequest) -> LoanApplicationResponse:
    logger.info("New loan application received: %s", request.application_id)

    # Build the initial LangGraph state from the HTTP request
    initial_state = {
        "application_id": request.application_id,
        # Applicant form data
        "form_first_name": request.applicant.first_name,
        "form_last_name": request.applicant.last_name,
        "form_dob": request.applicant.dob,
        "form_id_number": request.applicant.id_number,
        "raw_ocr_text": request.documents.ocr_text,
        # Financial inputs
        "monthly_income": request.financial.monthly_income,
        "monthly_debts": request.financial.monthly_debts,
        # Workflow flags — all start as False / empty
        "identity_verified": False,
        "credit_profile_fetched": False,
        "dti_calculated": False,
        "risk_tier": "",
        "human_review_required": False,
        # Defaults for optional fields
        "confidence_score": 0.0,
        "doc_verify_attempts": 0,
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

    try:
        final_state = loan_origination_graph.invoke(initial_state)
    except Exception as exc:
        logger.exception("Workflow execution failed for %s", request.application_id)
        raise HTTPException(status_code=500, detail=f"Workflow error: {exc}") from exc

    logger.info(
        "Loan application %s completed → %s",
        request.application_id,
        final_state.get("final_decision"),
    )

    return LoanApplicationResponse(
        application_id=final_state.get("application_id", request.application_id),
        final_decision=final_state.get("final_decision", "UNKNOWN"),
        risk_tier=final_state.get("risk_tier", ""),
        calculated_dti_ratio=final_state.get("calculated_dti_ratio", 0.0),
        credit_score=final_state.get("credit_score", 0),
        identity_verified=final_state.get("identity_verified", False),
        confidence_score=final_state.get("confidence_score", 0.0),
        data_source_utilized=final_state.get("data_source_utilized", ""),
        delinquency_flag=final_state.get("delinquency_flag", False),
        discrepancies_found=final_state.get("discrepancies_found", []),
        underwriting_justification=final_state.get("underwriting_justification", ""),
        audit_trail_commentary=final_state.get("audit_trail_commentary", ""),
        routing_justification=final_state.get("routing_justification", ""),
        error_message=final_state.get("error_message"),
    )
