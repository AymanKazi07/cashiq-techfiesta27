from datetime import date, timedelta
from typing import Any, Dict, List
import numpy as np
import pandas as pd


def _classify_kind(category: str, merchant: str) -> str:
    cat = (category or "").lower()
    m = (merchant or "").lower()
    if "emi" in cat or "loan" in m:
        return "EMI"
    if "rent" in cat or "landlord" in m:
        return "Rent"
    if "subscription" in cat or any(k in m for k in ["netflix", "spotify", "prime", "cult.fit", "hotstar"]):
        return "Subscription"
    if cat in ("electricity", "internet", "mobile recharge"):
        return "Utility"
    if cat == "investments" or "sip" in m:
        return "Investment SIP"
    return "Other"


def detect_recurring_payments(transactions: List[Dict[str, Any]], reference_date: date | None = None) -> Dict[str, Any]:
    debits = [t for t in transactions if t.get("txn_type") == "DEBIT" and not t.get("is_transfer", False)]
    if not debits:
        return {
            "items": [],
            "monthly_recurring_total": 0.0,
            "confirmed_obligations_total": 0.0,
            "subscription_total": 0.0,
            "emi_rent_total": 0.0,
            "upcoming_30_days": [],
        }

    df = pd.DataFrame(debits)
    df["txn_date"] = pd.to_datetime(df["txn_date"])
    anchor_date = reference_date or df["txn_date"].max().date()
    df["merchant_key"] = df["merchant"].str.strip().str.lower()

    detected: List[Dict[str, Any]] = []
    for _, grp in df.groupby("merchant_key"):
        grp = grp.sort_values("txn_date")
        if len(grp) < 2:
            continue
        dates = grp["txn_date"].dt.date.tolist()
        amounts = grp["amount"].astype(float).tolist()
        intervals = [(dates[i] - dates[i - 1]).days for i in range(1, len(dates))]
        if not intervals:
            continue
        median_gap = float(np.median(intervals))
        std_gap = float(np.std(intervals)) if len(intervals) > 1 else 0.0
        mean_amt = float(np.mean(amounts))
        cv_amt = float(np.std(amounts) / mean_amt) if mean_amt > 0 else 1.0

        frequency = None
        next_delta = 30
        if 24 <= median_gap <= 36 and std_gap <= 6:
            frequency = "Monthly"
            next_delta = int(round(median_gap))
        elif 6 <= median_gap <= 9 and std_gap <= 2:
            frequency = "Weekly"
            next_delta = 7

        if not frequency or cv_amt > 0.25:
            continue

        last_dt = dates[-1]
        next_dt = last_dt + timedelta(days=next_delta)
        while next_dt <= anchor_date:
            next_dt = next_dt + timedelta(days=next_delta)

        category = str(grp["category"].iloc[-1])
        merchant_name = str(grp["merchant"].iloc[-1])
        kind = _classify_kind(category, merchant_name)
        is_confirmed = kind in ("EMI", "Rent", "Subscription", "Investment SIP") or (str(grp["payment_method"].iloc[-1]) == "Auto-Debit")
        confidence = round(max(0.65, min(0.99, 0.95 - cv_amt * 0.6 - (std_gap / 30.0) * 0.2)), 2)

        detected.append({
            "merchant": merchant_name,
            "category": category,
            "payment_kind": kind,
            "average_amount": round(mean_amt, 2),
            "frequency": frequency,
            "last_payment_date": last_dt.isoformat(),
            "next_estimated_date": next_dt.isoformat(),
            "occurrences": int(len(grp)),
            "confidence": confidence,
            "is_confirmed_obligation": bool(is_confirmed),
            "status_label": "Confirmed Obligation" if is_confirmed else "Detected Recurring Pattern",
        })

    detected.sort(key=lambda x: x["next_estimated_date"])

    def monthly_equiv(item: Dict[str, Any]) -> float:
        return item["average_amount"] * (4.33 if item["frequency"] == "Weekly" else 1.0)

    horizon = anchor_date + timedelta(days=30)
    return {
        "items": detected,
        "monthly_recurring_total": round(sum(monthly_equiv(i) for i in detected), 2),
        "confirmed_obligations_total": round(sum(monthly_equiv(i) for i in detected if i["is_confirmed_obligation"]), 2),
        "subscription_total": round(sum(monthly_equiv(i) for i in detected if i["payment_kind"] == "Subscription"), 2),
        "emi_rent_total": round(sum(monthly_equiv(i) for i in detected if i["payment_kind"] in ("EMI", "Rent")), 2),
        "upcoming_30_days": [i for i in detected if date.fromisoformat(i["next_estimated_date"]) <= horizon],
    }
