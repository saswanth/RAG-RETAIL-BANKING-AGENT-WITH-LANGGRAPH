"""
RAG Retail Bank of India — Dummy Customer Database
───────────────────────────────────────────────────
8 pre-built customer profiles covering all three risk tiers.
OCR text is crafted to match form data so the document verifier can pass.
"""

CUSTOMER_DATABASE = {

    # ── LOW RISK ─────────────────────────────────────────────────────────────

    "CUST-001": {
        "id": "CUST-001",
        "display_name": "Arjun Sharma",
        "risk_label": "🟢 LOW RISK",
        "profile_description": "Senior Software Engineer · ₹1,10,000/mo · Minimal debts",
        "form_first_name": "Arjun",
        "form_last_name": "Sharma",
        "form_dob": "1988-03-15",
        "form_id_number": "MHLN19880315001",
        "raw_ocr_text": (
            "GOVERNMENT OF INDIA — DRIVING LICENCE\n"
            "Name: ARJUN SHARMA\n"
            "Date of Birth: 1988-03-15\n"
            "DL No: MHLN19880315001\n"
            "Valid Till: 2031-03-14\n"
            "Address: 42 Bandra West, Mumbai, MH 400050"
        ),
        "monthly_income": 110000.0,
        "monthly_debts": 22000.0,   # DTI ≈ 0.20 → LOW
    },

    "CUST-002": {
        "id": "CUST-002",
        "display_name": "Priya Patel",
        "risk_label": "🟢 LOW RISK",
        "profile_description": "Cardiologist · ₹2,50,000/mo · Excellent credit history",
        "form_first_name": "Priya",
        "form_last_name": "Patel",
        "form_dob": "1984-07-22",
        "form_id_number": "GJAD19840722002",
        "raw_ocr_text": (
            "AADHAAR CARD — UNIQUE IDENTIFICATION AUTHORITY OF INDIA\n"
            "Name: PRIYA PATEL\n"
            "Date of Birth: 1984-07-22\n"
            "Aadhaar / ID No: GJAD19840722002\n"
            "Valid: LIFETIME\n"
            "Expiry: 2099-12-31\n"
            "Ahmedabad, Gujarat 380001"
        ),
        "monthly_income": 250000.0,
        "monthly_debts": 45000.0,   # DTI ≈ 0.18 → LOW
    },

    "CUST-003": {
        "id": "CUST-003",
        "display_name": "Ananya Singh",
        "risk_label": "🟢 LOW RISK",
        "profile_description": "Marketing Director · ₹95,000/mo · Low outstanding debt",
        "form_first_name": "Ananya",
        "form_last_name": "Singh",
        "form_dob": "1991-11-08",
        "form_id_number": "DLSI19911108003",
        "raw_ocr_text": (
            "PASSPORT OF INDIA\n"
            "Surname: SINGH   Given Name: ANANYA\n"
            "Date of Birth: 1991-11-08\n"
            "Passport / ID No: DLSI19911108003\n"
            "Date of Expiry: 2033-11-07\n"
            "New Delhi, Delhi 110001"
        ),
        "monthly_income": 95000.0,
        "monthly_debts": 17000.0,   # DTI ≈ 0.18 → LOW
    },

    # ── MEDIUM RISK ───────────────────────────────────────────────────────────

    "CUST-004": {
        "id": "CUST-004",
        "display_name": "Rahul Gupta",
        "risk_label": "🟡 MEDIUM RISK",
        "profile_description": "Small Business Owner · ₹75,000/mo · Moderate DTI",
        "form_first_name": "Rahul",
        "form_last_name": "Gupta",
        "form_dob": "1979-05-30",
        "form_id_number": "UPGU19790530004",
        "raw_ocr_text": (
            "GOVERNMENT OF INDIA — VOTER ID CARD\n"
            "Name: RAHUL GUPTA\n"
            "Date of Birth: 1979-05-30\n"
            "Voter / ID No: UPGU19790530004\n"
            "Valid Till: 2030-05-29\n"
            "Lucknow, Uttar Pradesh 226001"
        ),
        "monthly_income": 75000.0,
        "monthly_debts": 28000.0,   # DTI ≈ 0.37 → MEDIUM
    },

    "CUST-005": {
        "id": "CUST-005",
        "display_name": "Sunita Reddy",
        "risk_label": "🟡 MEDIUM RISK",
        "profile_description": "Government Teacher · ₹55,000/mo · High existing loan burden",
        "form_first_name": "Sunita",
        "form_last_name": "Reddy",
        "form_dob": "1982-09-14",
        "form_id_number": "APRE19820914005",
        "raw_ocr_text": (
            "DRIVING LICENCE — ANDHRA PRADESH\n"
            "Name: SUNITA REDDY\n"
            "Date of Birth: 1982-09-14\n"
            "DL No: APRE19820914005\n"
            "Valid Till: 2029-09-13\n"
            "Hyderabad, Telangana 500001"
        ),
        "monthly_income": 55000.0,
        "monthly_debts": 22000.0,   # DTI ≈ 0.40 → MEDIUM
    },

    "CUST-006": {
        "id": "CUST-006",
        "display_name": "Deepak Kumar",
        "risk_label": "🟡 MEDIUM RISK",
        "profile_description": "Plant Supervisor · ₹48,000/mo · Borderline credit score",
        "form_first_name": "Deepak",
        "form_last_name": "Kumar",
        "form_dob": "1975-12-03",
        "form_id_number": "BRKU19751203006",
        "raw_ocr_text": (
            "AADHAAR CARD — UIDAI\n"
            "Name: DEEPAK KUMAR\n"
            "Date of Birth: 1975-12-03\n"
            "ID No: BRKU19751203006\n"
            "Valid: LIFETIME  Expiry: 2099-12-31\n"
            "Patna, Bihar 800001"
        ),
        "monthly_income": 48000.0,
        "monthly_debts": 19000.0,   # DTI ≈ 0.40 → MEDIUM
    },

    # ── HIGH RISK ─────────────────────────────────────────────────────────────

    "CUST-007": {
        "id": "CUST-007",
        "display_name": "Mohammed Irfan",
        "risk_label": "🔴 HIGH RISK",
        "profile_description": "Freelance Consultant · ₹40,000/mo · High DTI, irregular income",
        "form_first_name": "Mohammed",
        "form_last_name": "Irfan",
        "form_dob": "1990-02-18",
        "form_id_number": "KAIR19900218007",
        "raw_ocr_text": (
            "GOVERNMENT OF INDIA — PASSPORT\n"
            "Surname: IRFAN   Given Name: MOHAMMED\n"
            "Date of Birth: 1990-02-18\n"
            "Passport / ID No: KAIR19900218007\n"
            "Date of Expiry: 2030-02-17\n"
            "Bengaluru, Karnataka 560001"
        ),
        "monthly_income": 40000.0,
        "monthly_debts": 20000.0,   # DTI ≈ 0.50 → HIGH
    },

    "CUST-008": {
        "id": "CUST-008",
        "display_name": "Kavitha Nair",
        "risk_label": "🔴 HIGH RISK",
        "profile_description": "Junior Analyst · ₹30,000/mo · Multiple active EMIs, low score",
        "form_first_name": "Kavitha",
        "form_last_name": "Nair",
        "form_dob": "1998-06-25",
        "form_id_number": "KLNA19980625008",
        "raw_ocr_text": (
            "VOTER ID — KERALA\n"
            "Name: KAVITHA NAIR\n"
            "Date of Birth: 1998-06-25\n"
            "Voter / ID No: KLNA19980625008\n"
            "Valid Till: 2032-06-24\n"
            "Thiruvananthapuram, Kerala 695001"
        ),
        "monthly_income": 30000.0,
        "monthly_debts": 16000.0,   # DTI ≈ 0.53 → HIGH
    },
}
