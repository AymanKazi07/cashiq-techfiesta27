import json
from typing import Dict, Any
import httpx

from app.core.config import get_settings

settings = get_settings()

SYSTEM_PROMPT = (
    "You are CashIQ Copilot, an AI personal financial assistant for an Indian user (currency INR ₹). "
    "You MUST ONLY use the verified financial figures provided in the JSON context below. "
    "NEVER invent transactions, balances, or dates. "
    "Clearly distinguish actual historical data from forecasted estimates. "
    "Never claim to execute bank transfers or request passwords/OTPs. "
    "Keep explanations clear, structured, concise, and show the numbers behind your conclusions."
)


class LLMAdapter:
    @staticmethod
    def is_llm_configured() -> bool:
        provider = settings.LLM_PROVIDER.lower()
        return (provider == "openai" and bool(settings.OPENAI_API_KEY)) or (
            provider == "gemini" and bool(settings.GEMINI_API_KEY)
        )

    @staticmethod
    def generate_explanation(user_query: str, verified_context: Dict[str, Any], fallback_response: str) -> str:
        provider = settings.LLM_PROVIDER.lower()
        context_block = json.dumps(verified_context, default=str, indent=2)

        if provider == "openai" and settings.OPENAI_API_KEY:
            try:
                resp = httpx.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}", "Content-Type": "application/json"},
                    json={
                        "model": settings.OPENAI_MODEL,
                        "temperature": 0.2,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": f"User question: {user_query}\n\nVerified financial context:\n{context_block}"},
                        ],
                    },
                    timeout=18.0,
                )
                if resp.status_code == 200:
                    return resp.json()["choices"][0]["message"]["content"].strip()
            except Exception:
                return fallback_response

        if provider == "gemini" and settings.GEMINI_API_KEY:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
                resp = httpx.post(
                    url,
                    json={"contents": [{"parts": [{"text": f"{SYSTEM_PROMPT}\n\nUser question: {user_query}\n\nVerified financial context:\n{context_block}"}]}]},
                    timeout=18.0,
                )
                if resp.status_code == 200:
                    return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            except Exception:
                return fallback_response

        return fallback_response
