from typing import Any, Dict, List


def run_what_if_simulation(current_balance: float, baseline_monthly_income: float, baseline_monthly_expense: float, params: Dict[str, Any]) -> Dict[str, Any]:
    duration = int(params.get("duration_months", 6))
    one_time_purchase = float(params.get("one_time_purchase", 0.0))
    monthly_income_change = float(params.get("monthly_income_change", 0.0))
    income_change_pct = float(params.get("income_change_percent", 0.0))
    additional_expense = float(params.get("additional_monthly_expense", 0.0))
    additional_savings = float(params.get("additional_monthly_savings", 0.0))
    new_emi = float(params.get("new_monthly_emi", 0.0))

    mod_income = max(0.0, baseline_monthly_income * (1.0 + income_change_pct / 100.0) + monthly_income_change)
    mod_expense = max(0.0, baseline_monthly_expense + additional_expense + new_emi)
    base_net_monthly = baseline_monthly_income - baseline_monthly_expense
    mod_net_monthly = mod_income - mod_expense

    timeline: List[Dict[str, Any]] = []
    base_bal = mod_bal = min_mod_bal = float(current_balance)

    for m in range(1, duration + 1):
        base_bal = round(base_bal + base_net_monthly, 2)
        purchase_hit = one_time_purchase if m == 1 else 0.0
        mod_bal = round(mod_bal + mod_net_monthly + additional_savings - purchase_hit, 2)
        min_mod_bal = min(min_mod_bal, mod_bal)
        timeline.append({
            "month": f"Month {m}",
            "baseline_balance": base_bal,
            "modified_balance": mod_bal,
            "baseline_monthly_net": round(base_net_monthly, 2),
            "modified_monthly_net": round(mod_net_monthly + additional_savings - purchase_hit, 2),
        })

    base_total_savings = round(base_net_monthly * duration, 2)
    mod_total_savings = round((mod_net_monthly + additional_savings) * duration - one_time_purchase, 2)
    base_savings_rate = round((base_net_monthly / baseline_monthly_income * 100.0), 1) if baseline_monthly_income > 0 else 0.0
    mod_savings_rate = round(((mod_net_monthly + additional_savings) / mod_income * 100.0), 1) if mod_income > 0 else 0.0

    risks: List[str] = []
    if min_mod_bal < 0:
        risks.append(f"Projected balance drops below ₹0 (lowest point: ₹{min_mod_bal:,.0f}). High liquidity risk.")
    elif min_mod_bal < baseline_monthly_expense * 2:
        risks.append(f"Emergency buffer falls below 2 months of expenses (lowest projected balance: ₹{min_mod_bal:,.0f}).")
    if mod_net_monthly + additional_savings < 0:
        risks.append("Monthly cash flow turns negative under this scenario, depleting existing savings each month.")
    if new_emi > 0 and mod_income > 0 and (new_emi / mod_income) > 0.25:
        risks.append(f"The new EMI alone consumes {(new_emi / mod_income) * 100:.1f}% of monthly income. CashIQ does not assess credit eligibility or guarantee loan approval.")
    if 0 <= mod_savings_rate < 10:
        risks.append(f"Monthly savings rate compresses to {mod_savings_rate:.1f}%, leaving limited margin for unexpected bills.")

    if not risks:
        verdict = "Comfortable"
        summary = f"This scenario remains financially sustainable over {duration} months with an ending balance of ₹{mod_bal:,.0f}."
    elif min_mod_bal < 0 or (mod_net_monthly + additional_savings < 0):
        verdict = "High Risk"
        summary = f"This scenario strains your cash flow over {duration} months. Consider reducing the commitment or increasing your buffer."
    else:
        verdict = "Manageable with Caution"
        summary = f"Feasible over {duration} months (ending balance ₹{mod_bal:,.0f}), though it narrows your financial buffer."

    return {
        "scenario_name": params.get("scenario_name", "Custom Scenario"),
        "duration_months": duration,
        "verdict": verdict,
        "summary": summary,
        "baseline": {
            "monthly_income": round(baseline_monthly_income, 2),
            "monthly_expense": round(baseline_monthly_expense, 2),
            "monthly_net_cashflow": round(base_net_monthly, 2),
            "savings_rate_pct": base_savings_rate,
            "ending_balance": base_bal,
            "total_net_savings": base_total_savings,
        },
        "modified": {
            "monthly_income": round(mod_income, 2),
            "monthly_expense": round(mod_expense, 2),
            "monthly_net_cashflow": round(mod_net_monthly + additional_savings, 2),
            "savings_rate_pct": mod_savings_rate,
            "ending_balance": mod_bal,
            "total_net_savings": mod_total_savings,
            "lowest_projected_balance": round(min_mod_bal, 2),
        },
        "impact": {
            "ending_balance_diff": round(mod_bal - base_bal, 2),
            "total_savings_diff": round(mod_total_savings - base_total_savings, 2),
            "monthly_cashflow_diff": round((mod_net_monthly + additional_savings) - base_net_monthly, 2),
        },
        "risks": risks,
        "timeline": timeline,
        "disclaimer": "Simulated projections are mathematical scenarios based on your historical averages and inputs. They do not imply loan approval, credit eligibility, or guaranteed returns.",
    }
