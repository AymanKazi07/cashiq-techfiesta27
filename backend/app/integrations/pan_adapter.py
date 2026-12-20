import uuid
from datetime import datetime, timezone
from typing import Dict, Any
import httpx

from app.core.config import get_settings
from app.core.security import validate_pan_format, mask_pan, hash_sensitive_identifier

settings = get_settings()


class PANVerificationAdapter:
    @staticmethod
    def verify_pan(pan_number: str, user_full_name: str, consent_given: bool) -> Dict[str, Any]:
        cleaned = (pan_number or "").strip().upper()
        if not consent_given:
            return {
                "status": "failed",
                "pan_masked": mask_pan(cleaned),
                "pan_hash": hash_sensitive_identifier(cleaned),
                "holder_name": None,
                "provider": "validation",
                "is_simulated": True,
                "reference_id": None,
                "failure_reason": "Explicit user consent is required before PAN verification.",
                "verified_at": None,
            }

        if not validate_pan_format(cleaned):
            return {
                "status": "failed",
                "pan_masked": mask_pan(cleaned),
                "pan_hash": hash_sensitive_identifier(cleaned),
                "holder_name": None,
                "provider": "validation",
                "is_simulated": True,
                "reference_id": None,
                "failure_reason": "Invalid PAN format. Expected 10-character format: AAAAA9999A.",
                "verified_at": None,
            }

        if (
            settings.PAN_PROVIDER.lower() == "setu"
            and settings.SETU_PAN_CLIENT_ID
            and settings.SETU_PAN_CLIENT_SECRET
        ):
            try:
                resp = httpx.post(
                    f"{settings.SETU_PAN_BASE_URL}/api/verify/pan",
                    headers={
                        "x-client-id": settings.SETU_PAN_CLIENT_ID,
                        "x-client-secret": settings.SETU_PAN_CLIENT_SECRET,
                        "Content-Type": "application/json",
                    },
                    json={"pan": cleaned, "consent": "Y", "reason": "CashIQ KYC Onboarding"},
                    timeout=10.0,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return {
                        "status": "verified",
                        "pan_masked": mask_pan(cleaned),
                        "pan_hash": hash_sensitive_identifier(cleaned),
                        "holder_name": data.get("data", {}).get("full_name", user_full_name.upper()),
                        "provider": "setu_sandbox",
                        "is_simulated": False,
                        "reference_id": data.get("traceId", f"SETU-{uuid.uuid4().hex[:10].upper()}"),
                        "failure_reason": None,
                        "verified_at": datetime.now(timezone.utc),
                    }
            except Exception as exc:
                return {
                    "status": "failed",
                    "pan_masked": mask_pan(cleaned),
                    "pan_hash": hash_sensitive_identifier(cleaned),
                    "holder_name": None,
                    "provider": "setu_sandbox",
                    "is_simulated": False,
                    "reference_id": None,
                    "failure_reason": f"Provider request failed: {str(exc)}",
                    "verified_at": None,
                }

        if cleaned.startswith("FAILX") or cleaned.endswith("0000Z"):
            return {
                "status": "failed",
                "pan_masked": mask_pan(cleaned),
                "pan_hash": hash_sensitive_identifier(cleaned),
                "holder_name": None,
                "provider": "demo_simulated",
                "is_simulated": True,
                "reference_id": f"DEMO-PAN-{uuid.uuid4().hex[:8].upper()}",
                "failure_reason": "Simulated verification mismatch (demo failure test PAN).",
                "verified_at": None,
            }

        return {
            "status": "verified",
            "pan_masked": mask_pan(cleaned),
            "pan_hash": hash_sensitive_identifier(cleaned),
            "holder_name": user_full_name.upper(),
            "provider": "demo_simulated",
            "is_simulated": True,
            "reference_id": f"DEMO-PAN-{uuid.uuid4().hex[:8].upper()}",
            "failure_reason": None,
            "verified_at": datetime.now(timezone.utc),
        }
