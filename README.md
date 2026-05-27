# RAG Retail Bank of India — Loan Origination AI Agent

> **Trusted. Intelligent. Instant.**

An enterprise-grade, multi-agent AI system built with **LangGraph** that automates the end-to-end **Retail Loan Origination** lifecycle for **RAG Retail Bank of India** — from identity verification through credit profiling to final underwriting decision — with a live interactive UI powered by Chainlit.

---

## Architecture Overview

The system implements a **Supervisor / Worker** multi-agent pattern using LangGraph's stateful `StateGraph` engine. A central Orchestrator Agent routes the loan application through specialised worker agents based on real-time state evaluation.

```
                    ┌─────────────────────────────┐
                    │   Orchestrator / Supervisor  │
                    │        Agent (LLM + rules)   │
                    └────────────┬────────────────┘
                                 │  routes on application state
           ┌─────────────────────┼──────────────────────┐
           ▼                     ▼                       ▼
 ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────┐
 │  Document &      │  │  Credit Profiler  │  │  Risk, DTI &         │
 │  Identity        │  │  & Fallback       │  │  Compliance          │
 │  Verifier Agent  │  │  Agent            │  │  Assessment Agent    │
 └──────────────────┘  └──────────────────┘  └──────────────────────┘
           │                     │                       │
           └─────────────────────┼───────────────────────┘
                                 ▼
                    ┌──────────────────────────────┐
                    │  ✅  AUTO_APPROVE             │
                    │  ❌  AUTO_DECLINE             │
                    │  👤  HUMAN_INTERVENTION_PAUSE │
                    └──────────────────────────────┘
```

Loop-safety: each verification attempt is tracked via `doc_verify_attempts`. After 3 failed attempts the orchestrator escalates to `HUMAN_INTERVENTION_PAUSE` instead of looping. The graph is compiled with `recursion_limit: 20`.

---

## Agents

### 1. Orchestrator / Supervisor Agent
Routes the application to the correct next workflow node. Uses an LLM with a deterministic rule-based fallback to evaluate `identity_verified`, `credit_profile_fetched`, `dti_calculated`, `risk_tier`, and `doc_verify_attempts`.

| Condition | Next Node |
|---|---|
| `identity_verified` is false AND attempts < 3 | `DOCUMENT_VERIFIER` |
| Identity not verified AND attempts ≥ 3 | `HUMAN_INTERVENTION_PAUSE` |
| Identity verified, credit not fetched | `CREDIT_PROFILER` |
| Credit fetched, DTI not calculated | `RISK_ASSESSOR` |
| Complete, `risk_tier` = MEDIUM or human review flagged | `HUMAN_INTERVENTION_PAUSE` |
| Complete, `risk_tier` = LOW | `AUTO_APPROVE` |
| Complete, `risk_tier` = HIGH | `AUTO_DECLINE` |

---

### 2. Document & Identity Verification Agent
Automated **KYC and fraud compliance** — compares OCR-extracted text from uploaded ID documents against submitted form data.

- Fuzzy string matching (RapidFuzz) on name fields
- Exact ID number verification within OCR payload
- Expiry-date detection and validation
- Returns `confidence_score`, `discrepancies_found`, audit trail commentary
- Increments `doc_verify_attempts` on every call

---

### 3. Credit Profiler & Fallback Agent
Aggregates financial data from external credit bureau APIs with **automatic failover**.

- Calls primary bureau endpoint; switches to secondary if primary returns non-2xx
- When bureau URLs are not configured, returns realistic mock data for development
- Extracts: credit score, monthly debt obligations, delinquency / bankruptcy flags

---

### 4. Risk, DTI & Compliance Assessment Agent
Full underwriting evaluation under retail banking regulatory frameworks. LLM is primary; deterministic rule-based logic is the fallback.

| Condition | Risk Tier | Decision |
|---|---|---|
| DTI > 0.45 **or** credit score < 600 | HIGH | Auto-Decline |
| DTI 0.36–0.45 **or** credit score 600–699 | MEDIUM | Human Review |
| DTI < 0.36 **and** credit score ≥ 700 | LOW | Auto-Approve |

---

## Project Structure

```
retail banking with lang graph/
├── agents/
│   ├── orchestrator.py          # Supervisor / routing agent (LLM + rule fallback)
│   ├── document_verifier.py     # KYC & fraud verification agent
│   ├── credit_profiler.py       # Credit bureau aggregation agent
│   └── risk_assessor.py         # DTI & underwriting agent
├── core/
│   ├── llm.py                   # Sarvam AI LLM client factory (cached)
│   └── utils.py                 # JSON extraction helpers
├── graph/
│   ├── state.py                 # LangGraph shared state schema (TypedDict)
│   └── workflow.py              # StateGraph definition, compilation & export
├── tools/
│   ├── ocr_parser.py            # OCR text extraction utilities
│   └── bureau_client.py         # Credit bureau HTTP client with fallback logic
├── data/
│   └── customers.py             # 8-customer dummy database (3 risk tiers)
├── api/
│   └── main.py                  # FastAPI REST server — POST /loan/apply
├── ui/
│   └── chainlit_app.py          # Chainlit 2.x interactive UI (RAG branding)
├── tests/
│   ├── test_orchestrator.py
│   ├── test_document_verifier.py
│   ├── test_credit_profiler.py
│   └── test_risk_assessor.py
├── chainlit.md                  # Chainlit sidebar welcome content
├── .env                         # Environment variables (never commit)
├── .env.example                 # Template for required environment variables
├── requirements.txt
└── README.md
```

---

## Dummy Customer Database

Eight pre-built applicants cover all three risk tiers. One click in the UI auto-populates the entire form — no manual data entry needed during demos.

| ID | Name | Risk | DTI | Credit Score |
|---|---|---|---|---|
| CUST-001 | Arjun Sharma | 🟢 LOW | ~0.20 | 750 |
| CUST-002 | Priya Patel | 🟢 LOW | ~0.18 | 780 |
| CUST-003 | Ananya Singh | 🟢 LOW | ~0.18 | 760 |
| CUST-004 | Rahul Gupta | 🟡 MEDIUM | ~0.37 | 650 |
| CUST-005 | Sunita Reddy | 🟡 MEDIUM | ~0.40 | 630 |
| CUST-006 | Deepak Kumar | 🟡 MEDIUM | ~0.40 | 640 |
| CUST-007 | Mohammed Irfan | 🔴 HIGH | ~0.50 | 580 |
| CUST-008 | Kavitha Nair | 🔴 HIGH | ~0.53 | 560 |

---

## Setup & Installation

### Prerequisites
- Python **3.11+**
- Conda environment recommended (base env may be Python 3.6 — use a named env)
- Sarvam AI API key
- LangSmith account (optional — for tracing)

### 1. Create and activate the conda environment
```bash
conda create -n agents python=3.11 -y
conda activate agents
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env` and fill in your values:

```env
# Sarvam AI (OpenAI-compatible endpoint)
SARVAM_API_KEY=your_sarvam_api_key_here
SARVAM_BASE_URL=https://api.sarvam.ai/v1
SARVAM_MODEL=sarvam-m

# LangSmith — tracing & observability (optional)
LANGSMITH_API_KEY=your_langsmith_api_key_here
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=retail-banking-loan-origination

# Credit Bureau Endpoints — leave blank to use built-in mock data
PRIMARY_BUREAU_URL=
FALLBACK_BUREAU_URL=
```

> **Security:** `.env` is listed in `.gitignore`. Never commit it.

### 4. Run the Chainlit UI (recommended)
```bash
# Windows (conda env)
C:\Users\<you>\Anaconda3\envs\agents\Scripts\chainlit.exe run ui/chainlit_app.py --port 8001

# macOS / Linux
chainlit run ui/chainlit_app.py --port 8001
```

Open **http://localhost:8001**

### 5. Run the FastAPI REST server (optional)
```bash
uvicorn api.main:app --reload --port 8000
```

---

## Using the Chainlit UI

| Action | How |
|---|---|
| Process an applicant | Click any customer card — form auto-populates and pipeline runs immediately |
| View session analytics | Type `analytics` in the chat |
| Return to customer list | Type `customers`, `menu`, or `home` |

During processing, each agent step is displayed as a collapsible **Step card** in real time. The final decision is rendered as a colour-coded banner:

- ✅ **AUTO_APPROVE** — risk tier LOW
- ❌ **AUTO_DECLINE** — risk tier HIGH
- 👤 **HUMAN_INTERVENTION** — risk tier MEDIUM or repeated verification failures

The analytics dashboard (type `analytics`) shows session totals, approval rate, and an ASCII bar chart of decision distribution.

---

## REST API Usage

```bash
curl -X POST http://localhost:8000/loan/apply \
  -H "Content-Type: application/json" \
  -d '{
    "application_id": "APP-20260527-001",
    "form_first_name": "Arjun",
    "form_last_name": "Sharma",
    "form_dob": "1988-03-15",
    "form_id_number": "DL-MH-1988-0042371",
    "raw_ocr_text": "GOVT OF INDIA DL-MH-1988-0042371 ARJUN SHARMA DOB 15/03/1988 VALID TILL 2030",
    "monthly_income": 95000,
    "monthly_debts": 20000
  }'
```

**Sample response:**
```json
{
  "application_id": "APP-20260527-001",
  "final_decision": "AUTO_APPROVE",
  "risk_tier": "LOW",
  "calculated_dti_ratio": 0.2105,
  "credit_score": 750,
  "identity_verified": true,
  "confidence_score": 0.95,
  "human_review_required": false
}
```

**Health check:**
```bash
curl http://localhost:8000/health
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Key Technologies

| Technology | Version | Purpose |
|---|---|---|
| [LangGraph](https://langchain-ai.github.io/langgraph/) | ≥ 0.2.0 | Stateful multi-agent workflow orchestration |
| [LangChain + langchain-openai](https://python.langchain.com/) | latest | LLM abstraction layer |
| [Sarvam AI](https://www.sarvam.ai/) | `sarvam-m` | LLM inference (OpenAI-compatible endpoint) |
| [LangSmith](https://smith.langchain.com/) | — | Tracing, observability, and evaluation |
| [Chainlit](https://chainlit.io/) | 2.11.1 | Interactive agent UI (not Gradio / Streamlit) |
| [FastAPI](https://fastapi.tiangolo.com/) | latest | REST API server |
| [RapidFuzz](https://github.com/maxbachmann/RapidFuzz) | latest | Fuzzy string matching for KYC verification |
| [python-dotenv](https://github.com/theskumar/python-dotenv) | latest | `.env` loading |

---

## Environment Notes

- **Python 3.11** is required. If your system Python is older, always invoke via full path to the conda env:
  ```
  C:\Users\<you>\Anaconda3\envs\agents\python.exe
  C:\Users\<you>\Anaconda3\envs\agents\Scripts\chainlit.exe
  ```
- Credit bureau URLs default to mock data when left blank — the pipeline is fully functional without external bureau access.
- LangSmith tracing is optional; set `LANGCHAIN_TRACING_V2=false` to disable.

---

## License

Internal enterprise use only — RAG Retail Bank of India. Not for public distribution.
