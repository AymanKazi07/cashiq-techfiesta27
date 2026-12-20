from datetime import date
from typing import Any, Dict, List
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge


def _add_months(year: int, month: int, offset: int) -> date:
    m = month + offset
    y = year + (m - 1) // 12
    m = ((m - 1) % 12) + 1
    return date(y, m, 1)


def generate_cashflow_forecast(
    transactions: List[Dict[str, Any]],
    current_balance: float,
    recurring_summary: Dict[str, Any],
    reference_date: date | None = None,
) -> Dict[str, Any]:
    non_transfer = [t for t in transactions if not t.get("is_transfer", False)]
    if not non_transfer:
        return {
            "current_balance": round(current_balance, 2),
            "horizons": [],
            "chart_series": [],
            "upcoming_expected_expenses": [],
            "model_used": "Insufficient historical data",
            "disclaimer": "Forecasts are statistical estimates based on historical patterns and are not guaranteed financial outcomes.",
        }

    df = pd.DataFrame(non_transfer)
    df["txn_date"] = pd.to_datetime(df["txn_date"])
    df["ym"] = df["txn_date"].dt.to_period("M")

    max_txn_date = df["txn_date"].max().date()
    anchor_date = reference_date or max_txn_date

    # Include all non-transfer inflows & outflows (including SIPs) for true cash-flow forecasting
    inc_m = df[df["txn_type"] == "CREDIT"].groupby("ym")["amount"].sum()
    exp_m = df[df["txn_type"] == "DEBIT"].groupby("ym")["amount"].sum()
    all_periods = sorted(set(inc_m.index).union(set(exp_m.index)))

    hist_rows = []
    for p in all_periods:
        inc = float(inc_m.get(p, 0.0))
        exp = float(exp_m.get(p, 0.0))
        hist_rows.append({
            "period": p.strftime("%b %Y"),
            "income": round(inc, 2),
            "expenses": round(exp, 2),
            "net_cashflow": round(inc - exp, 2),
            "is_forecast": False,
        })

    # If the latest month is only a partial month (< 15 days) and we have >= 3 full prior months, fit on full months
    fit_rows = hist_rows[:-1] if (len(hist_rows) >= 4 and max_txn_date.day < 15) else hist_rows
    inc_vals = np.array([r["income"] for r in fit_rows], dtype=float)
    exp_vals = np.array([r["expenses"] for r in fit_rows], dtype=float)

    base_inc = float(np.mean(inc_vals)) if len(inc_vals) else 0.0
    base_exp = float(np.mean(exp_vals)) if len(exp_vals) else 0.0

    # Blend with detected recurring baseline if recurring obligations exceed sparse sample
    recurring_monthly = float(recurring_summary.get("monthly_recurring_total", 0.0))
    if recurring_monthly > 0 and base_exp < recurring_monthly:
        base_exp = recurring_monthly

    if len(fit_rows) >= 3:
        X = np.arange(len(fit_rows)).reshape(-1, 1)
        next_x = np.array([[len(fit_rows)], [len(fit_rows) + 1], [len(fit_rows) + 2]])
        inc_model = Ridge(alpha=5.0).fit(X, inc_vals)
        exp_model = Ridge(alpha=5.0).fit(X, exp_vals)
        pred_inc_months = [max(0.0, 0.7 * base_inc + 0.3 * float(v)) for v in inc_model.predict(next_x)]
        pred_exp_months = [max(0.0, 0.7 * base_exp + 0.3 * float(v)) for v in exp_model.predict(next_x)]
        model_used = f"Exact Statement Average + Ridge Trend ({len(fit_rows)} months analyzed)"
    else:
        pred_inc_months = [base_inc] * 3
        pred_exp_months = [base_exp] * 3
        model_used = f"Statement Historical Baseline ({len(fit_rows)} month{'s' if len(fit_rows) > 1 else ''} analyzed)"

    net_std = float(np.std(inc_vals - exp_vals)) if len(fit_rows) >= 2 else (base_exp * 0.10)
    monthly_uncertainty = max(net_std, base_exp * 0.05, 1500.0)

    horizons = []
    cum_inc = cum_exp = 0.0
    chart_series = list(hist_rows)
    last_period = all_periods[-1]

    for m_idx, days in enumerate([30, 60, 90]):
        m_inc = round(pred_inc_months[m_idx], 2)
        m_exp = round(pred_exp_months[m_idx], 2)
        m_net = round(m_inc - m_exp, 2)
        cum_inc = round(cum_inc + m_inc, 2)
        cum_exp = round(cum_exp + m_exp, 2)
        cum_net = round(cum_inc - cum_exp, 2)
        running_bal = round(current_balance + cum_net, 2)
        band = round(monthly_uncertainty * np.sqrt(m_idx + 1), 2)

        horizons.append({
            "horizon_days": days,
            "projected_income": cum_inc,
            "projected_expenses": cum_exp,
            "projected_net_cashflow": cum_net,
            "projected_ending_balance": running_bal,
            "lower_bound_balance": round(running_bal - band, 2),
            "upper_bound_balance": round(running_bal + band, 2),
            "confidence_band": band,
        })

        f_date = _add_months(last_period.year, last_period.month, m_idx + 1)
        chart_series.append({
            "period": f"{f_date.strftime('%b %Y')} (Est.)",
            "income": m_inc,
            "expenses": m_exp,
            "net_cashflow": m_net,
            "projected_balance": running_bal,
            "lower_bound": round(running_bal - band, 2),
            "upper_bound": round(running_bal + band, 2),
            "is_forecast": True,
        })

    return {
        "current_balance": round(current_balance, 2),
        "as_of_date": anchor_date.isoformat(),
        "horizons": horizons,
        "chart_series": chart_series,
        "upcoming_expected_expenses": recurring_summary.get("upcoming_30_days", []),
        "model_used": model_used,
        "disclaimer": "Forecasted figures are statistical estimates derived strictly from your uploaded statement transactions and detected recurring payments.",
    }
