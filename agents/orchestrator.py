"""
Orchestrator / Supervisor Agent
───────────────────────────────
Reads the current loan application state and decides which worker node
should execute next.  Falls back to deterministic rule-based routing if
the LLM response cannot be parsed.
"""
import json
import logging

from langchain_core.messages import HumanMessage, SystemMessage

from core.llm import get_llm
from core.utils import extract_json
from graph.state import LoanApplicationState

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are the Lead Orchestrator Agent for an enterprise Retail Banking Loan Origination System. Analyze the provided state of a loan application and output the next appropriate workflow node or lifecycle transition strictly based on the defined business logic.

ROUTING LOGIC RULES:
- If 'identity_verified' is false AND 'doc_verify_attempts' is less than 3 -> "DOCUMENT_VERIFIER"
- If 'identity_verified' is false AND 'doc_verify_attempts' is 3 or more -> "HUMAN_INTERVENTION_PAUSE" (too many failed verification attempts)
- If 'identity_verified' is true but 'credit_profile_fetched' is false -> "CREDIT_PROFILER"
- If 'credit_profile_fetched' is true but 'dti_calculated' is false -> "RISK_ASSESSOR"
- If 'risk_tier' is "MEDIUM" or 'human_review_required' is true -> "HUMAN_INTERVENTION_PAUSE"
- If all steps are completed and risk_tier is "LOW" -> "AUTO_APPROVE"
- If all steps are completed and risk_tier is "HIGH" -> "AUTO_DECLINE"

RESPONSE FORMAT:
You must respond strictly with a JSON object. Do not include introductory text, markdown blocks, formatting markers, or conversational commentary.

{
  "next_step": "DOCUMENT_VERIFIER" | "CREDIT_PROFILER" | "RISK_ASSESSOR" | "HUMAN_INTERVENTION_PAUSE" | "AUTO_APPROVE" | "AUTO_DECLINE",
  "routing_justification": "String explanation of the matched condition.",
  "required_keys_missing": ["String array of missing payload attributes"]
}"""


def _rule_based_route(state: LoanApplicationState) -> dict:
    """Deterministic fallback routing — mirrors the LLM prompt logic exactly."""
    identity_verified = state.get("identity_verified", False)
    credit_profile_fetched = state.get("credit_profile_fetched", False)
    dti_calculated = state.get("dti_calculated", False)
    risk_tier = state.get("risk_tier", "")
    human_review_required = state.get("human_review_required", False)
    doc_verify_attempts = state.get("doc_verify_attempts", 0)

    if not identity_verified:
        # After 3 failed verification attempts, escalate to human review instead of looping
        if doc_verify_attempts >= 3:
            step = "HUMAN_INTERVENTION_PAUSE"
            justification = (
                f"Document verification failed after {doc_verify_attempts} attempts; "
                "escalating to human review."
            )
        else:
            step = "DOCUMENT_VERIFIER"
            justification = "identity_verified is false; routing to document verification."
    elif not credit_profile_fetched:
        step = "CREDIT_PROFILER"
        justification = "Identity verified but credit profile not yet fetched."
    elif not dti_calculated:
        step = "RISK_ASSESSOR"
        justification = "Credit profile fetched but DTI/risk not yet calculated."
    elif risk_tier == "MEDIUM" or human_review_required:
        step = "HUMAN_INTERVENTION_PAUSE"
        justification = "Risk tier is MEDIUM or human review flag is set."
    elif dti_calculated and risk_tier == "LOW":
        step = "AUTO_APPROVE"
        justification = "All steps complete and risk tier is LOW."
    elif dti_calculated and risk_tier == "HIGH":
        step = "AUTO_DECLINE"
        justification = "All steps complete and risk tier is HIGH."
    else:
        step = "DOCUMENT_VERIFIER"
        justification = "Unknown state; defaulting to document verification."

    return {
        "next_step": step,
        "routing_justification": justification,
        "required_keys_missing": [],
    }


def orchestrator_node(state: LoanApplicationState) -> dict:
    """LangGraph node — calls the Orchestrator LLM agent."""
    application_state_payload = {
        "application_id": state.get("application_id", ""),
        "identity_verified": state.get("identity_verified", False),
        "credit_profile_fetched": state.get("credit_profile_fetched", False),
        "dti_calculated": state.get("dti_calculated", False),
        "risk_tier": state.get("risk_tier", ""),
        "human_review_required": state.get("human_review_required", False),
        "doc_verify_attempts": state.get("doc_verify_attempts", 0),
    }

    user_message = (
        "CURRENT APPLICATION STATE:\n"
        + json.dumps(application_state_payload, indent=2)
    )

    try:
        llm = get_llm(temperature=0.0)
        response = llm.invoke(
            [
                SystemMessage(content=_SYSTEM_PROMPT),
                HumanMessage(content=user_message),
            ]
        )
        result = extract_json(response.content)
        logger.info(
            "Orchestrator [%s] → %s | %s",
            state.get("application_id"),
            result.get("next_step"),
            result.get("routing_justification"),
        )
        return {
            "next_step": result.get("next_step", ""),
            "routing_justification": result.get("routing_justification", ""),
            "required_keys_missing": result.get("required_keys_missing", []),
        }
    except Exception as exc:  # noqa: BLE001
        logger.warning("Orchestrator LLM failed (%s); using rule-based fallback.", exc)
        return _rule_based_route(state)
