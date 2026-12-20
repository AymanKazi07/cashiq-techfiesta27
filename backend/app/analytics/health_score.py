from typing import Any, Dict, List
import numpy as np
import pandas as pd


def calculate_financial_health_score(transactions: List[Dict[str, Any]], total_balance: float, recurring_summary: Dict[str, Any]) -> Dict[str, Any]:
    non_transfer = [t for t in transactions if not t.get("is_transfer", False)]
    if len(non_transfer) < 5:
        return {
            "overall_score": 0,
            "score_category": "Insufficient Data",
            "data_sufficiency": "insufficient",
            "missing_data": ["At least 1 month of linked bank transactions (income and expenses) is required to compute a reliable financial health score."],
            "factors": [],
            "strengths": [],
            "improvements": ["Link at least one bank account and sync recent transactions."],
            "recommendations": ["Complete Account Aggregator bank linking to unlock your Financial Health Score."],
            "disclaimer": "CashIQ Financial Health Score is a transparent prototype heuristic based on your linked transaction data, not an official credit bureau or regulatory rating.",
        }

    df = pd.DataFrame(non_transfer)
    df["txn_date"] = pd.to_datetime(df["txn_date"])
    df["ym"] = df["txn_date"].dt.to_period("M").astype(str)

    monthly_income = df[df["txn_type"] == "CREDIT"].groupby("ym")["amount"].sum()
    expense_df = df[(df["txn_type"] == "DEBIT") & (df["category"] != "Investments")]
    monthly_expense = expense_df.groupby("ym")["amount"].sum()
    months = sorted(set(monthly_income.index).union(set(monthly_expense.index)))

    inc_series = np.array([float(monthly_income.get(m, 0.0)) for m in months])
    exp_series = np.array([float(monthly_expense.get(m, 0.0)) for m in months])

    avg_income = float(np.mean(inc_series)) if len(inc_series) else 0.0
    avg_expense = float(np.mean(exp_series)) if len(exp_series) else 0.0
    avg_savings = avg_income - avg_expense

    savings_rate = (avg_savings / avg_income * 100.0) if avg_income > 0 else 0.0
    expense_ratio = (avg_expense / avg_income * 100.0) if avg_income > 0 else 100.0

    emi_df = df[(df["txn_type"] == "DEBIT") & (df["category"] == "EMI")]
    avg_emi = float(emi_df.groupby("ym")["amount"].sum().mean()) if not emi_df.empty else 0.0
    emi_ratio = (avg_emi / avg_income * 100.0) if avg_income > 0 else 0.0

    recurring_monthly = float(recurring_summary.get("monthly_recurring_total", 0.0))
    recurring_ratio = (recurring_monthly / avg_income * 100.0) if avg_income > 0 else 0.0

    income_cv = float(np.std(inc_series) / avg_income) if (len(inc_series) >= 2 and avg_income > 0) else 0.15
    emergency_months = (total_balance / avg_expense) if avg_expense > 0 else 0.0

    f1 = min(25.0, max(0.0, (savings_rate / 30.0) * 25.0))
    f2 = 20.0 if expense_ratio <= 55 else max(0.0, 20.0 * (1.0 - (expense_ratio - 55.0) / 45.0))
    f3 = 15.0 if emi_ratio <= 15 else max(0.0, 15.0 * (1.0 - (emi_ratio - 15.0) / 35.0))
    f4 = 15.0 if recurring_ratio <= 40 else max(0.0, 15.0 * (1.0 - (recurring_ratio - 40.0) / 45.0))
    f5 = 10.0 if income_cv <= 0.10 else max(2.0, 10.0 - (income_cv - 0.10) * 20.0)
    f6 = min(15.0, max(0.0, (emergency_months / 6.0) * 15.0))

    overall = max(0, min(100, int(round(f1 + f2 + f3 + f4 + f5 + f6))))
    category = "Excellent" if overall >= 80 else ("Good" if overall >= 65 else ("Fair" if overall >= 50 else "Needs Attention"))

    factors = [
        {"name": "Savings Rate", "score": round(f1, 1), "max_score": 25, "metric_value": f"{savings_rate:.1f}%", "benchmark": "Target: 25%–30%+", "status": "strong" if savings_rate >= 25 else ("moderate" if savings_rate >= 15 else "weak")},
        {"name": "Expense-to-Income Ratio", "score": round(f2, 1), "max_score": 20, "metric_value": f"{expense_ratio:.1f}%", "benchmark": "Target: ≤ 60%", "status": "strong" if expense_ratio <= 60 else ("moderate" if expense_ratio <= 75 else "weak")},
        {"name": "Debt & EMI Burden", "score": round(f3, 1), "max_score": 15, "metric_value": f"{emi_ratio:.1f}%", "benchmark": "Target: ≤ 20% of income", "status": "strong" if emi_ratio <= 20 else ("moderate" if emi_ratio <= 35 else "weak")},
        {"name": "Recurring Commitments", "score": round(f4, 1), "max_score": 15, "metric_value": f"{recurring_ratio:.1f}%", "benchmark": "Target: ≤ 45% of income", "status": "strong" if recurring_ratio <= 45 else ("moderate" if recurring_ratio <= 60 else "weak")},
        {"name": "Income Consistency", "score": round(f5, 1), "max_score": 10, "metric_value": f"{max(0.0, (1 - income_cv) * 100):.0f}% stable", "benchmark": "Low month-to-month variance", "status": "strong" if income_cv <= 0.15 else "moderate"},
        {"name": "Emergency Fund Coverage", "score": round(f6, 1), "max_score": 15, "metric_value": f"{emergency_months:.1f} months", "benchmark": "Target: 6 months of expenses", "status": "strong" if emergency_months >= 6 else ("moderate" if emergency_months >= 3 else "weak")},
    ]

    strengths = [f"{f['name']} is healthy at {f['metric_value']} ({f['score']}/{f['max_score']} pts)." for f in factors if f["status"] == "strong"]
    improvements = [f"Improve {f['name']} (currently {f['metric_value']}; {f['benchmark']})." for f in factors if f["status"] != "strong"]
    recs = []
    if emergency_months < 6:
        recs.append(f"Build ₹{max(0.0, 6.0 * avg_expense - total_balance):,.0f} more in liquid savings to reach a full 6-month emergency reserve.")
    if savings_rate < 25:
        recs.append(f"Increase your monthly savings rate from {savings_rate:.1f}% toward 25% by trimming discretionary dining and shopping.")
    if recurring_ratio > 45:
        recs.append(f"Recurring commitments consume {recurring_ratio:.1f}% of monthly income; audit active subscriptions.")
    if not recs:
        recs.append("Your core financial ratios are well-balanced. Consider channeling surplus cash into systematic long-term investments.")

    return {
        "overall_score": overall,
        "score_category": category,
        "data_sufficiency": "sufficient",
        "months_analyzed": len(months),
        "metrics_snapshot": {
            "avg_monthly_income": round(avg_income, 2),
            "avg_monthly_expense": round(avg_expense, 2),
            "avg_monthly_savings": round(avg_savings, 2),
            "savings_rate_pct": round(savings_rate, 1),
            "emi_burden_pct": round(emi_ratio, 1),
            "emergency_months": round(emergency_months, 1),
        },
        "factors": factors,
        "strengths": strengths,
        "improvements": improvements,
        "recommendations": recs,
        "disclaimer": "CashIQ Financial Health Score is a transparent heuristic computed strictly from your linked account history. It is not an officially validated credit or regulatory rating.",
    }
