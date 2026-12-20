from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.core.security import normalize_mobile
from app.models.entities import User, UserProfile, UserPreference, PANVerificationRecord, BankAccount
from app.schemas.schemas import ProfileUpdateRequest, PreferencesUpdateRequest

router = APIRouter(prefix="/api/users", tags=["Users & Settings"])


@router.get("/profile")
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    prefs = db.query(UserPreference).filter(UserPreference.user_id == current_user.id).first()
    pan = db.query(PANVerificationRecord).filter(PANVerificationRecord.user_id == current_user.id).order_by(PANVerificationRecord.created_at.desc()).first()
    accounts_count = db.query(BankAccount).filter(BankAccount.user_id == current_user.id, BankAccount.is_active == True).count()
    return {
        "user": {
            "id": current_user.id,
            "full_name": current_user.full_name,
            "email": current_user.email,
            "mobile_number": current_user.mobile_number,
            "auth_provider": current_user.auth_provider,
            "email_verified": current_user.email_verified,
            "is_demo_user": current_user.is_demo_user,
            "onboarding_completed": current_user.onboarding_completed,
        },
        "profile": {
            "occupation": profile.occupation if profile else "",
            "city": profile.city if profile else "",
            "monthly_savings_goal": profile.monthly_savings_goal if profile else 25000.0,
            "monthly_budget_limit": profile.monthly_budget_limit if profile else 65000.0,
            "risk_profile": profile.risk_profile if profile else "Moderate",
            "currency": profile.currency if profile else "INR",
            "locale": profile.locale if profile else "en-IN",
        },
        "preferences": {
            "theme": prefs.theme if prefs else "light",
            "email_alerts": prefs.email_alerts if prefs else True,
            "budget_alerts": prefs.budget_alerts if prefs else True,
            "recurring_alerts": prefs.recurring_alerts if prefs else True,
            "weekly_digest": prefs.weekly_digest if prefs else True,
            "data_retention_days": prefs.data_retention_days if prefs else 365,
        },
        "onboarding_status": {
            "pan_verified": bool(pan and pan.status == "verified"),
            "pan_masked": pan.pan_masked if pan else None,
            "linked_accounts_count": accounts_count,
            "completed": current_user.onboarding_completed,
        },
    }


@router.put("/profile")
def update_profile(payload: ProfileUpdateRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.mobile_number is not None:
        current_user.mobile_number = payload.mobile_number.strip()
        current_user.mobile_normalized = normalize_mobile(payload.mobile_number)
    for field in ["occupation", "city", "monthly_savings_goal", "monthly_budget_limit", "risk_profile"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)
    db.commit()
    return {"status": "updated"}


@router.put("/preferences")
def update_preferences(payload: PreferencesUpdateRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prefs = db.query(UserPreference).filter(UserPreference.user_id == current_user.id).first()
    if not prefs:
        prefs = UserPreference(user_id=current_user.id)
        db.add(prefs)
    for field in ["theme", "email_alerts", "budget_alerts", "recurring_alerts", "weekly_digest", "data_retention_days"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(prefs, field, val)
    db.commit()
    return {"status": "updated"}


@router.post("/complete-onboarding")
def complete_onboarding(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    current_user.onboarding_completed = True
    db.commit()
    return {"onboarding_completed": True}
