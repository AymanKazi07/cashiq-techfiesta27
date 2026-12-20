import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import get_db, get_current_user
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    normalize_mobile,
    generate_otp_code,
    hash_sensitive_identifier,
)
from app.database.seed import seed_demo_user
from app.integrations.email_otp_adapter import EmailOTPAdapter
from app.integrations.google_auth_adapter import GoogleAuthAdapter
from app.models.entities import EmailOTPVerification, Notification, User, UserPreference, UserProfile
from app.schemas.schemas import (
    ForgotPasswordRequest,
    GoogleAuthRequest,
    LoginRequest,
    RegisterRequest,
    SendOTPRequest,
    TokenResponse,
    UserOut,
    VerifyOTPRequest,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
settings = get_settings()


@router.get("/config")
def auth_config():
    return {
        "google_oauth_configured": GoogleAuthAdapter.is_configured(),
        "google_client_id": settings.GOOGLE_CLIENT_ID or None,
        "smtp_otp_configured": EmailOTPAdapter.is_smtp_configured(),
        "demo_mode": settings.is_demo_mode,
    }


@router.post("/send-otp")
def send_signup_otp(payload: SendOTPRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    otp = generate_otp_code(6)
    otp_hash = hash_sensitive_identifier(f"{email}:{otp}")
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

    db.add(EmailOTPVerification(
        email=email,
        otp_hash=otp_hash,
        purpose="signup",
        expires_at=expires_at,
        is_used=False,
    ))
    db.commit()

    delivery = EmailOTPAdapter.send_otp(email, otp)
    return {
        "status": "sent",
        "email": email,
        "expires_in_minutes": 10,
        **delivery,
    }


@router.post("/verify-otp")
def verify_signup_otp(payload: VerifyOTPRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    otp_hash = hash_sensitive_identifier(f"{email}:{payload.otp_code.strip()}")
    now = datetime.now(timezone.utc)
    record = (
        db.query(EmailOTPVerification)
        .filter(
            EmailOTPVerification.email == email,
            EmailOTPVerification.otp_hash == otp_hash,
            EmailOTPVerification.is_used == False,
        )
        .order_by(EmailOTPVerification.created_at.desc())
        .first()
    )
    if not record:
        raise HTTPException(status_code=400, detail="Invalid verification OTP.")
    exp = record.expires_at if record.expires_at.tzinfo else record.expires_at.replace(tzinfo=timezone.utc)
    if exp < now:
        raise HTTPException(status_code=400, detail="Verification OTP has expired. Please request a new code.")
    return {"verified": True, "email": email}


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")

    email = payload.email.lower().strip()
    mob_norm = normalize_mobile(payload.mobile_number)
    if len(mob_norm) < 10:
        raise HTTPException(status_code=400, detail="Please enter a valid 10-digit mobile number.")

    if db.query(User).filter(or_(User.email == email, User.mobile_normalized == mob_norm)).first():
        raise HTTPException(status_code=409, detail="An account with this email or mobile number already exists.")

    email_verified = False
    if payload.otp_code:
        otp_hash = hash_sensitive_identifier(f"{email}:{payload.otp_code.strip()}")
        otp_rec = (
            db.query(EmailOTPVerification)
            .filter(
                EmailOTPVerification.email == email,
                EmailOTPVerification.otp_hash == otp_hash,
                EmailOTPVerification.is_used == False,
            )
            .order_by(EmailOTPVerification.created_at.desc())
            .first()
        )
        if not otp_rec:
            raise HTTPException(status_code=400, detail="Invalid Email OTP code. Please verify and try again.")
        exp = otp_rec.expires_at if otp_rec.expires_at.tzinfo else otp_rec.expires_at.replace(tzinfo=timezone.utc)
        if exp < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Email OTP has expired. Request a new code.")
        otp_rec.is_used = True
        email_verified = True

    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        mobile_number=payload.mobile_number.strip(),
        mobile_normalized=mob_norm,
        password_hash=hash_password(payload.password),
        auth_provider="local",
        email_verified=email_verified,
        is_active=True,
        is_demo_user=False,
        onboarding_completed=False,
    )
    db.add(user)
    db.flush()

    db.add(UserProfile(user_id=user.id))
    db.add(UserPreference(user_id=user.id))
    db.add(Notification(
        user_id=user.id,
        title="Welcome to CashIQ",
        message="Complete PAN verification and link your bank accounts via Account Aggregator to unlock personalized insights.",
        severity="info",
        category="onboarding",
    ))
    db.commit()
    db.refresh(user)

    token = create_access_token(str(user.id))
    return TokenResponse(access_token=token, user=UserOut.model_validate(user), demo_mode=settings.is_demo_mode)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    ident = payload.identifier.strip()
    if "@" in ident:
        user = db.query(User).filter(User.email == ident.lower()).first()
    else:
        mob = normalize_mobile(ident)
        user = db.query(User).filter(or_(User.mobile_normalized == mob, User.mobile_number == ident)).first()

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email/mobile number or password.")

    token = create_access_token(str(user.id))
    return TokenResponse(access_token=token, user=UserOut.model_validate(user), demo_mode=settings.is_demo_mode)


@router.post("/google", response_model=TokenResponse)
def google_sign_in(payload: GoogleAuthRequest, db: Session = Depends(get_db)):
    try:
        g_info = GoogleAuthAdapter.verify_id_token(
            id_token_str=payload.id_token,
            demo_email=payload.demo_email,
            demo_name=payload.demo_name,
        )
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f"Google authentication failed: {str(exc)}")

    user = db.query(User).filter(or_(User.google_sub == g_info["sub"], User.email == g_info["email"])).first()
    if not user:
        user = User(
            full_name=g_info["full_name"],
            email=g_info["email"],
            mobile_number="Not set",
            mobile_normalized=None,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            auth_provider="google",
            google_sub=g_info["sub"],
            email_verified=True,
            is_active=True,
            is_demo_user=bool(g_info.get("is_simulated", False)),
            onboarding_completed=False,
        )
        db.add(user)
        db.flush()
        db.add(UserProfile(user_id=user.id))
        db.add(UserPreference(user_id=user.id))
        db.add(Notification(
            user_id=user.id,
            title="Signed in with Google",
            message="Complete PAN verification and link your bank accounts to start using CashIQ.",
            severity="info",
            category="onboarding",
        ))
        db.commit()
        db.refresh(user)
    else:
        if not user.google_sub:
            user.google_sub = g_info["sub"]
            user.email_verified = True
            db.commit()

    token = create_access_token(str(user.id))
    return TokenResponse(access_token=token, user=UserOut.model_validate(user), demo_mode=settings.is_demo_mode)


@router.post("/demo-login", response_model=TokenResponse)
def demo_login(db: Session = Depends(get_db)):
    user = seed_demo_user(db)
    token = create_access_token(str(user.id))
    return TokenResponse(access_token=token, user=UserOut.model_validate(user), demo_mode=True)


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    return {
        "status": "ok",
        "message": f"If an account exists for {payload.email}, password reset instructions have been queued (simulated in demo mode).",
    }


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)
