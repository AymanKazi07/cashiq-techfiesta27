from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.deps import get_db, get_current_user
from app.models.entities import User
from app.services.finance_service import load_user_transactions_dicts, get_user_total_balance
from app.analytics.recurring import detect_recurring_payments
from app.analytics.health_score import calculate_financial_health_score

router = APIRouter(prefix="/api/health", tags=["Financial Health Score"])


@router.get("")
def get_financial_health(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    txns = load_user_transactions_dicts(db, current_user.id)
    return calculate_financial_health_score(txns, get_user_total_balance(db, current_user.id), detect_recurring_payments(txns))
