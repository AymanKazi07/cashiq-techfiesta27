from datetime import date
from typing import Any, Dict, List
import pandas as pd
from sqlalchemy.orm import Session

from app.models.entities import BankAccount, Transaction, UserProfile
from app.analytics.recurring import detect_recurring_payments
from app.analytics.health_score import calculate_financial_health_score
from app.analytics.forecaster import generate_cashflow_forecast
from app.analytics.recommendations import generate_personalized_recommendations


def load_user_transactions_dicts(db: Session, user_id: int) -> List[Dict[str, Any]]:
    rows = db.query(Transaction).filter(Transaction.user_id == user_id).order_by(Transaction.txn_date.asc(), Transaction.id.asc()).all()
    return [
        {
            "id": r.id,
            "bank_account_id": r.bank_account_id,
            "txn_date": r.txn_date,
            "description": r.description,
            "merchant": r.merchant,
            "amount": float(r.amount),
            "txn_type": r.txn_type,
            "category": r.category,
            "is_transfer": bool(r.is_transfer),
            "payment_method": r.payment_method,
            "balance_after": float(r.balance_after),
        }
        for r in rows
    ]


def get_user_total_balance(db: Session, user_id: int) -> float:
    accounts = db.query(BankAccount).filter(BankAccount.user_id == user_id, BankAccount.is_active == True).all()
    return round(sum(float(a.current_balance) for a in accounts), 2)


def get_financial_overview(db: Session, user_id: int) -> Dict[str, Any]:
    accounts = db.query(BankAccount).filter(BankAccount.user_id == user_id, BankAccount.is_active == True).all()
    total_balance = round(sum(float(a.current_balance) for a in accounts), 2)
    txns = load_user_transactions_dicts(db, user_id)
    non_transfer = [t for t in txns if not t["is_transfer"]]

    if not non_transfer:
        return {
            "total_balance": total_balance,
            "monthly_income": 0.0,
            "monthly_expenses": 0.0,
            "monthly_investments": 0.0,
            "net_savings": 0.0,
            "savings_rate": 0.0,
            "linked_accounts_count": len(accounts),
            "mom_income_change_pct": 0.0,
            "mom_expense_change_pct": 0.0,
            "mom_savings_change_pct": 0.0,
            "current_period_label": date.today().strftime("%b %Y"),
            "statement_date_from": None,
            "statement_date_to": None,
            "statement_total_credited": 0.0,
            "statement_total_debited": 0.0,
            "transfers_excluded_total": 0.0,
        }

    df = pd.DataFrame(non_transfer)
    df["txn_date"] = pd.to_datetime(df["txn_date"])
    df["ym"] = df["txn_date"].dt.to_period("M")
    periods = sorted(df["ym"].unique())
    cur_p = periods[-1]
    prev_p = periods[-2] if len(periods) >= 2 else None

    def period_stats(p):
        sub = df[df["ym"] == p]
        inc = float(sub[sub["txn_type"] == "CREDIT"]["amount"].sum())
        exp = float(sub[(sub["txn_type"] == "DEBIT") & (sub["category"] != "Investments")]["amount"].sum())
        inv = float(sub[(sub["txn_type"] == "DEBIT") & (sub["category"] == "Investments")]["amount"].sum())
        # Net cash retained in bank = Income - (Living Expenses + Investments)
        retained = inc - exp - inv
        return inc, exp, inv, retained

    cur_inc, cur_exp, cur_inv, cur_ret = period_stats(cur_p)
    prev_inc, prev_exp, _, prev_ret = period_stats(prev_p) if prev_p is not None else (cur_inc, cur_exp, 0.0, cur_ret)

    def pct_delta(cur: float, prev: float) -> float:
        return round(((cur - prev) / abs(prev)) * 100.0, 1) if prev != 0 else 0.0

    # Total economic savings = retained cash + systematic investments (SIPs)
    total_saved_this_month = cur_ret + cur_inv
    total_credited_all = float(df[df["txn_type"] == "CREDIT"]["amount"].sum())
    total_debited_all = float(df[df["txn_type"] == "DEBIT"]["amount"].sum())

    return {
        "total_balance": total_balance,
        "monthly_income": round(cur_inc, 2),
        "monthly_expenses": round(cur_exp, 2),
        "monthly_investments": round(cur_inv, 2),
        "net_savings": round(total_saved_this_month, 2),
        "net_bank_surplus": round(cur_ret, 2),
        "savings_rate": round((total_saved_this_month / cur_inc * 100.0), 1) if cur_inc > 0 else 0.0,
        "linked_accounts_count": len(accounts),
        "mom_income_change_pct": pct_delta(cur_inc, prev_inc),
        "mom_expense_change_pct": pct_delta(cur_exp, prev_exp),
        "mom_savings_change_pct": pct_delta(cur_ret, prev_ret),
        "current_period_label": cur_p.strftime("%b %Y"),
        "previous_period_label": prev_p.strftime("%b %Y") if prev_p is not None else None,
        "statement_date_from": df["txn_date"].min().date().isoformat(),
        "statement_date_to": df["txn_date"].max().date().isoformat(),
        "statement_total_credited": round(total_credited_all, 2),
        "statement_total_debited": round(total_debited_all, 2),
        "transfers_excluded_total": round(sum(t["amount"] for t in txns if t["is_transfer"]), 2),
    }


def get_income_vs_expenses_series(db: Session, user_id: int, granularity: str = "monthly") -> List[Dict[str, Any]]:
    txns = [t for t in load_user_transactions_dicts(db, user_id) if not t["is_transfer"]]
    if not txns:
        return []
    df = pd.DataFrame(txns)
    df["txn_date"] = pd.to_datetime(df["txn_date"])

    if granularity == "weekly":
        df["bucket"] = df["txn_date"].dt.to_period("W").apply(lambda r: r.start_time.strftime("%d %b"))
        df["sort_key"] = df["txn_date"].dt.to_period("W")
        buckets = sorted(df["sort_key"].unique())[-12:]
    elif granularity == "yearly":
        df["bucket"] = df["txn_date"].dt.year.astype(str)
        df["sort_key"] = df["txn_date"].dt.year
        buckets = sorted(df["sort_key"].unique())
    else:
        df["bucket"] = df["txn_date"].dt.to_period("M").apply(lambda r: r.strftime("%b %Y"))
        df["sort_key"] = df["txn_date"].dt.to_period("M")
        buckets = sorted(df["sort_key"].unique())[-12:]

    series = []
    for b in buckets:
        sub = df[df["sort_key"] == b]
        inc = round(float(sub[sub["txn_type"] == "CREDIT"]["amount"].sum()), 2)
        exp = round(float(sub[(sub["txn_type"] == "DEBIT") & (sub["category"] != "Investments")]["amount"].sum()), 2)
        inv = round(float(sub[(sub["txn_type"] == "DEBIT") & (sub["category"] == "Investments")]["amount"].sum()), 2)
        net_bank = round(inc - exp - inv, 2)
        series.append({
            "period": str(sub["bucket"].iloc[0]),
            "income": inc,
            "expenses": exp,
            "investments": inv,
            "savings": round(inc - exp, 2),
            "net_cashflow": net_bank,
        })
    return series


def get_expense_breakdown(db: Session, user_id: int, months: int = 1) -> Dict[str, Any]:
    txns = [t for t in load_user_transactions_dicts(db, user_id) if not t["is_transfer"]]
    if not txns:
        return {"total_expenses": 0.0, "categories": []}
    df = pd.DataFrame(txns)
    df["txn_date"] = pd.to_datetime(df["txn_date"])
    df["ym"] = df["txn_date"].dt.to_period("M")
    target_periods = sorted(df["ym"].unique())[-max(1, months):]
    exp_df = df[(df["ym"].isin(target_periods)) & (df["txn_type"] == "DEBIT")]
    total = float(exp_df["amount"].sum())
    if total <= 0:
        return {"total_expenses": 0.0, "categories": []}

    palette = ["#0f766e", "#0284c7", "#1d4ed8", "#7c3aed", "#d97706", "#dc2626", "#059669", "#4f46e5", "#db2777", "#64748b"]
    grouped = exp_df.groupby("category").agg(total_amount=("amount", "sum"), txn_count=("amount", "count")).sort_values("total_amount", ascending=False)
    categories = [
        {
            "category": str(cat),
            "amount": round(float(row["total_amount"]), 2),
            "percentage": round((float(row["total_amount"]) / total) * 100.0, 1),
            "transaction_count": int(row["txn_count"]),
            "color": palette[idx % len(palette)],
        }
        for idx, (cat, row) in enumerate(grouped.iterrows())
    ]
    return {"total_expenses": round(total, 2), "months_included": len(target_periods), "categories": categories}


def get_full_financial_bundle(db: Session, user_id: int) -> Dict[str, Any]:
    txns = load_user_transactions_dicts(db, user_id)
    total_balance = get_user_total_balance(db, user_id)
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    budget_limit = float(profile.monthly_budget_limit) if profile and profile.monthly_budget_limit else 65000.0

    overview = get_financial_overview(db, user_id)
    recurring = detect_recurring_payments(txns)
    health = calculate_financial_health_score(txns, total_balance, recurring)
    forecast = generate_cashflow_forecast(txns, total_balance, recurring)
    recs_alerts = generate_personalized_recommendations(txns, total_balance, recurring, health, budget_limit)

    return {
        "overview": overview,
        "recurring": recurring,
        "health": health,
        "forecast": forecast,
        "recommendations": recs_alerts["recommendations"],
        "alerts": recs_alerts["alerts"],
    }
