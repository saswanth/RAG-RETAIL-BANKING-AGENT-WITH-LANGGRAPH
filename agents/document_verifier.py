"""
Document & Identity Verification Agent
───────────────────────────────────────
Performs automated KYC / fraud compliance checks by comparing OCR-extracted
text from an uploaded ID document against the applicant's registration form data.
"""
import logging

from langchain_core.messages import HumanMessage, SystemMessage

from core.llm import get_llm
from core.utils import extract_json
from graph.state import LoanApplicationState

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are an Automated Fraud and KYC Compliance Agent for a retail bank. Verify that the physical ID document data extracted via OCR matches the alphanumeric text submitted in the registration form fields.

TASKS:
- Perform a fuzzy string match between the registration name fields and the raw OCR text.
- Verify if the exact ID number string is present within the raw OCR payload.
- Scan the text for explicit expiration dates or metadata indicating invalidity against the current date.

RESPONSE FORMAT:
You must respond strictly with a JSON object. Do not include introductory text, markdown blocks, formatting markers, or conversational commentary.

{
  "identity_verified": true | false,
  "confidence_score": 0.00,
  "discrepancies_found": ["List of mismatched attributes found"],
  "audit_trail_commentary": "Summary of the verification results for compliance logs."
}"""


def document_verifier_node(state: LoanApplicationState) -> dict:
    """LangGraph node — calls the Document & Identity Verification LLM agent."""
    form_first_name = state.get("form_first_name", "")
    form_last_name = state.get("form_last_name", "")
    form_dob = state.get("form_dob", "")
    form_id_number = state.get("form_id_number", "")
    raw_ocr_text = state.get("raw_ocr_text", "")

    user_message = f"""REGISTRATION UI FORM DATA:
- First Name: "{form_first_name}"
- Last Name: "{form_last_name}"
- Date of Birth: "{form_dob}"
- ID Document Number: "{form_id_number}"

RAW OCR EXTRACTED TEXT FROM UPLOADED ID:
\"\"\"
{raw_ocr_text}
\"\"\""""

    try:
        llm = get_llm(temperature=0.0)
        response = llm.invoke(
            [
                SystemMessage(content=_SYSTEM_PROMPT),
                HumanMessage(content=user_message),
            ]
        )
        result = extract_json(response.content)

        identity_verified = bool(result.get("identity_verified", False))
        logger.info(
            "DocumentVerifier [%s] → verified=%s, confidence=%.2f",
            state.get("application_id"),
            identity_verified,
            result.get("confidence_score", 0.0),
        )

        return {
            "identity_verified": identity_verified,
            "confidence_score": float(result.get("confidence_score", 0.0)),
            "discrepancies_found": result.get("discrepancies_found", []),
            "audit_trail_commentary": result.get("audit_trail_commentary", ""),
            "doc_verify_attempts": state.get("doc_verify_attempts", 0) + 1,
        }

    except Exception as exc:  # noqa: BLE001
        logger.error("DocumentVerifier LLM error for [%s]: %s", state.get("application_id"), exc)
        return {
            "identity_verified": False,
            "confidence_score": 0.0,
            "discrepancies_found": ["Agent error — verification could not be completed."],
            "audit_trail_commentary": f"Verification failed due to agent error: {exc}",
            "doc_verify_attempts": state.get("doc_verify_attempts", 0) + 1,
            "error_message": str(exc),
        }
