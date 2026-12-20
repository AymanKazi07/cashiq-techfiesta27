from datetime import datetime, timezone
from sqlalchemy import (
    Boolean, Column, Date, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text
)
from sqlalchemy.orm import relationship

from app.database.base import Base


def utcnow():
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    mobile_number = Column(String(20), nullable=False)
    mobile_normalized = Column(String(20), index=True, nullable=True)
    password_hash = Column(String(255), nullable=False)
    auth_provider = Column(String(32), default="local", nullable=False)  # local | google
    google_sub = Column(String(128), unique=True, nullable=True, index=True)
    email_verified = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_demo_user = Column(Boolean, default=False, nullable=False)
    onboarding_completed = Column(Boolean, default=False, nullable=False)

    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    preferences = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
    pan_records = relationship("PANVerificationRecord", back_populates="user", cascade="all, delete-orphan")
    bank_accounts = relationship("BankAccount", back_populates="user", cascade="all, delete-orphan")
    consents = relationship("AccountConsent", back_populates="user", cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="user", cascade="all, delete-orphan")
    recurring_payments = relationship("RecurringPayment", back_populates="user", cascade="all, delete-orphan")
    health_scores = relationship("FinancialHealthScore", back_populates="user", cascade="all, delete-orphan")
    forecasts = relationship("CashFlowForecast", back_populates="user", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="user", cascade="all, delete-orphan")
    chat_sessions = relationship("AIChatSession", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class EmailOTPVerification(Base, TimestampMixin):
    __tablename__ = "email_otp_verifications"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), index=True, nullable=False)
    otp_hash = Column(String(128), nullable=False)
    purpose = Column(String(32), default="signup", nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    is_used = Column(Boolean, default=False, nullable=False)


class UserProfile(Base, TimestampMixin):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    occupation = Column(String(120), default="Salaried Professional")
    city = Column(String(100), default="Pune")
    monthly_savings_goal = Column(Float, default=25000.0)
    monthly_budget_limit = Column(Float, default=65000.0)
    risk_profile = Column(String(32), default="Moderate")
    currency = Column(String(10), default="INR")
    locale = Column(String(20), default="en-IN")
    user = relationship("User", back_populates="profile")


class UserPreference(Base, TimestampMixin):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    theme = Column(String(20), default="light")
    email_alerts = Column(Boolean, default=True)
    budget_alerts = Column(Boolean, default=True)
    recurring_alerts = Column(Boolean, default=True)
    weekly_digest = Column(Boolean, default=True)
    data_retention_days = Column(Integer, default=365)
    user = relationship("User", back_populates="preferences")


class PANVerificationRecord(Base, TimestampMixin):
    __tablename__ = "pan_verification_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    pan_masked = Column(String(20), nullable=False)
    pan_hash = Column(String(128), nullable=False, index=True)
    holder_name = Column(String(150), nullable=True)
    consent_given = Column(Boolean, default=False, nullable=False)
    status = Column(String(32), default="pending", nullable=False)
    provider = Column(String(64), default="demo_simulated", nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    reference_id = Column(String(100), nullable=True)
    failure_reason = Column(String(255), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    user = relationship("User", back_populates="pan_records")


class BankInstitution(Base, TimestampMixin):
    __tablename__ = "bank_institutions"

    id = Column(Integer, primary_key=True, index=True)
    fip_id = Column(String(80), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False)
    short_code = Column(String(20), nullable=False)
    logo_color = Column(String(20), default="#0f172a")
    aa_supported = Column(Boolean, default=True, nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    supported_fi_types = Column(JSON, default=lambda: ["DEPOSIT"])
    accounts = relationship("BankAccount", back_populates="institution")


class BankAccount(Base, TimestampMixin):
    __tablename__ = "bank_accounts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    institution_id = Column(Integer, ForeignKey("bank_institutions.id"), nullable=False)
    external_account_ref = Column(String(120), nullable=False, index=True)
    nickname = Column(String(120), nullable=False)
    masked_account_number = Column(String(40), nullable=False)
    account_type = Column(String(40), default="Savings")
    ifsc_code = Column(String(20), nullable=True)
    opening_balance = Column(Float, default=0.0, nullable=False)
    current_balance = Column(Float, default=0.0, nullable=False)
    currency = Column(String(10), default="INR", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    last_synced_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="bank_accounts")
    institution = relationship("BankInstitution", back_populates="accounts")
    transactions = relationship("Transaction", back_populates="bank_account", cascade="all, delete-orphan")


class AccountConsent(Base, TimestampMixin):
    __tablename__ = "account_consents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    institution_id = Column(Integer, ForeignKey("bank_institutions.id"), nullable=False)
    consent_handle = Column(String(120), unique=True, nullable=False, index=True)
    fi_types = Column(JSON, default=lambda: ["DEPOSIT"])
    purpose = Column(String(255), default="Personal Financial Management & Cash-Flow Analytics")
    data_range_from = Column(Date, nullable=False)
    data_range_to = Column(Date, nullable=False)
    frequency = Column(String(50), default="Daily")
    valid_until = Column(DateTime(timezone=True), nullable=False)
    status = Column(String(32), default="PENDING", nullable=False)
    provider = Column(String(64), default="demo_aa", nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="consents")
    institution = relationship("BankInstitution")


class TransactionCategory(Base, TimestampMixin):
    __tablename__ = "transaction_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, nullable=False, index=True)
    category_type = Column(String(20), nullable=False)
    color = Column(String(20), default="#0d9488")
    icon = Column(String(40), default="tag")
    is_discretionary = Column(Boolean, default=True)


class Transaction(Base, TimestampMixin):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    bank_account_id = Column(Integer, ForeignKey("bank_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    external_txn_id = Column(String(100), unique=True, nullable=False, index=True)
    txn_date = Column(Date, nullable=False, index=True)
    description = Column(String(300), nullable=False)
    merchant = Column(String(150), nullable=False, index=True)
    amount = Column(Float, nullable=False)
    txn_type = Column(String(16), nullable=False, index=True)
    category = Column(String(80), nullable=False, index=True)
    is_transfer = Column(Boolean, default=False, nullable=False, index=True)
    is_manual_category = Column(Boolean, default=False, nullable=False)
    payment_method = Column(String(50), default="UPI")
    balance_after = Column(Float, nullable=False)
    notes = Column(String(300), nullable=True)

    user = relationship("User", back_populates="transactions")
    bank_account = relationship("BankAccount", back_populates="transactions")

    __table_args__ = (
        Index("ix_transactions_user_date", "user_id", "txn_date"),
        Index("ix_transactions_user_category", "user_id", "category"),
    )


class CategoryCorrectionRule(Base, TimestampMixin):
    __tablename__ = "category_correction_rules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    merchant_pattern = Column(String(150), nullable=False, index=True)
    category = Column(String(80), nullable=False)


class RecurringPayment(Base, TimestampMixin):
    __tablename__ = "recurring_payments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    merchant = Column(String(150), nullable=False)
    category = Column(String(80), nullable=False)
    payment_kind = Column(String(40), default="Subscription")
    average_amount = Column(Float, nullable=False)
    frequency = Column(String(32), default="Monthly")
    last_payment_date = Column(Date, nullable=False)
    next_estimated_date = Column(Date, nullable=False)
    occurrences = Column(Integer, default=1)
    confidence = Column(Float, default=0.85)
    is_confirmed_obligation = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    user = relationship("User", back_populates="recurring_payments")


class FinancialHealthScore(Base, TimestampMixin):
    __tablename__ = "financial_health_scores"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    overall_score = Column(Integer, nullable=False)
    score_category = Column(String(40), nullable=False)
    factors_json = Column(JSON, nullable=False)
    strengths_json = Column(JSON, nullable=False)
    improvements_json = Column(JSON, nullable=False)
    recommendations_json = Column(JSON, nullable=False)
    data_sufficiency = Column(String(32), default="sufficient")
    calculated_at = Column(DateTime(timezone=True), default=utcnow)
    user = relationship("User", back_populates="health_scores")


class CashFlowForecast(Base, TimestampMixin):
    __tablename__ = "cash_flow_forecasts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    horizon_days = Column(Integer, nullable=False)
    projected_income = Column(Float, nullable=False)
    projected_expenses = Column(Float, nullable=False)
    projected_net_cashflow = Column(Float, nullable=False)
    projected_ending_balance = Column(Float, nullable=False)
    lower_bound_balance = Column(Float, nullable=False)
    upper_bound_balance = Column(Float, nullable=False)
    model_used = Column(String(80), default="Pandas/NumPy Recurring + Ridge Trend")
    generated_at = Column(DateTime(timezone=True), default=utcnow)
    user = relationship("User", back_populates="forecasts")


class Recommendation(Base, TimestampMixin):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(60), nullable=False)
    priority = Column(String(20), default="medium")
    reason = Column(Text, nullable=False)
    supporting_data = Column(JSON, nullable=False)
    potential_impact = Column(String(200), nullable=False)
    suggested_action = Column(Text, nullable=False)
    is_dismissed = Column(Boolean, default=False)
    user = relationship("User", back_populates="recommendations")


class AIChatSession(Base, TimestampMixin):
    __tablename__ = "ai_chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), default="CashIQ Copilot Session")
    user = relationship("User", back_populates="chat_sessions")
    messages = relationship("AIChatMessage", back_populates="session", cascade="all, delete-orphan")


class AIChatMessage(Base, TimestampMixin):
    __tablename__ = "ai_chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("ai_chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    tools_used = Column(JSON, default=list)
    supporting_metrics = Column(JSON, nullable=True)
    session = relationship("AIChatSession", back_populates="messages")


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(20), default="info")
    category = Column(String(40), default="general")
    is_read = Column(Boolean, default=False, nullable=False)
    user = relationship("User", back_populates="notifications")
