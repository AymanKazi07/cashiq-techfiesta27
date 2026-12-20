import math
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.models.entities import BankAccount, CategoryCorrectionRule, Transaction, TransactionCategory, User
from app.schemas.schemas import CategoryUpdateRequest

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])


@router.get("")
def list_transactions(
    search: Optional[str] = None,
    bank_account_id: Optional[int] = None,
    category: Optional[str] = None,
    txn_type: Optional[str] = None,
    include_transfers: bool = True,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    sort_by: str = Query(default="date", pattern="^(date|amount)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=5, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Transaction).filter(Transaction.user_id == current_user.id)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(Transaction.merchant.ilike(term), Transaction.description.ilike(term)))
    if bank_account_id:
        q = q.filter(Transaction.bank_account_id == bank_account_id)
    if category:
        q = q.filter(Transaction.category == category)
    if txn_type and txn_type.upper() in ("CREDIT", "DEBIT"):
        q = q.filter(Transaction.txn_type == txn_type.upper())
    if not include_transfers:
        q = q.filter(Transaction.is_transfer == False)
    if date_from:
        q = q.filter(Transaction.txn_date >= date_from)
    if date_to:
        q = q.filter(Transaction.txn_date <= date_to)

    total = q.count()
    order_fn = asc if sort_order == "asc" else desc
    if sort_by == "amount":
        rows = (
            q.order_by(order_fn(Transaction.amount), desc(Transaction.txn_date), desc(Transaction.id))
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
    else:
        rows = (
            q.order_by(order_fn(Transaction.txn_date), order_fn(Transaction.id))
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

    accounts_map = {
        a.id: (a.institution.name if a.institution else a.nickname, a.masked_account_number)
        for a in db.query(BankAccount).filter(BankAccount.user_id == current_user.id).all()
    }

    items = [
        {
            "id": t.id,
            "bank_account_id": t.bank_account_id,
            "bank_name": accounts_map.get(t.bank_account_id, ("Bank Account", "XXXX"))[0],
            "account_masked": accounts_map.get(t.bank_account_id, ("Bank Account", "XXXX"))[1],
            "external_txn_id": t.external_txn_id,
            "txn_date": t.txn_date,
            "description": t.description,
            "merchant": t.merchant,
            "amount": round(float(t.amount), 2),
            "txn_type": t.txn_type,
            "category": t.category,
            "is_transfer": bool(t.is_transfer),
            "is_manual_category": bool(t.is_manual_category),
            "payment_method": t.payment_method,
            "balance_after": round(float(t.balance_after), 2),
            "notes": t.notes,
        }
        for t in rows
    ]
    return {"items": items, "total": total, "page": page, "page_size": page_size, "total_pages": max(1, math.ceil(total / page_size))}


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    cats = db.query(TransactionCategory).order_by(TransactionCategory.name.asc()).all()
    return {"categories": [{"name": c.name, "type": c.category_type, "color": c.color} for c in cats]}


@router.patch("/{txn_id}/category")
def update_transaction_category(txn_id: int, payload: CategoryUpdateRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    txn = db.query(Transaction).filter(Transaction.id == txn_id, Transaction.user_id == current_user.id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found.")

    new_cat = payload.category.strip()
    is_transfer = new_cat == "Transfers"
    txn.category = new_cat
    txn.is_transfer = is_transfer
    txn.is_manual_category = True

    rule = db.query(CategoryCorrectionRule).filter(CategoryCorrectionRule.user_id == current_user.id, CategoryCorrectionRule.merchant_pattern == txn.merchant.lower()).first()
    if rule:
        rule.category = new_cat
    else:
        db.add(CategoryCorrectionRule(user_id=current_user.id, merchant_pattern=txn.merchant.lower(), category=new_cat))

    updated_count = 1
    if payload.apply_to_similar:
        for s in db.query(Transaction).filter(Transaction.user_id == current_user.id, Transaction.merchant == txn.merchant, Transaction.id != txn.id).all():
            s.category = new_cat
            s.is_transfer = is_transfer
            s.is_manual_category = True
            updated_count += 1
    db.commit()
    return {"status": "updated", "category": new_cat, "updated_transactions": updated_count}
