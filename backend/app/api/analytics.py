from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.models.entities import User
from app.services.finance_service import get_financial_overview, get_income_vs_expenses_series, get_expense_breakdown, get_full_financial_bundle

router = APIRouter(prefix="/api/analytics", tags=["Spending Analytics"])


@router.get("/overview")
def overview(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_financial_overview(db, current_user.id)


@router.get("/income-vs-expenses")
def income_vs_expenses(granularity: str = Query(default="monthly", pattern="^(weekly|monthly|yearly)$"), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"granularity": granularity, "series": get_income_vs_expenses_series(db, current_user.id, granularity)}


@router.get("/expense-breakdown")
def expense_breakdown(months: int = Query(default=1, ge=1, le=12), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_expense_breakdown(db, current_user.id, months=months)


@router.get("/dashboard-summary")
def dashboard_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bundle = get_full_financial_bundle(db, current_user.id)
    return {
        "overview": bundle["overview"],
        "monthly_series": get_income_vs_expenses_series(db, current_user.id, "monthly"),
        "expense_breakdown": get_expense_breakdown(db, current_user.id, months=1),
        "upcoming_payments": bundle["recurring"]["upcoming_30_days"][:6],
        "alerts": bundle["alerts"],
        "health_score": {"overall_score": bundle["health"]["overall_score"], "score_category": bundle["health"]["score_category"]},
    }
