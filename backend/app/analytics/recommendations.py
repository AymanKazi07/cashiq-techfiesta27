from typing import Any, Dict, List
import pandas as pd


def generate_personalized_recommendations(
    transactions: List[Dict[str, Any]],
    total_balance: float,
    recurring_summary: Dict[str, Any],
    health_score: Dict[str, Any],
    monthly_budget_limit: float = 65000.0,
) -> Dict[str, Any]:
    non_transfer = [t for t in transactions if not t.get("is_transfer", False)]
    if not non_transfer:
        return {"recommendations": [], "alerts": []}

    df = pd.DataFrame(non_transfer)
    df["txn_date"] = pd.to_datetime(df["txn_date"])
    df["ym"] = df["txn_date"].dt.to_period("M").astype(str)
    months = sorted(df["ym"].unique())
    latest_m = months[-1]
    prev_m = months[-2] if len(months) >= 2 else None

    exp_df = df[(df["txn_type"] == "DEBIT") & (df["category"] != "Investments")]
    latest_exp = exp_df[exp_df["ym"] == latest_m]
    prev_exp = exp_df[exp_df["ym"] == prev_m] if prev_m else pd.DataFrame(columns=df.columns)
    latest_total_exp = float(latest_exp["amount"].sum())

    recommendations: List[Dict[str, Any]] = []
    alerts: List[Dict[str, Any]] = []

    discretionary_cats = {"Food & Dining", "Shopping", "Entertainment", "Subscriptions"}
    disc_latest = latest_exp[latest_exp["category"].isin(discretionary_cats)]
    if not disc_latest.empty:
        by_cat = disc_latest.groupby("category")["amount"].sum().sort_values(ascending=False)
        top_cat, top_amt = str(by_cat.index[0]), float(by_cat.iloc[0])
        potential_save = round(top_amt * 0.20, 0)
        recommendations.append({
            "title": f"Trim {top_cat} spending by 20%",
            "category": "Discretionary Spending",
            "priority": "high" if top_amt > 8000 else "medium",
            "reason": f"{top_cat} was your highest discretionary category in {latest_m} at ₹{top_amt:,.0f}.",
            "supporting_data": {"month": latest_m, "category": top_cat, "current_spend": round(top_amt, 2)},
            "potential_impact": f"Save ~₹{potential_save:,.0f}/month (₹{potential_save * 12:,.0f}/year)",
            "suggested_action": f"Set a soft monthly cap of ₹{top_amt - potential_save:,.0f} on {top_cat} and review mid-month alerts.",
        })

    sub_total = float(recurring_summary.get("subscription_total", 0.0))
    sub_items = [i for i in recurring_summary.get("items", []) if i.get("payment_kind") == "Subscription"]
    if sub_total > 0:
        recommendations.append({
            "title": f"Audit {len(sub_items)} active recurring subscriptions",
            "category": "Subscriptions",
            "priority": "medium",
            "reason": f"Detected {len(sub_items)} recurring subscriptions totaling ₹{sub_total:,.0f}/month (₹{sub_total * 12:,.0f}/year).",
            "supporting_data": {"subscription_count": len(sub_items), "monthly_total": round(sub_total, 2), "merchants": [s["merchant"] for s in sub_items]},
            "potential_impact": f"Cancel 1–2 underused plans to save ~₹{round(sub_total * 0.35, 0):,.0f}/month",
            "suggested_action": "Review your Recurring Payments page and cancel services not used in the past 30 days.",
        })
        alerts.append({
            "severity": "info",
            "type": "recurring_detected",
            "title": f"{len(sub_items)} recurring subscriptions active",
            "message": f"Monthly subscription outflow is ₹{sub_total:,.0f} across {', '.join(s['merchant'] for s in sub_items[:3])}.",
        })

    metrics = health_score.get("metrics_snapshot", {})
    emerg_months = float(metrics.get("emergency_months", 0.0))
    avg_exp = float(metrics.get("avg_monthly_expense", 0.0))
    if avg_exp > 0 and emerg_months < 6.0:
        target = round(avg_exp * 6.0, 0)
        gap = max(0.0, target - total_balance)
        recommendations.append({
            "title": "Strengthen your 6-month emergency reserve",
            "category": "Emergency Savings",
            "priority": "high" if emerg_months < 3.0 else "medium",
            "reason": f"Your current liquid balance (₹{total_balance:,.0f}) covers {emerg_months:.1f} months of average expenses (₹{avg_exp:,.0f}/mo).",
            "supporting_data": {"current_balance": round(total_balance, 2), "avg_monthly_expense": round(avg_exp, 2), "coverage_months": emerg_months},
            "potential_impact": f"Adding ₹{gap:,.0f} brings you to a full 6-month safety net (₹{target:,.0f})",
            "suggested_action": "Automate a monthly transfer to a dedicated high-liquidity savings reserve right after salary credit.",
        })

    if not prev_exp.empty:
        cur_by_cat = latest_exp.groupby("category")["amount"].sum()
        prev_by_cat = prev_exp.groupby("category")["amount"].sum()
        for cat, cur_val in cur_by_cat.items():
            prev_val = float(prev_by_cat.get(cat, 0.0))
            if prev_val >= 1500 and cur_val > prev_val * 1.25:
                pct_jump = ((cur_val - prev_val) / prev_val) * 100.0
                alerts.append({
                    "severity": "warning",
                    "type": "unusual_spending",
                    "title": f"{cat} spending up {pct_jump:.0f}% vs last month",
                    "message": f"Spent ₹{cur_val:,.0f} in {latest_m} compared to ₹{prev_val:,.0f} in {prev_m}.",
                })
                recommendations.append({
                    "title": f"Monitor unusual increase in {cat}",
                    "category": "Spending Anomaly",
                    "priority": "high",
                    "reason": f"{cat} jumped by {pct_jump:.0f}% from ₹{prev_val:,.0f} ({prev_m}) to ₹{cur_val:,.0f} ({latest_m}).",
                    "supporting_data": {"category": cat, "previous_month": round(prev_val, 2), "current_month": round(float(cur_val), 2)},
                    "potential_impact": f"Returning to baseline saves ₹{cur_val - prev_val:,.0f}/month",
                    "suggested_action": f"Inspect your {cat} transactions for one-off spikes versus recurring habit creep.",
                })
                break

    if monthly_budget_limit > 0 and latest_total_exp >= monthly_budget_limit * 0.85:
        pct = (latest_total_exp / monthly_budget_limit) * 100.0
        alerts.append({
            "severity": "critical" if pct >= 100 else "warning",
            "type": "budget_limit",
            "title": "Monthly budget threshold reached" if pct >= 100 else "Approaching monthly budget limit",
            "message": f"Current month expenses (₹{latest_total_exp:,.0f}) are at {pct:.0f}% of your ₹{monthly_budget_limit:,.0f} budget.",
        })

    for emi in [u for u in recurring_summary.get("upcoming_30_days", []) if u.get("payment_kind") == "EMI"][:2]:
        alerts.append({
            "severity": "info",
            "type": "upcoming_emi",
            "title": f"Upcoming EMI: {emi['merchant']}",
            "message": f"Estimated ₹{emi['average_amount']:,.0f} due around {emi['next_estimated_date']}.",
        })

    avg_inc = float(metrics.get("avg_monthly_income", 0.0))
    savings_rate = float(metrics.get("savings_rate_pct", 0.0))
    if avg_inc > 0:
        realistic_target = round(avg_inc * max(0.25, min(0.40, (savings_rate + 5.0) / 100.0)), -2)
        recommendations.append({
            "title": f"Lock in a ₹{realistic_target:,.0f}/month savings target",
            "category": "Savings Goal",
            "priority": "low",
            "reason": f"Based on your average monthly income of ₹{avg_inc:,.0f} and current {savings_rate:.1f}% savings rate.",
            "supporting_data": {"avg_income": round(avg_inc, 2), "current_savings_rate_pct": savings_rate, "suggested_target": realistic_target},
            "potential_impact": f"Accumulate ₹{realistic_target * 6:,.0f} over the next 6 months",
            "suggested_action": "Use the What-If Simulator to test allocating this amount into recurring savings or SIPs.",
        })

    return {"recommendations": recommendations, "alerts": alerts}
