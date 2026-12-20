import io
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.models.entities import (
    BankAccount, BankInstitution, CategoryCorrectionRule, Notification, Transaction, User
)
from app.services.statement_parser import parse_bank_statement_file

router = APIRouter(prefix="/api/statements", tags=["Bank Statement Upload & Analysis"])


@router.post("/upload")
async def upload_bank_statement(
    file: UploadFile = File(...),
    bank_institution_id: Optional[int] = Form(default=None),
    account_nickname: str = Form(default=""),
    replace_existing_data: bool = Form(default=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file selected.")

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(contents) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File size exceeds 15 MB limit.")

    rules_rows = db.query(CategoryCorrectionRule).filter(CategoryCorrectionRule.user_id == current_user.id).all()
    user_rules = {r.merchant_pattern: r.category for r in rules_rows}

    try:
        parsed = parse_bank_statement_file(file.filename, contents, user_rules=user_rules)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse bank statement: {str(exc)}")

    if replace_existing_data:
        db.query(Transaction).filter(Transaction.user_id == current_user.id).delete()
        db.query(BankAccount).filter(BankAccount.user_id == current_user.id).delete()
        db.flush()

    selected_inst = None
    if bank_institution_id:
        selected_inst = db.query(BankInstitution).filter(BankInstitution.id == bank_institution_id).first()

    if selected_inst:
        inst = selected_inst
        bank_name = inst.name
        short_code = inst.short_code
    else:
        bank_name = parsed["bank_name"]
        short_code = parsed["short_code"]
        fip_id = f"STMT-{short_code}"
        inst = db.query(BankInstitution).filter(BankInstitution.fip_id == fip_id).first()
        if not inst:
            inst = BankInstitution(
                fip_id=fip_id,
                name=bank_name,
                short_code=short_code,
                logo_color="#0f766e",
                aa_supported=False,
                is_simulated=False,
                supported_fi_types=["STATEMENT_UPLOAD"],
            )
            db.add(inst)
            db.flush()

    nickname = account_nickname.strip() or f"{bank_name} Statement"
    acct = BankAccount(
        user_id=current_user.id,
        institution_id=inst.id,
        external_account_ref=f"STMT-{uuid.uuid4().hex[:8].upper()}",
        nickname=nickname,
        masked_account_number=f"STMT •••• {uuid.uuid4().hex[:4].upper()}",
        account_type="Bank Statement",
        ifsc_code=None,
        opening_balance=parsed["opening_balance"],
        current_balance=parsed["closing_balance"],
        currency="INR",
        is_active=True,
        is_simulated=False,
        last_synced_at=datetime.now(timezone.utc),
    )
    db.add(acct)
    db.flush()

    for idx, t in enumerate(parsed["transactions"]):
        db.add(Transaction(
            user_id=current_user.id,
            bank_account_id=acct.id,
            external_txn_id=f"U{current_user.id}-STMT-{t['txn_date'].strftime('%Y%m%d')}-{idx:04d}-{uuid.uuid4().hex[:5].upper()}",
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

    current_user.onboarding_completed = True
    db.add(Notification(
        user_id=current_user.id,
        title=f"{bank_name} Statement Analyzed",
        message=f"Imported {parsed['summary']['total_transactions']} transactions from {file.filename} ({parsed['summary']['date_from']} to {parsed['summary']['date_to']}).",
        severity="success",
        category="statement",
    ))
    db.commit()

    return {
        "status": "imported",
        "filename": file.filename,
        "account": {
            "id": acct.id,
            "bank_name": bank_name,
            "nickname": nickname,
            "opening_balance": parsed["opening_balance"],
            "closing_balance": parsed["closing_balance"],
        },
        "summary": parsed["summary"],
        "preview": parsed["transactions"][:10],
    }


@router.get("/sample-csv")
def download_sample_statement_csv():
    sample = (
        "Date,Narration,Withdrawal Amt.,Deposit Amt.,Closing Balance\n"
        "01/10/2026,NEFT CR - TECHCORP INDIA PVT LTD SALARY OCT 2026,,104000.00,248500.00\n"
        "03/10/2026,NEFT DR - HOUSE RENT BANER PUNE LANDLORD,22000.00,,226500.00\n"
        "05/10/2026,ACH DEBIT - HDFC HOME LOAN EMI,14500.00,,212000.00\n"
        "07/10/2026,UPI/DR/628191/MSEDCL ELECTRICITY BILL,2480.00,,209520.00\n"
        "10/10/2026,SIP DEBIT - ZERODHA COIN NIFTY 50 INDEX FUND,12000.00,,197520.00\n"
        "12/10/2026,UPI/DR/628455/DMART SUPERMARKET GROCERIES,4650.00,,192870.00\n"
        "15/10/2026,AUTO DEBIT - NETFLIX INDIA SUBSCRIPTION,649.00,,192221.00\n"
        "18/10/2026,UPI/DR/629012/SWIGGY FOOD DELIVERY,890.00,,191331.00\n"
        "01/11/2026,NEFT CR - TECHCORP INDIA PVT LTD SALARY NOV 2026,,104000.00,295331.00\n"
        "03/11/2026,NEFT DR - HOUSE RENT BANER PUNE LANDLORD,22000.00,,273331.00\n"
        "05/11/2026,ACH DEBIT - HDFC HOME LOAN EMI,14500.00,,258831.00\n"
        "10/11/2026,SIP DEBIT - ZERODHA COIN NIFTY 50 INDEX FUND,12000.00,,246831.00\n"
        "14/11/2026,UPI/DR/631102/BIGBASKET GROCERIES,3120.00,,243711.00\n"
        "15/11/2026,AUTO DEBIT - NETFLIX INDIA SUBSCRIPTION,649.00,,243062.00\n"
        "20/11/2026,CARD - CROMA ELECTRONICS PURCHASE,11490.00,,231572.00\n"
        "01/12/2026,NEFT CR - TECHCORP INDIA PVT LTD SALARY DEC 2026,,104000.00,335572.00\n"
        "03/12/2026,NEFT DR - HOUSE RENT BANER PUNE LANDLORD,22000.00,,313572.00\n"
        "05/12/2026,ACH DEBIT - HDFC HOME LOAN EMI,14500.00,,299072.00\n"
        "10/12/2026,SIP DEBIT - ZERODHA COIN NIFTY 50 INDEX FUND,12000.00,,287072.00\n"
        "15/12/2026,AUTO DEBIT - NETFLIX INDIA SUBSCRIPTION,649.00,,286423.00\n"
        "17/12/2026,UPI/DR/640921/ZOMATO DINING OUT,2450.00,,283973.00\n"
    )
    return StreamingResponse(
        io.BytesIO(sample.encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=sample_hdfc_bank_statement.csv"},
    )
