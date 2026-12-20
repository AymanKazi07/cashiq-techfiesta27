from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.security import hash_password, mask_pan, hash_sensitive_identifier, normalize_mobile
from app.models.entities import (
    AccountConsent, BankAccount, BankInstitution, Notification,
    PANVerificationRecord, Transaction, TransactionCategory, User, UserPreference, UserProfile,
)
from app.integrations.aa_adapter import DEMO_INSTITUTIONS, AccountAggregatorAdapter
from app.analytics.categorizer import STANDARD_CATEGORIES


def seed_reference_data(db: Session) -> None:
    for name, ctype, color, is_disc in STANDARD_CATEGORIES:
        if not db.query(TransactionCategory).filter(TransactionCategory.name == name).first():
            db.add(TransactionCategory(name=name, category_type=ctype, color=color, is_discretionary=is_disc))
    for inst in DEMO_INSTITUTIONS:
        if not db.query(BankInstitution).filter(BankInstitution.fip_id == inst["fip_id"]).first():
            db.add(BankInstitution(
                fip_id=inst["fip_id"],
                name=inst["name"],
                short_code=inst["short_code"],
                logo_color=inst["logo_color"],
                aa_supported=inst["aa_supported"],
                is_simulated=inst["is_simulated"],
                supported_fi_types=inst["supported_fi_types"],
            ))
    db.commit()


def seed_demo_user(db: Session) -> User:
    seed_reference_data(db)
    demo_email = "demo@cashiq.in"
    existing = db.query(User).filter(User.email == demo_email).first()
    if existing:
        return existing

    user = User(
        full_name="Aarav Sharma",
        email=demo_email,
        mobile_number="+91 9876543210",
        mobile_normalized=normalize_mobile("+91 9876543210"),
        password_hash=hash_password("Demo@1234"),
        auth_provider="local",
        email_verified=True,
        is_active=True,
        is_demo_user=True,
        onboarding_completed=True,
    )
    db.add(user)
    db.flush()

    db.add(UserProfile(user_id=user.id, occupation="Software Engineer", city="Pune, Maharashtra", monthly_savings_goal=30000.0, monthly_budget_limit=68000.0, risk_profile="Moderate"))
    db.add(UserPreference(user_id=user.id, theme="light"))

    demo_pan = "ABCDE1234F"
    db.add(PANVerificationRecord(
        user_id=user.id,
        pan_masked=mask_pan(demo_pan),
        pan_hash=hash_sensitive_identifier(demo_pan),
        holder_name="AARAV SHARMA",
        consent_given=True,
        status="verified",
        provider="demo_simulated",
        is_simulated=True,
        reference_id="DEMO-PAN-SEED0001",
        verified_at=datetime.now(timezone.utc) - timedelta(days=15),
    ))

    today = date.today()
    for fip_id in ["HDFC-FIP", "SBI-FIP", "ICICI-FIP"]:
        inst_db = db.query(BankInstitution).filter(BankInstitution.fip_id == fip_id).first()
        inst_meta = next(i for i in DEMO_INSTITUTIONS if i["fip_id"] == fip_id)
        acct_meta = inst_meta["sample_accounts"][0]

        db.add(AccountConsent(
            user_id=user.id,
            institution_id=inst_db.id,
            consent_handle=AccountAggregatorAdapter.create_consent_handle(fip_id),
            fi_types=["DEPOSIT"],
            purpose="Personal Financial Management, Spending Analytics & Cash-Flow Forecasting",
            data_range_from=today - timedelta(days=180),
            data_range_to=today + timedelta(days=180),
            frequency="Daily",
            valid_until=datetime.now(timezone.utc) + timedelta(days=180),
            status="ACTIVE",
            provider="demo_aa",
            is_simulated=True,
            approved_at=datetime.now(timezone.utc) - timedelta(days=15),
        ))

        txns_data, final_balance = AccountAggregatorAdapter.generate_synthetic_transactions_for_account(
            fip_id=fip_id, opening_balance=acct_meta["opening_balance"], months=6, reference_date=today
        )
        acct = BankAccount(
            user_id=user.id,
            institution_id=inst_db.id,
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
        db.add(acct)
        db.flush()

        for t in txns_data:
            db.add(Transaction(
                user_id=user.id,
                bank_account_id=acct.id,
                external_txn_id=t["external_txn_id"],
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

    db.add(Notification(user_id=user.id, title="Demo Mode Active", message="Viewing simulated Account Aggregator data across HDFC Bank, SBI, and ICICI Bank (6 months reconciled).", severity="info", category="system"))
    db.add(Notification(user_id=user.id, title="Upcoming EMI Detected", message="HDFC Bank Loan EMI of ₹14,500 is scheduled on the 5th of next month.", severity="warning", category="recurring"))
    db.commit()
    db.refresh(user)
    return user
