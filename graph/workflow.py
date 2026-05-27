"""
LangGraph Workflow — Loan Origination State Machine
─────────────────────────────────────────────────────
Defines and compiles the StateGraph that wires all agents together.

Graph topology
──────────────
                        ┌──────────────┐
                 START ─► orchestrator │
                        └──────┬───────┘
          conditional edges based on state["next_step"]
           │           │             │           │          │
           ▼           ▼             ▼           ▼          ▼
  document_verifier  credit_profiler  risk_assessor  human_intervention
           │           │             │
           └───────────┴─────────────┘
                        │
                    orchestrator  (loop back)
                        │
                   ┌────┴────┐
                   ▼         ▼
             auto_approve  auto_decline ──► END
"""
import logging
from typing import Literal

from langgraph.graph import END, StateGraph

from agents.orchestrator import orchestrator_node
from agents.document_verifier import document_verifier_node
from agents.credit_profiler import credit_profiler_node
from agents.risk_assessor import risk_assessor_node
from graph.state import LoanApplicationState

logger = logging.getLogger(__name__)

# ── Terminal / sink node implementations ────────────────────────────────────

def auto_approve_node(state: LoanApplicationState) -> dict:
    logger.info("DECISION [%s]: AUTO_APPROVE", state.get("application_id"))
    return {"final_decision": "AUTO_APPROVE"}


def auto_decline_node(state: LoanApplicationState) -> dict:
    logger.info("DECISION [%s]: AUTO_DECLINE", state.get("application_id"))
    return {"final_decision": "AUTO_DECLINE"}


def human_intervention_node(state: LoanApplicationState) -> dict:
    logger.info("DECISION [%s]: HUMAN_REVIEW required", state.get("application_id"))
    return {"final_decision": "HUMAN_REVIEW"}


# ── Routing function (reads orchestrator output from state) ──────────────────

_VALID_STEPS = {
    "DOCUMENT_VERIFIER",
    "CREDIT_PROFILER",
    "RISK_ASSESSOR",
    "HUMAN_INTERVENTION_PAUSE",
    "AUTO_APPROVE",
    "AUTO_DECLINE",
}


def route_from_orchestrator(
    state: LoanApplicationState,
) -> Literal[
    "document_verifier",
    "credit_profiler",
    "risk_assessor",
    "human_intervention",
    "auto_approve",
    "auto_decline",
]:
    next_step = state.get("next_step", "")
    mapping = {
        "DOCUMENT_VERIFIER": "document_verifier",
        "CREDIT_PROFILER": "credit_profiler",
        "RISK_ASSESSOR": "risk_assessor",
        "HUMAN_INTERVENTION_PAUSE": "human_intervention",
        "AUTO_APPROVE": "auto_approve",
        "AUTO_DECLINE": "auto_decline",
    }
    node = mapping.get(next_step)
    if node is None:
        logger.error("Unknown next_step '%s'; routing to document_verifier as safe default.", next_step)
        return "document_verifier"
    return node  # type: ignore[return-value]


# ── Graph construction ───────────────────────────────────────────────────────

def build_workflow() -> StateGraph:
    """Construct and return the compiled LangGraph StateGraph."""
    builder = StateGraph(LoanApplicationState)

    # Register nodes
    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("document_verifier", document_verifier_node)
    builder.add_node("credit_profiler", credit_profiler_node)
    builder.add_node("risk_assessor", risk_assessor_node)
    builder.add_node("human_intervention", human_intervention_node)
    builder.add_node("auto_approve", auto_approve_node)
    builder.add_node("auto_decline", auto_decline_node)

    # Entry point
    builder.set_entry_point("orchestrator")

    # Orchestrator dispatches to the appropriate worker
    builder.add_conditional_edges(
        "orchestrator",
        route_from_orchestrator,
        {
            "document_verifier": "document_verifier",
            "credit_profiler": "credit_profiler",
            "risk_assessor": "risk_assessor",
            "human_intervention": "human_intervention",
            "auto_approve": "auto_approve",
            "auto_decline": "auto_decline",
        },
    )

    # Worker nodes loop back to orchestrator for re-evaluation
    builder.add_edge("document_verifier", "orchestrator")
    builder.add_edge("credit_profiler", "orchestrator")
    builder.add_edge("risk_assessor", "orchestrator")

    # Terminal nodes end the workflow
    builder.add_edge("human_intervention", END)
    builder.add_edge("auto_approve", END)
    builder.add_edge("auto_decline", END)

    return builder.compile()


# Compiled graph — import this in the API layer
loan_origination_graph = build_workflow()
