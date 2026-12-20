from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


class SendOTPRequest(BaseModel):
    email: EmailStr


class VerifyOTPRequest(BaseModel):
    email: EmailStr
    otp_code: str = Field(..., min_length=6, max_length=6)


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    mobile_number: str = Field(..., min_length=10, max_length=15)
    password: str = Field(..., min_length=6, max_length=100)
    confirm_password: str = Field(..., min_length=6, max_length=100)
    otp_code: Optional[str] = Field(default=None, min_length=6, max_length=6)


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=255)  # Email OR Mobile Number
    password: str


class GoogleAuthRequest(BaseModel):
    id_token: Optional[str] = None
    # Used only in clearly-labeled demo mode when GOOGLE_CLIENT_ID is not configured
    demo_email: Optional[EmailStr] = None
    demo_name: Optional[str] = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    mobile_number: str
    auth_provider: str = "local"
    email_verified: bool = False
    is_demo_user: bool
    onboarding_completed: bool
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    demo_mode: bool = True


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    mobile_number: Optional[str] = None
    occupation: Optional[str] = None
    city: Optional[str] = None
    monthly_savings_goal: Optional[float] = None
    monthly_budget_limit: Optional[float] = None
    risk_profile: Optional[str] = None


class PreferencesUpdateRequest(BaseModel):
    theme: Optional[str] = None
    email_alerts: Optional[bool] = None
    budget_alerts: Optional[bool] = None
    recurring_alerts: Optional[bool] = None
    weekly_digest: Optional[bool] = None
    data_retention_days: Optional[int] = None


class PANVerifyRequest(BaseModel):
    pan_number: str = Field(..., min_length=10, max_length=10)
    consent_given: bool


class PANRecordOut(BaseModel):
    id: int
    pan_masked: str
    holder_name: Optional[str]
    status: str
    provider: str
    is_simulated: bool
    reference_id: Optional[str]
    failure_reason: Optional[str]
    verified_at: Optional[datetime]
    disclaimer: str = "Simulated PAN verification for demo mode unless authorized provider credentials are configured."

    class Config:
        from_attributes = True


class ConsentCreateRequest(BaseModel):
    institution_ids: List[int] = Field(..., min_length=1)
    fi_types: List[str] = ["DEPOSIT"]
    purpose: str = "Personal Financial Management, Spending Analytics & Cash-Flow Forecasting"
    duration_months: int = Field(default=6, ge=1, le=24)
    frequency: str = "Daily"


class ConsentApproveRequest(BaseModel):
    otp_code: str = Field(..., min_length=4, max_length=6)


class CategoryUpdateRequest(BaseModel):
    category: str = Field(..., min_length=2, max_length=80)
    apply_to_similar: bool = True


class WhatIfRequest(BaseModel):
    one_time_purchase: float = Field(default=0.0, ge=0.0)
    monthly_income_change: float = Field(default=0.0)
    income_change_percent: float = Field(default=0.0, ge=-100.0, le=200.0)
    additional_monthly_expense: float = Field(default=0.0, ge=0.0)
    additional_monthly_savings: float = Field(default=0.0, ge=0.0)
    new_monthly_emi: float = Field(default=0.0, ge=0.0)
    duration_months: int = Field(default=6, ge=1, le=36)
    scenario_name: str = "Custom Scenario"


class CopilotMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[int] = None
