"""
RAG Retail Bank of India — Loan Origination AI Agent
─────────────────────────────────────────────────────
Run:  C:\\...\\agents\\Scripts\\chainlit.exe run ui/chainlit_app.py --port 8001

Features
────────
• Branded as "RAG Retail Bank of India"
• One-click customer selection from a pre-built dummy customer base
• Zero manual data entry — forms auto-populate on customer click
• Live per-agent step cards as the LangGraph pipeline executes
• Colour-coded final decision banner
• Session-level analytics dashboard
"""

import json
import sys
import os
import logging
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import chainlit as cl
from langgraph.errors import GraphRecursionError

from graph.workflow import loan_origination_graph
from data.customers import CUSTOMER_DATABASE

logger = logging.getLogger(__name__)

# ── Bank identity ─────────────────────────────────────────────────────────────

BANK_NAME = "RAG Retail Bank of India"
BANK_TAGLINE = "Trusted. Intelligent. Instant."

# ── Agent display metadata ────────────────────────────────────────────────────

NODE_META = {
    "orchestrator":       ("🤖", "Orchestrator Agent",           "Routing application to next pipeline stage…"),
    "document_verifier":  ("🔍", "Document & Identity Verifier", "Running KYC / fraud compliance checks…"),
    "credit_profiler":    ("📊", "Credit Profiler",               "Fetching credit bureau data with fallback…"),
    "risk_assessor":      ("⚖️",  "Risk & DTI Assessor",          "Calculating DTI ratio and risk classification…"),
    "human_intervention": ("👤", "Human Intervention",           "Escalating to manual underwriting queue…"),
    "auto_approve":       ("✅", "Auto-Approve",                  "All conditions met — approving automatically."),
    "auto_decline":       ("❌", "Auto-Decline",                  "Risk thresholds exceeded — declining automatically."),
}

# ── Analytics helpers ─────────────────────────────────────────────────────────

def _empty_analytics() -> dict:
    return {
        "total": 0,
        "auto_approve": 0,
        "auto_decline": 0,
        "human_review": 0,
        "credit_scores": [],
        "dti_ratios": [],
        "customers_processed": [],
    }


def _bar(count: int, total: int, width: int = 16) -> str:
    if total == 0:
        return "░" * width
    filled = round((count / total) * width)
    return "▓" * filled + "░" * (width - filled)


def _pct(count: int, total: int) -> str:
    return f"{round((count / total) * 100)}%" if total else "—"


def _analytics_card(analytics: dict) -> str:
    total = analytics["total"]
    approve = analytics["auto_approve"]
    decline = analytics["auto_decline"]
    review = analytics["human_review"]
    scores = analytics["credit_scores"]
    dtis = analytics["dti_ratios"]

    avg_score = round(sum(scores) / len(scores)) if scores else 0
    avg_dti = round(sum(dtis) / len(dtis), 4) if dtis else 0.0

    bar_a = _bar(approve, total)
    bar_d = _bar(decline, total)
    bar_r = _bar(review, total)

    recent = analytics["customers_processed"][-5:]
    recent_rows = "\n".join(
        f"| {r['name']} | `{r['decision']}` | `{r['risk_tier']}` | `{r['dti']:.4f}` | `{r['score']}` |"
        for r in recent
    )

    return f"""## 📊 Session Analytics — {BANK_NAME}

| Metric | Value |
|---|---|
| Total Applications | **{total}** |
| ✅ Auto Approved | **{approve}** ({_pct(approve, total)}) |
| ❌ Auto Declined | **{decline}** ({_pct(decline, total)}) |
| 👤 Human Review | **{review}** ({_pct(review, total)}) |
| Avg Credit Score | **{avg_score}** |
| Avg DTI Ratio | **{avg_dti:.4f}** |

### Decision Distribution
```
✅ APPROVE  {bar_a}  {approve}/{total}
❌ DECLINE  {bar_d}  {decline}/{total}
👤 REVIEW   {bar_r}  {review}/{total}
```

### Recent Applications
| Customer | Decision | Risk Tier | DTI | Score |
|---|---|---|---|---|
{recent_rows if recent_rows else "| — | — | — | — | — |"}
"""


# ── Welcome message ───────────────────────────────────────────────────────────

WELCOME = f"""# 🏦 {BANK_NAME}
### *{BANK_TAGLINE}*

---

Welcome to the **AI-Powered Loan Origination System** built on LangGraph multi-agent orchestration.

**Pipeline agents:**
| | Agent | Responsibility |
|---|---|---|
| 🤖 | Orchestrator | Intelligent workflow routing |
| 🔍 | Document Verifier | KYC & anti-fraud compliance |
| 📊 | Credit Profiler | Bureau aggregation with auto-fallback |
| ⚖️ | Risk & DTI Assessor | Underwriting evaluation |

---

**Commands:**
- Click any customer card below to instantly process their loan application
- Type `analytics` to view session-level decision analytics
- Type `customers` to browse the customer list again
"""


def _customer_actions() -> list:
    return [
        cl.Action(
            name="select_customer",
            payload={"customer_id": cust_id},
            label=f"{c['risk_label']}  {c['display_name']}  —  {c['profile_description']}",
        )
        for cust_id, c in CUSTOMER_DATABASE.items()
    ]


# ── Chainlit lifecycle ────────────────────────────────────────────────────────

@cl.on_chat_start
async def on_chat_start():
    cl.user_session.set("analytics", _empty_analytics())
    await cl.Message(content=WELCOME, author=BANK_NAME).send()
    await cl.Message(
        content="👇 **Select a customer to begin — forms auto-populate instantly:**",
        actions=_customer_actions(),
        author=BANK_NAME,
    ).send()


@cl.on_message
async def on_message(message: cl.Message):
    text = message.content.strip().lower()

    if text in ("analytics", "stats", "dashboard", "report"):
        analytics = cl.user_session.get("analytics", _empty_analytics())
        if analytics["total"] == 0:
            await cl.Message(
                content="No applications processed yet. Click a customer card to begin.",
                author=BANK_NAME,
            ).send()
        else:
            await cl.Message(content=_analytics_card(analytics), author=BANK_NAME).send()
        return

    if text in ("customers", "menu", "home", "start", "list", "back"):
        await cl.Message(
            content="👇 **Select a customer to process:**",
            actions=_customer_actions(),
            author=BANK_NAME,
        ).send()
        return

    await cl.Message(
        content=(
            f"**{BANK_NAME}** — Type `customers` to browse applicants "
            "or `analytics` to view the session dashboard."
        ),
        author=BANK_NAME,
    ).send()


@cl.action_callback("select_customer")
async def on_customer_selected(action: cl.Action):
    customer_id = action.payload.get("customer_id", "")
    customer = CUSTOMER_DATABASE.get(customer_id)
    if not customer:
        await cl.Message(content="⚠️ Customer record not found.", author=BANK_NAME).send()
        return

    await cl.Message(content=_customer_card(customer), author=BANK_NAME).send()

    app_id = f"APP-{customer['id']}-{datetime.now().strftime('%Y%m%d%H%M%S')}"

    initial_state = {
        "application_id": app_id,
        "form_first_name": customer["form_first_name"],
        "form_last_name": customer["form_last_name"],
        "form_dob": customer["form_dob"],
        "form_id_number": customer["form_id_number"],
        "raw_ocr_text": customer["raw_ocr_text"],
        "monthly_income": customer["monthly_income"],
        "monthly_debts": customer["monthly_debts"],
        "identity_verified": False,
        "credit_profile_fetched": False,
        "dti_calculated": False,
        "risk_tier": "",
        "human_review_required": False,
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

    await _stream_workflow(initial_state, customer)


# ── Workflow streaming ────────────────────────────────────────────────────────

async def _stream_workflow(initial_state: dict, customer: dict):
    app_id = initial_state["application_id"]

    await cl.Message(
        content=f"⏳ Processing application **{app_id}** through the AI pipeline…",
        author=BANK_NAME,
    ).send()

    final_state = dict(initial_state)

    try:
        for chunk in loan_origination_graph.stream(
            initial_state,
            config={"recursion_limit": 20},
            stream_mode="updates",
        ):
            for node_name, state_update in chunk.items():
                final_state.update(state_update)
                icon, label, _ = NODE_META.get(node_name, ("⚙️", node_name, ""))
                async with cl.Step(name=f"{icon} {label}") as step:
                    step.output = _format_node_output(node_name, state_update)

    except GraphRecursionError:
        await cl.Message(
            content=(
                "⚠️ **Recursion limit reached.**\n\n"
                "Document verification repeatedly failed. "
                "Application escalated to human review."
            ),
            author=BANK_NAME,
        ).send()
        _update_analytics(final_state, customer, override_decision="HUMAN_REVIEW")
        await _show_next_actions()
        return
    except Exception as exc:  # noqa: BLE001
        await cl.Message(content=f"❌ Pipeline error: `{exc}`", author=BANK_NAME).send()
        return

    await cl.Message(content=_decision_banner(final_state, customer), author=BANK_NAME).send()
    _update_analytics(final_state, customer)
    await _show_next_actions()


async def _show_next_actions():
    await cl.Message(
        content="👇 **Process another applicant, or type `analytics` for the dashboard:**",
        actions=_customer_actions(),
        author=BANK_NAME,
    ).send()


# ── Analytics updater ─────────────────────────────────────────────────────────

def _update_analytics(state: dict, customer: dict, override_decision: str = ""):
    analytics = cl.user_session.get("analytics", _empty_analytics())
    decision = override_decision or state.get("final_decision", "UNKNOWN")
    analytics["total"] += 1

    if decision == "AUTO_APPROVE":
        analytics["auto_approve"] += 1
    elif decision == "AUTO_DECLINE":
        analytics["auto_decline"] += 1
    else:
        analytics["human_review"] += 1

    score = state.get("credit_score", 0)
    dti = state.get("calculated_dti_ratio", 0.0)
    if score:
        analytics["credit_scores"].append(score)
    if dti:
        analytics["dti_ratios"].append(dti)

    analytics["customers_processed"].append({
        "name": customer["display_name"],
        "decision": decision,
        "risk_tier": state.get("risk_tier", "—"),
        "dti": dti,
        "score": score,
    })
    cl.user_session.set("analytics", analytics)


# ── Output formatters ─────────────────────────────────────────────────────────

def _customer_card(c: dict) -> str:
    dti_est = c["monthly_debts"] / c["monthly_income"]
    return f"""### 👤 Applicant — {c['display_name']}  {c['risk_label']}

| Field | Value |
|---|---|
| Customer ID | `{c['id']}` |
| Profile | {c['profile_description']} |
| Gross Monthly Income | `₹{c['monthly_income']:,.0f}` |
| Monthly Debt Obligations | `₹{c['monthly_debts']:,.0f}` |
| Estimated DTI | `{dti_est:.4f}` |
| Date of Birth | `{c['form_dob']}` |
| ID Document No | `{c['form_id_number']}` |

*Submitting to the AI pipeline automatically…*"""


def _format_node_output(node_name: str, update: dict) -> str:
    if node_name == "orchestrator":
        return (
            f"**Next Step:** `{update.get('next_step', '—')}`\n\n"
            f"**Justification:** {update.get('routing_justification', '—')}"
        )
    if node_name == "document_verifier":
        verified = update.get("identity_verified", False)
        attempts = update.get("doc_verify_attempts", "—")
        discrepancies = update.get("discrepancies_found", [])
        disc_text = ("\n\n**Discrepancies:**\n" + "\n".join(f"- {d}" for d in discrepancies)) if discrepancies else ""
        return (
            f"**Identity Verified:** {'✅ Yes' if verified else '❌ No'}\n\n"
            f"**Confidence Score:** `{update.get('confidence_score', 0.0):.2%}`\n\n"
            f"**Attempt #:** `{attempts}`"
            + disc_text
            + f"\n\n**Audit Trail:** {update.get('audit_trail_commentary', '—')}"
        )
    if node_name == "credit_profiler":
        flag = update.get("delinquency_flag", False)
        return (
            f"**Data Source:** `{update.get('data_source_utilized', '—')}`\n\n"
            f"**Credit Score:** `{update.get('credit_score', 0)}`\n\n"
            f"**Monthly Obligations:** `₹{update.get('monthly_debt_obligations', 0.0):,.2f}`\n\n"
            f"**Delinquency / Bankruptcy:** {'⚠️ Yes' if flag else '✅ No'}"
        )
    if node_name == "risk_assessor":
        tier = update.get("risk_tier", "—")
        tier_icon = {"LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🔴"}.get(tier, "⚪")
        return (
            f"**DTI Ratio:** `{update.get('calculated_dti_ratio', 0.0):.4f}`\n\n"
            f"**Risk Tier:** {tier_icon} `{tier}`\n\n"
            f"**Human Review Required:** `{update.get('human_review_required', False)}`\n\n"
            f"**Justification:** {update.get('underwriting_justification', '—')}"
        )
    if node_name in ("auto_approve", "auto_decline", "human_intervention"):
        return f"**Final Decision:** `{update.get('final_decision', '—')}`"
    safe = {k: v for k, v in update.items() if v not in (None, [], "")}
    return f"```json\n{json.dumps(safe, indent=2)}\n```"


def _decision_banner(state: dict, customer: dict) -> str:
    decision = state.get("final_decision", "UNKNOWN")
    risk_tier = state.get("risk_tier", "—")
    tier_icon = {"LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🔴"}.get(risk_tier, "⚪")

    banners = {
        "AUTO_APPROVE": (
            f"## ✅ LOAN APPROVED\n"
            f"> **{BANK_NAME}** has automatically approved this application."
        ),
        "AUTO_DECLINE": (
            f"## ❌ LOAN DECLINED\n"
            f"> **{BANK_NAME}** has automatically declined this application — risk thresholds exceeded."
        ),
        "HUMAN_REVIEW": (
            f"## 👤 REFERRED FOR HUMAN REVIEW\n"
            f"> **{BANK_NAME}** has escalated this application to a human underwriter."
        ),
    }
    banner = banners.get(decision, f"## ⚠️ DECISION: {decision}")

    summary = f"""| Field | Value |
|---|---|
| Application ID | `{state.get('application_id', '—')}` |
| Applicant | **{customer['display_name']}** |
| Final Decision | `{decision}` |
| Risk Tier | {tier_icon} `{risk_tier}` |
| DTI Ratio | `{state.get('calculated_dti_ratio', 0.0):.4f}` |
| Credit Score | `{state.get('credit_score', 0)}` |
| Identity Verified | `{state.get('identity_verified', False)}` |
| KYC Confidence | `{state.get('confidence_score', 0.0):.2%}` |
| Data Source | `{state.get('data_source_utilized', '—')}` |
| Delinquency Flag | `{state.get('delinquency_flag', False)}` |"""

    parts = [banner, "---", "### 📋 Application Summary", summary]
    if state.get("underwriting_justification"):
        parts += ["\n### 📝 Underwriting Justification", state["underwriting_justification"]]
    if state.get("audit_trail_commentary"):
        parts += ["\n### 🔒 KYC Audit Trail", state["audit_trail_commentary"]]

    return "\n\n".join(parts)

