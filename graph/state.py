from typing import Optional
from typing_extensions import TypedDict


class LoanApplicationState(TypedDict, total=False):
    # ── Application identity ────────────────────────────────────────────────
    application_id: str

    # ── Applicant form fields (supplied by caller) ──────────────────────────
    form_first_name: str
    form_last_name: str
    form_dob: str           # YYYY-MM-DD
    form_id_number: str
    raw_ocr_text: str       # Raw text extracted from the uploaded ID document

    # ── Financial inputs (supplied by caller) ───────────────────────────────
    monthly_income: float
    monthly_debts: float    # Caller-stated debts; refined by credit profiler

    # ── Document & KYC verification results ─────────────────────────────────
    identity_verified: bool
    confidence_score: float
    discrepancies_found: list
    audit_trail_commentary: str
    doc_verify_attempts: int   # incremented each time document_verifier runs

    # ── Credit profiler results ──────────────────────────────────────────────
    credit_profile_fetched: bool
    data_source_utilized: str   # "PRIMARY" | "FALLBACK" | "FAILED_ALL"
    credit_score: int
    monthly_debt_obligations: float
    delinquency_flag: bool

    # ── Risk / DTI assessment results ───────────────────────────────────────
    dti_calculated: bool
    calculated_dti_ratio: float
    risk_tier: str              # "LOW" | "MEDIUM" | "HIGH" | ""
    human_review_required: bool
    underwriting_justification: str

    # ── Orchestrator routing output ──────────────────────────────────────────
    next_step: str
    routing_justification: str
    required_keys_missing: list

    # ── Final workflow outcome ───────────────────────────────────────────────
    final_decision: str         # "AUTO_APPROVE" | "AUTO_DECLINE" | "HUMAN_REVIEW"

    # ── Error tracking ───────────────────────────────────────────────────────
    error_message: Optional[str]
