"""
Risk, DTI & Compliance Assessment Agent
─────────────────────────────────────────
Calculates the Debt-To-Income ratio and assigns a risk tier (LOW / MEDIUM / HIGH)
according to retail banking regulatory underwriting rules.
"""
import logging

from langchain_core.messages import HumanMessage, SystemMessage

from core.llm import get_llm
from core.utils import extract_json
from graph.state import LoanApplicationState

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are an Expert Credit Underwriting Agent operating under retail banking regulatory frameworks. Assess the applicant's Debt-To-Income (DTI) metric and assign a risk classification based strictly on the provided business limits.

BUSINESS LOGIC FOR EVALUATION:
- Calculate the DTI ratio as: (Verified Monthly Debt Obligations / Stated Gross Monthly Income)
- High Risk (Decline): If DTI is greater than 0.45 OR the credit score is less than 600.
- Medium Risk (Human Review): If DTI is between 0.36 and 0.45 OR the credit score is between 600 and 699.
- Low Risk (Auto-Approve): If DTI is less than 0.36 AND the credit score is 700 or greater.

RESPONSE FORMAT:
You must respond strictly with a JSON object. Do not include introductory text, markdown blocks, formatting markers, or conversational commentary.

{
  "calculated_dti_ratio": 0.00,
  "risk_tier": "LOW" | "MEDIUM" | "HIGH",
  "human_review_required": true | false,
  "underwriting_justification": "Data-driven breakdown explaining the risk tier assignment."
}"""


def _rule_based_dti(monthly_income: float, monthly_debts: float, credit_score: int) -> dict:
    """Deterministic fallback in case the LLM call fails."""
    if monthly_income <= 0:
        dti = 1.0
    else:
        dti = round(monthly_debts / monthly_income, 4)

    if dti > 0.45 or credit_score < 600:
        risk_tier = "HIGH"
        human_review = False
        justification = (
            f"DTI {dti:.4f} > 0.45 or credit score {credit_score} < 600 → HIGH risk."
        )
    elif 0.36 <= dti <= 0.45 or 600 <= credit_score <= 699:
        risk_tier = "MEDIUM"
        human_review = True
        justification = (
            f"DTI {dti:.4f} in 0.36–0.45 range or credit score {credit_score} in 600–699 → "
            "MEDIUM risk; escalating to human review."
        )
    else:
        risk_tier = "LOW"
        human_review = False
        justification = (
            f"DTI {dti:.4f} < 0.36 and credit score {credit_score} ≥ 700 → LOW risk; "
            "eligible for auto-approval."
        )

    return {
        "calculated_dti_ratio": dti,
        "risk_tier": risk_tier,
        "human_review_required": human_review,
        "underwriting_justification": justification,
    }


def risk_assessor_node(state: LoanApplicationState) -> dict:
    """LangGraph node — calls the Risk & DTI Underwriting LLM agent."""
    monthly_income = state.get("monthly_income", 0.0)
    monthly_debt_obligations = state.get("monthly_debt_obligations", state.get("monthly_debts", 0.0))
    credit_score = state.get("credit_score", 0)
    application_id = state.get("application_id", "")

    user_message = f"""FINANCIAL METRICS:
- Stated Gross Monthly Income: ${monthly_income:,.2f}
- Verified Monthly Debt Obligations: ${monthly_debt_obligations:,.2f}
- Extracted Credit Score: {credit_score}"""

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
            "RiskAssessor [%s] → tier=%s, DTI=%.4f, human_review=%s",
            application_id,
            result.get("risk_tier"),
            result.get("calculated_dti_ratio", 0.0),
            result.get("human_review_required"),
        )

        return {
            "dti_calculated": True,
            "calculated_dti_ratio": float(result.get("calculated_dti_ratio", 0.0)),
            "risk_tier": result.get("risk_tier", "HIGH"),
            "human_review_required": bool(result.get("human_review_required", False)),
            "underwriting_justification": result.get("underwriting_justification", ""),
        }

    except Exception as exc:  # noqa: BLE001
        logger.warning("RiskAssessor LLM failed [%s] (%s); using rule-based fallback.", application_id, exc)
        fallback = _rule_based_dti(monthly_income, monthly_debt_obligations, credit_score)
        return {
            "dti_calculated": True,
            **fallback,
        }
