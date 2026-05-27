"""
Credit Bureau HTTP Client
──────────────────────────
Fetches a credit report from the primary bureau endpoint.
Automatically falls back to the secondary bureau if the primary returns
a non-200 response or is unreachable.
When neither URL is configured (development / demo mode), realistic mock
payloads are returned so the rest of the pipeline can still be exercised.
"""
import json
import logging
import os
from typing import Tuple

import requests
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

_REQUEST_TIMEOUT = 10  # seconds


def _mock_primary(application_id: str) -> dict:
    return {
        "application_id": application_id,
        "credit_score": 720,
        "monthly_liabilities": [
            {"type": "mortgage", "amount": 1200.00},
            {"type": "auto_loan", "amount": 350.00},
            {"type": "credit_card_minimum", "amount": 150.00},
        ],
        "total_monthly_debt": 1700.00,
        "delinquency_records": [],
        "bankruptcy_filed": False,
        "report_date": "2026-05-27",
        "bureau": "MOCK_PRIMARY",
    }


def _mock_fallback(application_id: str) -> dict:
    return {
        "application_id": application_id,
        "fico_score": 718,
        "recurring_monthly_obligations": 1720.00,
        "adverse_events": [],
        "bankruptcy_indicator": False,
        "report_date": "2026-05-27",
        "bureau": "MOCK_FALLBACK",
    }


def fetch_credit_report(
    application_id: str,
    monthly_income: float = 0.0,
) -> Tuple[int, str, str]:
    """
    Returns
    -------
    (primary_status_code, primary_json_str, fallback_json_str)

    Both JSON strings are always populated so the LLM agent can compare them.
    """
    primary_url = os.getenv("PRIMARY_BUREAU_URL", "").strip()
    fallback_url = os.getenv("FALLBACK_BUREAU_URL", "").strip()

    # ── Primary bureau ───────────────────────────────────────────────────────
    if primary_url:
        try:
            resp = requests.get(
                f"{primary_url}/credit-report",
                params={"application_id": application_id},
                timeout=_REQUEST_TIMEOUT,
            )
            primary_status_code = resp.status_code
            primary_bureau_json = resp.text
            logger.info("Primary bureau returned HTTP %s for %s", primary_status_code, application_id)
        except requests.RequestException as exc:
            primary_status_code = 503
            primary_bureau_json = json.dumps({"error": f"Primary bureau unreachable: {exc}"})
            logger.warning("Primary bureau request failed for %s: %s", application_id, exc)
    else:
        # Demo / dev mode — use mock data
        primary_status_code = 200
        primary_bureau_json = json.dumps(_mock_primary(application_id))
        logger.debug("PRIMARY_BUREAU_URL not set; using mock primary data for %s.", application_id)

    # ── Fallback bureau ──────────────────────────────────────────────────────
    if fallback_url:
        try:
            resp = requests.get(
                f"{fallback_url}/credit-report",
                params={"application_id": application_id},
                timeout=_REQUEST_TIMEOUT,
            )
            fallback_bureau_json = resp.text
            logger.info("Fallback bureau returned HTTP %s for %s", resp.status_code, application_id)
        except requests.RequestException as exc:
            fallback_bureau_json = json.dumps({"error": f"Fallback bureau unreachable: {exc}"})
            logger.warning("Fallback bureau request failed for %s: %s", application_id, exc)
    else:
        fallback_bureau_json = json.dumps(_mock_fallback(application_id))
        logger.debug("FALLBACK_BUREAU_URL not set; using mock fallback data for %s.", application_id)

    return primary_status_code, primary_bureau_json, fallback_bureau_json
