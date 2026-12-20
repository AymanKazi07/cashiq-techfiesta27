import smtplib
from email.message import EmailMessage
from typing import Dict, Any

from app.core.config import get_settings

settings = get_settings()


class EmailOTPAdapter:
    """
    Sends 6-digit verification OTPs via configured SMTP server.
    When SMTP credentials are not configured, runs in clearly-labeled demo mode
    and returns the OTP in the API payload so judges/developers can test signup end-to-end.
    """

    @staticmethod
    def is_smtp_configured() -> bool:
        return bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD)

    @staticmethod
    def send_otp(to_email: str, otp_code: str) -> Dict[str, Any]:
        if EmailOTPAdapter.is_smtp_configured():
            try:
                msg = EmailMessage()
                msg["Subject"] = f"CashIQ Verification Code: {otp_code}"
                msg["From"] = settings.SMTP_FROM_EMAIL
                msg["To"] = to_email
                msg.set_content(
                    f"Your CashIQ email verification code is {otp_code}.\n\n"
                    "This code expires in 10 minutes. Do not share it with anyone."
                )
                with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                    server.starttls()
                    server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                    server.send_message(msg)
                return {
                    "delivery_mode": "smtp",
                    "is_simulated": False,
                    "message": f"A 6-digit verification OTP has been sent to {to_email}.",
                    "demo_otp": None,
                }
            except Exception as exc:
                return {
                    "delivery_mode": "demo_fallback",
                    "is_simulated": True,
                    "message": f"SMTP delivery failed ({exc}); falling back to demo OTP.",
                    "demo_otp": otp_code,
                }

        return {
            "delivery_mode": "demo_simulated",
            "is_simulated": True,
            "message": f"DEMO MODE: SMTP not configured. Use OTP {otp_code} to verify {to_email}.",
            "demo_otp": otp_code,
        }
