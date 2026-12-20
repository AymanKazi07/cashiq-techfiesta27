from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.models.entities import AccountConsent, BankAccount, Transaction, User

router = APIRouter(prefix="/api/accounts", tags=["Bank Accounts"])


@router.get("")
def list_accounts(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    accounts = db.query(BankAccount).filter(BankAccount.user_id == current_user.id, BankAccount.is_active == True).all()
    consents = db.query(AccountConsent).filter(AccountConsent.user_id == current_user.id).order_by(AccountConsent.created_at.desc()).all()
    consent_by_inst = {}
    for c in consents:
        consent_by_inst.setdefault(c.institution_id, c.status)

    items = [
        {
            "id": a.id,
            "institution_id": a.institution_id,
            "bank_name": a.institution.name if a.institution else "Bank",
            "short_code": a.institution.short_code if a.institution else "BNK",
            "logo_color": a.institution.logo_color if a.institution else "#0f172a",
            "nickname": a.nickname,
            "masked_account_number": a.masked_account_number,
            "account_type": a.account_type,
            "ifsc_code": a.ifsc_code,
            "opening_balance": round(float(a.opening_balance), 2),
            "current_balance": round(float(a.current_balance), 2),
            "currency": a.currency,
            "is_active": a.is_active,
            "is_simulated": a.is_simulated,
            "consent_status": consent_by_inst.get(a.institution_id, "ACTIVE"),
            "transaction_count": db.query(Transaction).filter(Transaction.bank_account_id == a.id).count(),
            "last_synced_at": a.last_synced_at,
        }
        for a in accounts
    ]
    return {"accounts": items, "total_balance": round(sum(i["current_balance"] for i in items), 2)}


@router.post("/{account_id}/sync")
def sync_account(account_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    acct = db.query(BankAccount).filter(BankAccount.id == account_id, BankAccount.user_id == current_user.id).first()
    if not acct:
        raise HTTPException(status_code=404, detail="Bank account not found.")
    active = db.query(AccountConsent).filter(AccountConsent.user_id == current_user.id, AccountConsent.institution_id == acct.institution_id, AccountConsent.status == "ACTIVE").first()
    if not active:
        raise HTTPException(status_code=403, detail="Cannot sync because Account Aggregator consent is not ACTIVE.")
    acct.last_synced_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": "synced", "last_synced_at": acct.last_synced_at}


@router.delete("/{account_id}")
def disconnect_account(account_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    acct = db.query(BankAccount).filter(BankAccount.id == account_id, BankAccount.user_id == current_user.id).first()
    if not acct:
        raise HTTPException(status_code=404, detail="Bank account not found.")
    db.delete(acct)
    db.commit()
    return {"status": "disconnected", "account_id": account_id}
