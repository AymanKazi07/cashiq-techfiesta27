import re
from typing import Any, Dict, List, Tuple
from sqlalchemy.orm import Session

from app.services.finance_service import (
    get_full_financial_bundle,
    get_expense_breakdown,
    get_income_vs_expenses_series,
)
from app.analytics.simulator import run_what_if_simulation
from app.integrations.llm_adapter import LLMAdapter

SUGGESTED_PROMPTS = [
    "How much did I spend this month?",
    "Where am I spending the most?",
    "How much did I save last month?",
    "Which subscriptions are costing me the most?",
    "Can I afford a ₹15,000 purchase next month?",
    "How much will I save if I reduce food expenses by 20%?",
    "What are my upcoming recurring payments?",
    "Why has my spending increased?",
    "Give me a summary of my financial health.",
]


def _extract_amount(text: str) -> float:
    cleaned = text.replace(",", "")
    m = re.search(r"(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)", cleaned, re.IGNORECASE)
    return float(m.group(1)) if m else 0.0


def _extract_percent(text: str) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
    return float(m.group(1)) if m else 20.0


def answer_copilot_query(db: Session, user_id: int, query: str) -> Tuple[str, List[str], Dict[str, Any]]:
    q = (query or "").strip()
    ql = q.lower()

    if any(k in ql for k in ["transfer money", "pay my bill", "send ₹", "otp", "password", "pin"]):
        return (
            "CashIQ Copilot is a read-only financial analytics assistant. I cannot execute bank transfers, "
            "initiate payments, or accept banking passwords or OTPs. I can analyze your balances, "
            "cash flow, upcoming obligations, or simulate how a payment affects your budget.",
            ["safety_guardrail"],
            {},
        )

    bundle = get_full_financial_bundle(db, user_id)
    overview = bundle["overview"]
    recurring = bundle["recurring"]
    health = bundle["health"]
    forecast = bundle["forecast"]
    breakdown = get_expense_breakdown(db, user_id, months=1)
    monthly_series = get_income_vs_expenses_series(db, user_id, granularity="monthly")

    tools_used: List[str] = []
    verified_context: Dict[str, Any] = {}
    fallback_answer = ""

    if "afford" in ql or "purchase" in ql or "buy" in ql or "emi" in ql:
        amt = _extract_amount(q) or 15000.0
        is_emi = "emi" in ql
        metrics = health.get("metrics_snapshot", {})
        base_inc = float(metrics.get("avg_monthly_income", overview["monthly_income"]))
        base_exp = float(metrics.get("avg_monthly_expense", overview["monthly_expenses"]))
        sim = run_what_if_simulation(
            current_balance=overview["total_balance"],
            baseline_monthly_income=base_inc,
            baseline_monthly_expense=base_exp,
            params={
                "one_time_purchase": 0.0 if is_emi else amt,
                "new_monthly_emi": amt if is_emi else 0.0,
                "duration_months": 6,
                "scenario_name": f"Copilot Simulation: ₹{amt:,.0f}",
            },
        )
        tools_used = ["get_financial_overview", "run_what_if_simulation"]
        verified_context = {"simulation": sim, "current_balance": overview["total_balance"]}
        label = "Monthly EMI" if is_emi else "One-Time Purchase"
        fallback_answer = (
            f"**Affordability Analysis ({label} of ₹{amt:,.0f})**\n\n"
            f"• **Verdict:** {sim['verdict']}\n"
            f"• **Current Total Balance (Actual):** ₹{overview['total_balance']:,.0f}\n"
            f"• **Baseline Avg Monthly Surplus:** ₹{sim['baseline']['monthly_net_cashflow']:,.0f}/month\n"
            f"• **Projected Balance after 6 Months (Forecast):** ₹{sim['modified']['ending_balance']:,.0f} "
            f"(vs ₹{sim['baseline']['ending_balance']:,.0f} baseline; difference: ₹{sim['impact']['ending_balance_diff']:,.0f})\n\n"
            f"{sim['summary']}"
        )
        if sim["risks"]:
            fallback_answer += "\n\n**Risks to watch:**\n" + "\n".join(f"- {r}" for r in sim["risks"])

    elif "reduce" in ql or "cut" in ql or "if i save" in ql:
        pct = _extract_percent(q)
        target_cat = next((c for c in breakdown.get("categories", []) if c["category"].lower().split()[0] in ql), None)
        if not target_cat and breakdown.get("categories"):
            target_cat = breakdown["categories"][0]
        tools_used = ["get_expense_breakdown"]
        if target_cat:
            monthly_save = round(target_cat["amount"] * (pct / 100.0), 2)
            yearly_save = round(monthly_save * 12, 2)
            verified_context = {"category": target_cat["category"], "current_monthly_spend": target_cat["amount"], "reduction_pct": pct, "monthly_savings": monthly_save, "annual_savings": yearly_save}
            fallback_answer = (
                f"In **{overview['current_period_label']}** (actual data), you spent **₹{target_cat['amount']:,.0f}** on **{target_cat['category']}**.\n\n"
                f"• Reducing **{target_cat['category']}** by **{pct:.0f}%** saves **₹{monthly_save:,.0f}/month**.\n"
                f"• Over 6 months, that adds **₹{monthly_save * 6:,.0f}** (and **₹{yearly_save:,.0f}/year**) to your savings."
            )
        else:
            fallback_answer = "Not enough categorized expense transactions yet to compute a reduction scenario."

    elif "subscription" in ql or "recurring" in ql or "upcoming" in ql or "bills" in ql:
        tools_used = ["detect_recurring_payments"]
        items = recurring.get("items", [])
        subs = [i for i in items if i["payment_kind"] == "Subscription"]
        verified_context = {"recurring_summary": recurring}
        if "subscription" in ql:
            subs_sorted = sorted(subs, key=lambda x: x["average_amount"], reverse=True)
            lines = [f"- **{s['merchant']}**: ₹{s['average_amount']:,.0f}/{s['frequency'].lower()} (next est. {s['next_estimated_date']})" for s in subs_sorted]
            fallback_answer = f"You have **{len(subs_sorted)} active subscriptions** costing **₹{recurring['subscription_total']:,.0f}/month** (₹{recurring['subscription_total'] * 12:,.0f}/year):\n\n" + ("\n".join(lines) if lines else "No recurring subscriptions detected.")
        else:
            up = recurring.get("upcoming_30_days", [])
            lines = [f"- **{u['merchant']}** ({u['payment_kind']}): ₹{u['average_amount']:,.0f} — est. {u['next_estimated_date']}" for u in up[:8]]
            fallback_answer = f"Total estimated monthly recurring outflow is **₹{recurring['monthly_recurring_total']:,.0f}** (Confirmed obligations: ₹{recurring['confirmed_obligations_total']:,.0f}).\n\n**Upcoming in next 30 days (estimated):**\n" + ("\n".join(lines) if lines else "No upcoming recurring payments detected.")

    elif "health" in ql or "score" in ql:
        tools_used = ["calculate_financial_health_score"]
        verified_context = {"health_score": health}
        factor_lines = [f"- **{f['name']}**: {f['score']}/{f['max_score']} ({f['metric_value']})" for f in health.get("factors", [])]
        top_rec = health["recommendations"][0] if health.get("recommendations") else "Maintain your current savings discipline."
        fallback_answer = (
            f"Your **CashIQ Financial Health Score** is **{health['overall_score']}/100 ({health['score_category']})**, "
            f"calculated from {health.get('months_analyzed', 0)} months of actual linked transactions.\n\n"
            f"**Factor Breakdown:**\n" + "\n".join(factor_lines)
            + f"\n\n**Top Recommendation:** {top_rec}\n\n*Note: Transparent prototype heuristic, not an official credit rating.*"
        )

    elif "forecast" in ql or "next month" in ql or "predict" in ql or "how much should i save" in ql:
        tools_used = ["generate_cashflow_forecast", "get_financial_overview"]
        h30 = forecast["horizons"][0] if forecast.get("horizons") else None
        verified_context = {"forecast": forecast["horizons"], "overview": overview}
        if h30:
            suggested_save = round(max(0.0, h30["projected_income"] * 0.28), -2)
            fallback_answer = (
                f"**Next 30-Day Cash-Flow Estimate** *(Forecast — not guaranteed)*:\n\n"
                f"• **Projected Income:** ₹{h30['projected_income']:,.0f}\n"
                f"• **Projected Expenses:** ₹{h30['projected_expenses']:,.0f}\n"
                f"• **Projected Net Cash Flow:** ₹{h30['projected_net_cashflow']:,.0f}\n"
                f"• **Projected Balance in 30 Days:** ₹{h30['projected_ending_balance']:,.0f} "
                f"(range: ₹{h30['lower_bound_balance']:,.0f} – ₹{h30['upper_bound_balance']:,.0f})\n\n"
                f"Aiming to save **₹{suggested_save:,.0f}** next month (~28% of projected income) is a strong target."
            )
        else:
            fallback_answer = "More transaction history is needed to generate a reliable cash-flow forecast."

    elif "most" in ql or "top" in ql or "category" in ql or "where" in ql:
        tools_used = ["get_expense_breakdown"]
        cats = breakdown.get("categories", [])[:5]
        verified_context = {"expense_breakdown": cats, "total": breakdown.get("total_expenses", 0)}
        lines = [f"{idx + 1}. **{c['category']}**: ₹{c['amount']:,.0f} ({c['percentage']}% across {c['transaction_count']} txns)" for idx, c in enumerate(cats)]
        fallback_answer = f"In **{overview['current_period_label']}**, your total expenses were **₹{breakdown['total_expenses']:,.0f}** (excluding internal self-transfers). Top categories:\n\n" + "\n".join(lines)

    elif "last month" in ql or "increased" in ql or "why" in ql:
        tools_used = ["get_income_vs_expenses_series", "get_financial_overview"]
        verified_context = {"monthly_series": monthly_series[-3:], "overview": overview}
        if len(monthly_series) >= 2:
            prev, curr = monthly_series[-2], monthly_series[-1]
            diff_exp = curr["expenses"] - prev["expenses"]
            direction = "increased" if diff_exp >= 0 else "decreased"
            fallback_answer = (
                f"**Month-over-Month Comparison ({prev['period']} → {curr['period']}):**\n\n"
                f"• **{prev['period']} (Actual):** Income ₹{prev['income']:,.0f} | Expenses ₹{prev['expenses']:,.0f} | **Net Savings ₹{prev['savings']:,.0f}**\n"
                f"• **{curr['period']} (Actual):** Income ₹{curr['income']:,.0f} | Expenses ₹{curr['expenses']:,.0f} | **Net Savings ₹{curr['savings']:,.0f}**\n\n"
                f"Your expenses {direction} by **₹{abs(diff_exp):,.0f}** ({overview['mom_expense_change_pct']:+.1f}% MoM)."
            )
            if bundle["alerts"]:
                fallback_answer += f" Key driver flagged: {bundle['alerts'][0]['title']} — {bundle['alerts'][0]['message']}"
        else:
            fallback_answer = f"Your latest recorded net savings are ₹{overview['net_savings']:,.0f}."

    else:
        tools_used = ["get_financial_overview", "get_expense_breakdown"]
        top_cat = breakdown["categories"][0] if breakdown.get("categories") else None
        verified_context = {"overview": overview, "top_category": top_cat}
        top_line = f"• **Largest Expense Category:** {top_cat['category']} (₹{top_cat['amount']:,.0f}, {top_cat['percentage']}%)\n" if top_cat else ""
        fallback_answer = (
            f"**Financial Snapshot for {overview['current_period_label']} (Actual Data):**\n\n"
            f"• **Total Available Balance:** ₹{overview['total_balance']:,.0f} across {overview['linked_accounts_count']} linked accounts\n"
            f"• **Monthly Income:** ₹{overview['monthly_income']:,.0f} ({overview['mom_income_change_pct']:+.1f}% MoM)\n"
            f"• **Monthly Expenses:** ₹{overview['monthly_expenses']:,.0f} ({overview['mom_expense_change_pct']:+.1f}% MoM)\n"
            f"• **Net Savings:** ₹{overview['net_savings']:,.0f} (**{overview['savings_rate']}%** savings rate)\n"
            + top_line
            + "\n*(Internal transfers between your own accounts are excluded from income and expense totals.)*"
        )

    return LLMAdapter.generate_explanation(q, verified_context, fallback_answer), tools_used, verified_context
