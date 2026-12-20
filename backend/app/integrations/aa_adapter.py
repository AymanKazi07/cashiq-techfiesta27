import uuid
from datetime import date
from typing import Dict, Any, List, Tuple

from app.core.config import get_settings

settings = get_settings()

DEMO_INSTITUTIONS = [
    {
        "fip_id": "HDFC-FIP",
        "name": "HDFC Bank",
        "short_code": "HDFC",
        "logo_color": "#004C8F",
        "aa_supported": True,
        "is_simulated": True,
        "supported_fi_types": ["DEPOSIT"],
        "sample_accounts": [
            {
                "external_account_ref": "HDFC-SAL-8841",
                "nickname": "HDFC Salary Account",
                "masked_account_number": "XXXX XXXX 8841",
                "account_type": "Salary",
                "ifsc_code": "HDFC0000240",
                "opening_balance": 148500.0,
            }
        ],
    },
    {
        "fip_id": "SBI-FIP",
        "name": "State Bank of India",
        "short_code": "SBI",
        "logo_color": "#1E40AF",
        "aa_supported": True,
        "is_simulated": True,
        "supported_fi_types": ["DEPOSIT"],
        "sample_accounts": [
            {
                "external_account_ref": "SBI-SAV-4419",
                "nickname": "SBI Savings Reserve",
                "masked_account_number": "XXXX XXXX 4419",
                "account_type": "Savings",
                "ifsc_code": "SBIN0004321",
                "opening_balance": 92000.0,
            }
        ],
    },
    {
        "fip_id": "ICICI-FIP",
        "name": "ICICI Bank",
        "short_code": "ICICI",
        "logo_color": "#B45309",
        "aa_supported": True,
        "is_simulated": True,
        "supported_fi_types": ["DEPOSIT"],
        "sample_accounts": [
            {
                "external_account_ref": "ICICI-EXP-6720",
                "nickname": "ICICI Everyday Spending",
                "masked_account_number": "XXXX XXXX 6720",
                "account_type": "Savings",
                "ifsc_code": "ICIC0000005",
                "opening_balance": 41500.0,
            }
        ],
    },
    {
        "fip_id": "AXIS-FIP",
        "name": "Axis Bank",
        "short_code": "AXIS",
        "logo_color": "#97144D",
        "aa_supported": True,
        "is_simulated": True,
        "supported_fi_types": ["DEPOSIT"],
        "sample_accounts": [
            {
                "external_account_ref": "AXIS-SAV-3105",
                "nickname": "Axis Priority Savings",
                "masked_account_number": "XXXX XXXX 3105",
                "account_type": "Savings",
                "ifsc_code": "UTIB0000103",
                "opening_balance": 64000.0,
            }
        ],
    },
    {
        "fip_id": "BOB-FIP",
        "name": "Bank of Baroda",
        "short_code": "BOB",
        "logo_color": "#EA580C",
        "aa_supported": True,
        "is_simulated": True,
        "supported_fi_types": ["DEPOSIT"],
        "sample_accounts": [
            {
                "external_account_ref": "BOB-SAV-9052",
                "nickname": "BoB Advantage Savings",
                "masked_account_number": "XXXX XXXX 9052",
                "account_type": "Savings",
                "ifsc_code": "BARB0PUNE01",
                "opening_balance": 35000.0,
            }
        ],
    },
]


class AccountAggregatorAdapter:
    @staticmethod
    def get_provider_name() -> str:
        if (
            settings.AA_PROVIDER.lower() == "setu"
            and settings.SETU_AA_CLIENT_ID
            and settings.SETU_AA_CLIENT_SECRET
        ):
            return "setu_aa_sandbox"
        return "demo_aa"

    @staticmethod
    def is_simulated() -> bool:
        return AccountAggregatorAdapter.get_provider_name() == "demo_aa"

    @staticmethod
    def create_consent_handle(fip_id: str) -> str:
        prefix = "DEMO-AA" if AccountAggregatorAdapter.is_simulated() else "SETU-AA"
        return f"{prefix}-{fip_id}-{uuid.uuid4().hex[:10].upper()}"

    @staticmethod
    def verify_simulated_otp(otp_code: str) -> bool:
        cleaned = (otp_code or "").strip()
        return cleaned.isdigit() and 4 <= len(cleaned) <= 6

    @staticmethod
    def generate_synthetic_transactions_for_account(
        fip_id: str,
        opening_balance: float,
        months: int = 6,
        reference_date: date | None = None,
    ) -> Tuple[List[Dict[str, Any]], float]:
        today = reference_date or date.today()
        month_starts: List[date] = []
        y, m = today.year, today.month
        for _ in range(months):
            month_starts.append(date(y, m, 1))
            m -= 1
            if m == 0:
                m = 12
                y -= 1
        month_starts.reverse()

        raw_events: List[Dict[str, Any]] = []

        def add_evt(dt: date, desc: str, merchant: str, amount: float, txn_type: str, category: str, method: str, is_transfer: bool = False):
            if dt <= today:
                raw_events.append({
                    "txn_date": dt,
                    "description": desc,
                    "merchant": merchant,
                    "amount": round(float(amount), 2),
                    "txn_type": txn_type,
                    "category": category,
                    "payment_method": method,
                    "is_transfer": is_transfer,
                })

        for idx, ms in enumerate(month_starts):
            y_m, mo = ms.year, ms.month

            def safe_day(d: int) -> date:
                return date(y_m, mo, min(d, 28))

            if fip_id == "HDFC-FIP":
                salary = 98000.0 if idx < 3 else 104000.0
                add_evt(safe_day(1), f"NEFT CR - TECHCORP INDIA PVT LTD SALARY {ms.strftime('%b %Y').upper()}", "TechCorp India Pvt Ltd", salary, "CREDIT", "Salary", "NEFT")
                if idx in (1, 3, 5):
                    add_evt(safe_day(14), "IMPS CR - FREELANCE UI CONSULTING", "Upwork / Client Consulting", 14500.0 + idx * 1200, "CREDIT", "Freelancing", "IMPS")
                add_evt(safe_day(3), "NEFT DR - HOUSE RENT BANER PUNE", "Apex Residency Landlord", 22000.0, "DEBIT", "Rent", "NEFT")
                add_evt(safe_day(5), "ACH DEBIT - HDFC HOME/CAR LOAN EMI", "HDFC Bank Loan EMI", 14500.0, "DEBIT", "EMI", "Auto-Debit")
                add_evt(safe_day(7), "UPI - MAHAVITARAN ELECTRICITY BILL", "MSEDCL Electricity", 2350.0 + (idx % 3) * 280, "DEBIT", "Electricity", "UPI")
                add_evt(safe_day(8), "AUTO DEBIT - AIRTEL XSTREAM FIBER", "Airtel Broadband", 1179.0, "DEBIT", "Internet", "Auto-Debit")
                add_evt(safe_day(10), "SIP DEBIT - NIFTY 50 INDEX MUTUAL FUND", "Zerodha Coin SIP", 12000.0, "DEBIT", "Investments", "Auto-Debit")
                add_evt(safe_day(12), "IMPS SELF TRANSFER TO SBI SAVINGS", "Self Transfer - SBI", 10000.0, "DEBIT", "Transfers", "IMPS", is_transfer=True)
                add_evt(safe_day(15), "UPI - NETFLIX INDIA SUBSCRIPTION", "Netflix India", 649.0, "DEBIT", "Subscriptions", "Auto-Debit")
                add_evt(safe_day(16), "UPI - SPOTIFY PREMIUM INDIA", "Spotify India", 119.0, "DEBIT", "Subscriptions", "Auto-Debit")
                add_evt(safe_day(18), "UPI - AMAZON PRIME MEMBERSHIP", "Amazon Prime", 299.0, "DEBIT", "Subscriptions", "Auto-Debit")
                add_evt(safe_day(21), "UPI - JIO POSTPAID MOBILE RECHARGE", "Jio Telecom", 599.0, "DEBIT", "Mobile Recharge", "UPI")
                if idx == months - 1:
                    add_evt(safe_day(11), "CARD - CROMA ELECTRONICS PURCHASE", "Croma Retail", 11490.0, "DEBIT", "Shopping", "Debit Card")

            elif fip_id == "SBI-FIP":
                add_evt(safe_day(12), "IMPS CR - SELF TRANSFER FROM HDFC SALARY", "Self Transfer - HDFC", 10000.0, "CREDIT", "Transfers", "IMPS", is_transfer=True)
                add_evt(safe_day(6), "UPI - DMART SUPERMARKET GROCERIES", "DMart", 4200.0 + (idx % 3) * 450, "DEBIT", "Groceries", "UPI")
                add_evt(safe_day(14), "UPI - BIGBASKET DAILY ESSENTIALS", "BigBasket", 2150.0 + (idx % 2) * 320, "DEBIT", "Groceries", "UPI")
                add_evt(safe_day(19), "UPI - APOLLO PHARMACY HEALTHCARE", "Apollo Pharmacy", 1250.0 + (idx % 3) * 400, "DEBIT", "Healthcare", "UPI")
                if idx in (0, 2, 4):
                    add_evt(safe_day(22), "CARD - COURSERA TECH SPECIALIZATION", "Coursera India", 3299.0, "DEBIT", "Education", "Debit Card")
                add_evt(safe_day(25), "SBI SAVINGS QUARTERLY INTEREST", "State Bank of India", 420.0, "CREDIT", "Interest & Dividends", "NEFT")

            elif fip_id == "ICICI-FIP":
                add_evt(safe_day(2), "UPI - CULT.FIT FITNESS MEMBERSHIP", "Cult.fit", 1499.0, "DEBIT", "Subscriptions", "Auto-Debit")
                add_evt(safe_day(4), "UPI - SWIGGY FOOD DELIVERY", "Swiggy", 680.0 + idx * 45, "DEBIT", "Food & Dining", "UPI")
                add_evt(safe_day(9), "UPI - ZOMATO RESTAURANT ORDER", "Zomato", 920.0 + (idx % 3) * 180, "DEBIT", "Food & Dining", "UPI")
                add_evt(safe_day(11), "UPI - UBER INDIA COMMUTE", "Uber India", 1180.0 + (idx % 4) * 160, "DEBIT", "Transportation", "UPI")
                add_evt(safe_day(13), "UPI - BLINKIT INSTANT GROCERIES", "Blinkit", 1490.0 + (idx % 2) * 260, "DEBIT", "Groceries", "UPI")
                add_evt(safe_day(15), "CARD - MYNTRA FASHION APPAREL", "Myntra", 3450.0 + (idx % 3) * 850, "DEBIT", "Shopping", "Debit Card")
                add_evt(safe_day(17), "UPI - THIRD WAVE COFFEE", "Third Wave Coffee", 740.0 + idx * 60, "DEBIT", "Food & Dining", "UPI")
                add_evt(safe_day(20), "UPI - PVR INOX MOVIE TICKETS", "PVR INOX", 1150.0 + (idx % 2) * 350, "DEBIT", "Entertainment", "UPI")
                add_evt(safe_day(23), "UPI - HPCL PETROL PUMP FUEL", "HPCL Fuel", 2600.0 + (idx % 3) * 220, "DEBIT", "Transportation", "UPI")
                add_evt(safe_day(26), "UPI - AMAZON INDIA MARKETPLACE", "Amazon India", 2890.0 + (idx % 3) * 900, "DEBIT", "Shopping", "UPI")
                if idx == months - 1:
                    add_evt(safe_day(16), "UPI - ZOMATO WEEKEND DINING OUT", "Zomato", 2850.0, "DEBIT", "Food & Dining", "UPI")
                add_evt(safe_day(3), "IMPS CR - WORK EXPENSE REIMBURSEMENT", "TechCorp Reimbursements", 18500.0, "CREDIT", "Freelancing", "IMPS")

            else:
                add_evt(safe_day(5), "NEFT CR - DIVIDEND & CONSULTING PAYOUT", "Dividend Payout", 12500.0, "CREDIT", "Interest & Dividends", "NEFT")
                add_evt(safe_day(10), "UPI - ZEPTO FRESH GROCERIES", "Zepto", 1850.0, "DEBIT", "Groceries", "UPI")
                add_evt(safe_day(16), "UPI - BOOKMYSHOW EVENTS", "BookMyShow", 1400.0, "DEBIT", "Entertainment", "UPI")
                add_evt(safe_day(22), "UPI - OLA CABS TRAVEL", "Ola Cabs", 980.0, "DEBIT", "Transportation", "UPI")

        raw_events.sort(key=lambda x: (x["txn_date"], 0 if x["txn_type"] == "CREDIT" else 1))
        running = round(float(opening_balance), 2)
        enriched: List[Dict[str, Any]] = []
        for idx, ev in enumerate(raw_events):
            running = round(running + ev["amount"], 2) if ev["txn_type"] == "CREDIT" else round(running - ev["amount"], 2)
            ev["balance_after"] = running
            ev["external_txn_id"] = f"TXN-{fip_id[:4]}-{ev['txn_date'].strftime('%Y%m%d')}-{idx:04d}-{uuid.uuid4().hex[:5].upper()}"
            enriched.append(ev)

        return enriched, running
