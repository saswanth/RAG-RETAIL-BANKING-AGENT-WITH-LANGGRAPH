"""
Pydantic request / response models for the Loan Origination REST API.
"""
from typing import List, Optional
from pydantic import BaseModel, Field


# ── Request models ──────────────────────────────────────────────────────────

class ApplicantInfo(BaseModel):
    first_name: str = Field(..., example="John")
    last_name: str = Field(..., example="Doe")
    dob: str = Field(..., description="Date of birth in YYYY-MM-DD format", example="1990-05-15")
    id_number: str = Field(..., example="DL1234567890")


class FinancialInfo(BaseModel):
    monthly_income: float = Field(..., gt=0, example=8000.00)
    monthly_debts: float = Field(..., ge=0, example=2200.00)


class DocumentInfo(BaseModel):
    ocr_text: str = Field(
        ...,
        description="Raw text extracted from the applicant's uploaded government-issued ID.",
        example="JOHN DOE DOB: 1990-05-15 DL1234567890 EXP: 2029-05-15",
    )


class LoanApplicationRequest(BaseModel):
    application_id: str = Field(..., example="APP-20260527-001")
    applicant: ApplicantInfo
    financial: FinancialInfo
    documents: DocumentInfo


# ── Response models ─────────────────────────────────────────────────────────

class LoanApplicationResponse(BaseModel):
    application_id: str
    final_decision: str                  # AUTO_APPROVE | AUTO_DECLINE | HUMAN_REVIEW
    risk_tier: str                       # LOW | MEDIUM | HIGH
    calculated_dti_ratio: float
    credit_score: int
    identity_verified: bool
    confidence_score: float
    data_source_utilized: str
    delinquency_flag: bool
    discrepancies_found: List[str]
    underwriting_justification: str
    audit_trail_commentary: str
    routing_justification: str
    error_message: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    service: str
