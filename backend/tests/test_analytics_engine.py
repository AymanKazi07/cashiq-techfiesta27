import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from datetime import date
from app.integrations.aa_adapter import AccountAggregatorAdapter, DEMO_INSTITUTIONS
from app.analytics.categorizer import categorizer
from app.analytics.recurring import detect_recurring_payments
from app.analytics.health_score import calculate_financial_health_score
from app.analytics.forecaster import generate_cashflow_forecast
from app.analytics.simulator import run_what_if_simulation
from app.analytics.recommendations import generate_personalized_recommendations


def test_end_to_end_financial_engines():
    all_txns = []
    total_bal = 0.0
    for fip_id in ["HDFC-FIP", "SBI-FIP", "ICICI-FIP"]:
        meta = next(i for i in DEMO_INSTITUTIONS if i["fip_id"] == fip_id)
        opening = meta["sample_accounts"][0]["opening_balance"]
        txns, final_bal = AccountAggregatorAdapter.generate_synthetic_transactions_for_account(fip_id=fip_id, opening_balance=opening, months=6, reference_date=date(2026, 12, 19))
        credits = sum(t["amount"] for t in txns if t["txn_type"] == "CREDIT")
        debits = sum(t["amount"] for t in txns if t["txn_type"] == "DEBIT")
        assert abs((opening + credits - debits) - final_bal) < 0.01
        all_txns.extend(txns)
        total_bal += final_bal

    rec = detect_recurring_payments(all_txns, reference_date=date(2026, 12, 19))
    health = calculate_financial_health_score(all_txns, round(total_bal, 2), rec)
    fc = generate_cashflow_forecast(all_txns, round(total_bal, 2), rec, reference_date=date(2026, 12, 19))
    sim = run_what_if_simulation(round(total_bal, 2), health["metrics_snapshot"]["avg_monthly_income"], health["metrics_snapshot"]["avg_monthly_expense"], {"one_time_purchase": 15000, "duration_months": 6})
    ra = generate_personalized_recommendations(all_txns, round(total_bal, 2), rec, health, 68000.0)
    assert len(all_txns) >= 120 and len(rec["items"]) >= 8 and 0 <= health["overall_score"] <= 100
    assert len(fc["horizons"]) == 3 and sim["impact"]["ending_balance_diff"] == -15000.0 and len(ra["recommendations"]) >= 3
