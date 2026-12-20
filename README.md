# CashIQ – AI-Powered Personal Financial Copilot

CashIQ is a full-stack personal financial health and cash-flow copilot built for Indian personal finance (**INR ₹**, **DD MMM YYYY**). It unifies bank accounts via an Account Aggregator (Setu AA-compatible) flow **and** direct bank statement uploads (**PDF, CSV, XLSX**), automatically categorizes transactions, detects recurring payments/EMIs/subscriptions, forecasts 30/60/90-day cash flows, scores financial health (0–100), simulates what-if decisions, and provides a grounded **CashIQ Copilot** assistant.

---

## Demo Credentials (Quick Start)

| Method | Credentials / Details |
| :--- | :--- |
| **One-Click Demo Login** | Click **"One-Click Judge Demo Login (Aarav Sharma)"** on `/login` |
| **Email Login** | `demo@cashiq.in` / `Demo@1234` |
| **Mobile Number Login** | `9876543210` / `Demo@1234` |
| **Statement Upload** | Click **Add Bank / Statement** on Overview to upload any `.pdf`, `.csv`, or `.xlsx` bank statement |
| **Google Sign-In (OAuth 2.0)** | Works immediately in Demo OAuth mode; set `GOOGLE_CLIENT_ID` & `VITE_GOOGLE_CLIENT_ID` for live Google OAuth |
| **New Account + Email OTP** | Register at `/register`, click **Send OTP** (auto-displays demo OTP if SMTP is unconfigured) |
| **Demo PAN Verification** | `ABCDE1234F` (Success) · `FAILX0000Z` (Simulated Failure) |
| **Simulated AA OTP** | Any 6-digit number (e.g., `123456`) |

---

## Architecture & Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS (Light & Dark themes), Recharts, Lucide React, React Router, Axios, `@react-oauth/google`
- **Backend:** Python 3.11–3.14, FastAPI, Pydantic v2, SQLAlchemy 2.0, PostgreSQL (with SQLite local dev fallback), direct `bcrypt` password hashing, `python-jose` (JWT), `google-auth`, `pdfplumber` / `pypdf` / `openpyxl` (statement parsing)
- **Financial Intelligence:** Pandas, NumPy, Scikit-learn (`TfidfVectorizer` + `MultinomialNB` transaction categorizer, `Ridge` trend-adjusted cash-flow forecaster)
- **Integrations:** Clean adapter pattern for **Setu Account Aggregator**, **Setu PAN Verification**, **Google OAuth 2.0**, **SMTP Email OTP**, and **OpenAI / Gemini LLM** (with deterministic grounded fallback)

---

## Core Engineering & Financial Rules (For Developers & AI Agents)

1. **Python 3.14 Password Hashing:** `backend/app/core/security.py` uses `bcrypt` directly. Do **not** revert to `passlib`, which fails on Python 3.14.
2. **Idempotent Database Seeding:** `seed_demo_user` in `backend/app/database/seed.py` checks for existing `demo@cashiq.in` before inserting so uvicorn `--reload` workers never trigger `sqlite3.IntegrityError`.
3. **Statement-Anchored Analytics:** `backend/app/analytics/forecaster.py` and `backend/app/analytics/recurring.py` anchor predictions and next-due dates to the latest transaction date in the user's dataset (`max(txn_date)`), not `date.today()`.
4. **Deterministic Transaction Sorting:** `/api/transactions` (`backend/app/api/transactions.py`) uses secondary tie-breaking (`txn_date DESC, id DESC`) for chronological accuracy.
5. **Reconciled Outflows:** Investments/SIPs (`category == "Investments"`) are tracked explicitly alongside living expenses so bank inflows, outflows, and closing balances reconcile cleanly.

---

## Quick Start (One-Command Local Run)

Inside the root `cashiq` folder:

```bash
# 1. First-time setup (creates backend/.venv, installs backend & frontend packages)
npm run setup

# 2. Start BOTH FastAPI backend (port 8000) and React frontend (port 5173) together
npm start