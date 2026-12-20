from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.integrations.pan_adapter import PANVerificationAdapter
from app.models.entities import PANVerificationRecord, User
from app.schemas.schemas import PANVerifyRequest, PANRecordOut

router = APIRouter(prefix="/api/pan", tags=["PAN Verification"])


@router.post("/verify", response_model=PANRecordOut)
def verify_pan(payload: PANVerifyRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    result = PANVerificationAdapter.verify_pan(payload.pan_number, current_user.full_name, payload.consent_given)
    record = PANVerificationRecord(
        user_id=current_user.id,
        pan_masked=result["pan_masked"],
        pan_hash=result["pan_hash"],
        holder_name=result["holder_name"],
        consent_given=payload.consent_given,
        status=result["status"],
        provider=result["provider"],
        is_simulated=result["is_simulated"],
        reference_id=result["reference_id"],
        failure_reason=result["failure_reason"],
        verified_at=result["verified_at"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return PANRecordOut.model_validate(record)


@router.get("/status")
def get_pan_status(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    record = db.query(PANVerificationRecord).filter(PANVerificationRecord.user_id == current_user.id).order_by(PANVerificationRecord.created_at.desc()).first()
    if not record:
        return {"status": "not_submitted", "pan_masked": None, "is_simulated": True, "disclaimer": "Simulated PAN verification in demo mode unless authorized provider credentials are configured."}
    return PANRecordOut.model_validate(record)
