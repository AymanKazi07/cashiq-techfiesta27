from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.deps import get_db, get_current_user
from app.models.entities import User
from app.services.finance_service import load_user_transactions_dicts
from app.analytics.recurring import detect_recurring_payments

router = APIRouter(prefix="/api/recurring", tags=["Recurring Payments"])


@router.get("")
def get_recurring_payments(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return detect_recurring_payments(load_user_transactions_dicts(db, current_user.id))
