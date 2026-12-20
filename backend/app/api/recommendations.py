from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.deps import get_db, get_current_user
from app.models.entities import User
from app.services.finance_service import get_full_financial_bundle

router = APIRouter(prefix="/api/recommendations", tags=["Personalized Recommendations"])


@router.get("")
def get_recommendations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bundle = get_full_financial_bundle(db, current_user.id)
    return {"recommendations": bundle["recommendations"], "alerts": bundle["alerts"]}
