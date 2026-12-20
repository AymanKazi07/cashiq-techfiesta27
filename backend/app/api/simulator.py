from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.deps import get_db, get_current_user
from app.models.entities import User
from app.schemas.schemas import WhatIfRequest
from app.services.finance_service import get_full_financial_bundle
from app.analytics.simulator import run_what_if_simulation

router = APIRouter(prefix="/api/simulator", tags=["What-If Financial Simulator"])


@router.post("/run")
def run_simulation(payload: WhatIfRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bundle = get_full_financial_bundle(db, current_user.id)
    overview = bundle["overview"]
    metrics = bundle["health"].get("metrics_snapshot", {})
    return run_what_if_simulation(
        current_balance=overview["total_balance"],
        baseline_monthly_income=float(metrics.get("avg_monthly_income", overview["monthly_income"])),
        baseline_monthly_expense=float(metrics.get("avg_monthly_expense", overview["monthly_expenses"])),
        params=payload.model_dump(),
    )
