from typing import Dict, Any, Optional
from app.core.config import get_settings

settings = get_settings()


class GoogleAuthAdapter:
    """
    Verifies Google Identity Services (OAuth 2.0) ID tokens on the server using google-auth.
    When GOOGLE_CLIENT_ID is not configured, supports a clearly-labeled Demo Google Sign-In flow.
    """

    @staticmethod
    def is_configured() -> bool:
        return bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_ID.strip())

    @staticmethod
    def verify_id_token(
        id_token_str: Optional[str],
        demo_email: Optional[str] = None,
        demo_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        if GoogleAuthAdapter.is_configured():
            if not id_token_str:
                raise ValueError("Google ID token is required when GOOGLE_CLIENT_ID is configured.")
            from google.oauth2 import id_token as google_id_token
            from google.auth.transport import requests as google_requests

            info = google_id_token.verify_oauth2_token(
                id_token_str,
                google_requests.Request(),
                settings.GOOGLE_CLIENT_ID,
            )
            if not info.get("email_verified", False):
                raise ValueError("Google account email is not verified.")
            return {
                "sub": info["sub"],
                "email": info["email"].lower(),
                "full_name": info.get("name") or info["email"].split("@")[0],
                "email_verified": True,
                "is_simulated": False,
            }

        # Demo fallback when GOOGLE_CLIENT_ID is blank
        email = (demo_email or "google.demo@cashiq.in").lower().strip()
        name = (demo_name or "Google Demo User").strip()
        return {
            "sub": f"demo-google-{email}",
            "email": email,
            "full_name": name,
            "email_verified": True,
            "is_simulated": True,
        }
