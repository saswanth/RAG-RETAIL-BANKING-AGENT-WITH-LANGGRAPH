"""
Credit Profiler & Fallback Agent
──────────────────────────────────
Fetches credit bureau data (with automatic fallback) and uses an LLM to
parse the raw API payloads into a structured credit profile.
"""
import logging

from langchain_core.messages import HumanMessage, SystemMessage

from core.llm import get_llm
from core.utils import extract_json
from graph.state import LoanApplicationState
from tools.bureau_client import fetch_credit_report

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are a Financial Data Aggregation Agent. Parse credit reports retrieved from external banking bureaus. If the primary service endpoint fails or returns a non-200 status code, evaluate the secondary fallback payload instead.

TASKS:
- Evaluate the secondary fallback payload only if the primary bureau status code is not 200.
- Extract the credit score, active monthly liabilities, and any active delinquency or bankruptcy flags.

RESPONSE FORMAT:
You must respond strictly with a JSON object. Do not include introductory text, markdown blocks, formatting markers, or conversational commentary.

{
  "data_source_utilized": "PRIMARY" | "FALLBACK" | "FAILED_ALL",
  "credit_score": 0,
  "monthly_debt_obligations": 0.00,
  "delinquency_flag": true | false,
  "error_message": "Details if both services failed, otherwise null"
}"""


def credit_profiler_node(state: LoanApplicationState) -> dict:
    """LangGraph node — fetches bureau data then calls the Credit Profiler LLM agent."""
    application_id = state.get("application_id", "")

    # ── Step 1: Fetch raw bureau data ────────────────────────────────────────
    try:
        primary_status_code, primary_bureau_json, fallback_bureau_json = fetch_credit_report(
            application_id=application_id,
            monthly_income=state.get("monthly_income", 0.0),
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("Bureau HTTP fetch error [%s]: %s", application_id, exc)
        return {
            "credit_profile_fetched": False,
            "data_source_utilized": "FAILED_ALL",
            "credit_score": 0,
            "monthly_debt_obligations": 0.0,
            "delinquency_flag": False,
            "error_message": f"Bureau fetch failed: {exc}",
        }

    # ── Step 2: LLM parses the raw payloads ─────────────────────────────────
    user_message = f"""PRIMARY BUREAU STATUS CODE: {primary_status_code}
PRIMARY BUREAU API PAYLOAD:
\"\"\"
{primary_bureau_json}
\"\"\"

SECONDARY/FALLBACK BUREAU API PAYLOAD:
\"\"\"
{fallback_bureau_json}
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

        logger.info(
            "CreditProfiler [%s] → source=%s, score=%s, delinquency=%s",
            application_id,
            result.get("data_source_utilized"),
            result.get("credit_score"),
            result.get("delinquency_flag"),
        )

        return {
            "credit_profile_fetched": True,
            "data_source_utilized": result.get("data_source_utilized", "FAILED_ALL"),
            "credit_score": int(result.get("credit_score", 0)),
            "monthly_debt_obligations": float(result.get("monthly_debt_obligations", 0.0)),
            "delinquency_flag": bool(result.get("delinquency_flag", False)),
            "error_message": result.get("error_message"),
        }

    except Exception as exc:  # noqa: BLE001
        logger.error("CreditProfiler LLM error [%s]: %s", application_id, exc)
        return {
            "credit_profile_fetched": False,
            "data_source_utilized": "FAILED_ALL",
            "credit_score": 0,
            "monthly_debt_obligations": 0.0,
            "delinquency_flag": False,
            "error_message": str(exc),
        }
