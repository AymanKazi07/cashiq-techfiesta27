from datetime import date, datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.integrations.aa_adapter import DEMO_INSTITUTIONS, AccountAggregatorAdapter
from app.models.entities import AccountConsent, BankAccount, BankInstitution, Transaction, User
from app.schemas.schemas import ConsentCreateRequest, ConsentApproveRequest

router = APIRouter(prefix="/api/consents", tags=["Account Aggregator Consents"])


def _serialize_consent(c: AccountConsent):
    return {
        "id": c.id,
        "institution_id": c.institution_id,
        "institution_name": c.institution.name if c.institution else "Unknown Bank",
        "consent_handle": c.consent_handle,
        "fi_types": c.fi_types,
        "purpose": c.purpose,
        "data_range_from": c.data_range_from,
        "data_range_to": c.data_range_to,
        "frequency": c.frequency,
        "valid_until": c.valid_until,
        "status": c.status,
        "provider": c.provider,
        "is_simulated": c.is_simulated,
        "approved_at": c.approved_at,
        "revoked_at": c.revoked_at,
        "created_at": c.created_at,
    }


@router.get("")
def list_consents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(AccountConsent).filter(AccountConsent.user_id == current_user.id).order_by(AccountConsent.created_at.desc()).all()
    return {
        "active": [_serialize_consent(c) for c in rows if c.status == "ACTIVE"],
        "history": [_serialize_consent(c) for c in rows],
        "retention_notice": "Revoking consent immediately stops future Account Aggregator data fetches from that bank. Previously fetched transactions remain in your local CashIQ workspace unless explicitly deleted.",
    }


@router.post("/initiate")
def initiate_consents(payload: ConsentCreateRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    today = date.today()
    created = []
    for inst_id in payload.institution_ids:
        inst = db.query(BankInstitution).filter(BankInstitution.id == inst_id).first()
        if not inst:
            raise HTTPException(status_code=404, detail=f"Bank institution {inst_id} not found.")
        consent = AccountConsent(
            user_id=current_user.id,
            institution_id=inst.id,
            consent_handle=AccountAggregatorAdapter.create_consent_handle(inst.fip_id),
            fi_types=payload.fi_types,
            purpose=payload.purpose,
            data_range_from=today - timedelta(days=180),
            data_range_to=today + timedelta(days=payload.duration_months * 30),
            frequency=payload.frequency,
            valid_until=datetime.now(timezone.utc) + timedelta(days=payload.duration_months * 30),
            status="PENDING",
            provider=AccountAggregatorAdapter.get_provider_name(),
            is_simulated=AccountAggregatorAdapter.is_simulated(),
        )
        db.add(consent)
        db.flush()
        db.refresh(consent)
        created.append(_serialize_consent(consent))
    db.commit()
    return {"consents": created, "requires_otp": True, "demo_otp_hint": "Enter any 6-digit numeric code (e.g., 123456) for simulated AA OTP verification."}


@router.post("/{consent_id}/approve")
def approve_consent(consent_id: int, payload: ConsentApproveRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    consent = db.query(AccountConsent).filter(AccountConsent.id == consent_id, AccountConsent.user_id == current_user.id).first()
    if not consent:
        raise HTTPException(status_code=404, detail="Consent not found.")
    if not AccountAggregatorAdapter.verify_simulated_otp(payload.otp_code):
        raise HTTPException(status_code=400, detail="Invalid OTP format. Enter a 4 to 6 digit numeric code.")

    consent.status = "ACTIVE"
    consent.approved_at = datetime.now(timezone.utc)

    inst = consent.institution
    existing_acct = db.query(BankAccount).filter(BankAccount.user_id == current_user.id, BankAccount.institution_id == inst.id).first()
    meta = next((i for i in DEMO_INSTITUTIONS if i["fip_id"] == inst.fip_id), None)
    acct_meta = meta["sample_accounts"][0] if meta else {
        "external_account_ref": f"{inst.short_code}-SAV-1001",
        "nickname": f"{inst.name} Savings",
        "masked_account_number": "XXXX XXXX 1001",
        "account_type": "Savings",
        "ifsc_code": f"{inst.short_code}0000101",
        "opening_balance": 45000.0,
    }

    fetched_count = 0
    if not existing_acct:
        txns_data, final_balance = AccountAggregatorAdapter.generate_synthetic_transactions_for_account(fip_id=inst.fip_id, opening_balance=acct_meta["opening_balance"], months=6)
        new_acct = BankAccount(
            user_id=current_user.id,
            institution_id=inst.id,
            external_account_ref=acct_meta["external_account_ref"],
            nickname=acct_meta["nickname"],
            masked_account_number=acct_meta["masked_account_number"],
            account_type=acct_meta["account_type"],
            ifsc_code=acct_meta["ifsc_code"],
            opening_balance=acct_meta["opening_balance"],
            current_balance=final_balance,
            currency="INR",
            is_active=True,
            is_simulated=True,
            last_synced_at=datetime.now(timezone.utc),
        )
        db.add(new_acct)
        db.flush()
        for t in txns_data:
            db.add(Transaction(
                user_id=current_user.id,
                bank_account_id=new_acct.id,
                external_txn_id=f"U{current_user.id}-{t['external_txn_id']}",
                txn_date=t["txn_date"],
                description=t["description"],
                merchant=t["merchant"],
                amount=t["amount"],
                txn_type=t["txn_type"],
                category=t["category"],
                is_transfer=t["is_transfer"],
                payment_method=t["payment_method"],
                balance_after=t["balance_after"],
            ))
        fetched_count = len(txns_data)
    else:
        existing_acct.is_active = True
        existing_acct.last_synced_at = datetime.now(timezone.utc)

    current_user.onboarding_completed = True
    db.commit()
    return {"consent": _serialize_consent(consent), "transactions_fetched": fetched_count, "message": f"Consent approved for {inst.name}. Synced {fetched_count} transactions."}


@router.post("/{consent_id}/reject")
def reject_consent(consent_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    consent = db.query(AccountConsent).filter(AccountConsent.id == consent_id, AccountConsent.user_id == current_user.id).first()
    if not consent:
        raise HTTPException(status_code=404, detail="Consent not found.")
    consent.status = "REJECTED"
    db.commit()
    return {"consent": _serialize_consent(consent)}


@router.post("/{consent_id}/revoke")
def revoke_consent(consent_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    consent = db.query(AccountConsent).filter(AccountConsent.id == consent_id, AccountConsent.user_id == current_user.id).first()
    if not consent:
        raise HTTPException(status_code=404, detail="Consent not found.")
    consent.status = "REVOKED"
    consent.revoked_at = datetime.now(timezone.utc)
    db.commit()
    return {"consent": _serialize_consent(consent), "notice": "Consent revoked. Future syncs from this institution are disabled."}
