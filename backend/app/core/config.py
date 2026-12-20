import os
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "CashIQ"
    APP_MODE: str = "demo"
    SECRET_KEY: str = "cashiq-dev-secret-key-please-override-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./cashiq_dev.db")

    # Google OAuth 2.0
    GOOGLE_CLIENT_ID: str = ""

    # SMTP Email OTP
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@cashiq.in"

    # Setu Account Aggregator
    AA_PROVIDER: str = "demo"
    SETU_AA_BASE_URL: str = "https://fiu-uat.setu.co"
    SETU_AA_CLIENT_ID: str = ""
    SETU_AA_CLIENT_SECRET: str = ""
    SETU_AA_PRODUCT_INSTANCE_ID: str = ""

    # PAN Verification
    PAN_PROVIDER: str = "demo"
    SETU_PAN_BASE_URL: str = "https://dg-sandbox.setu.co"
    SETU_PAN_CLIENT_ID: str = ""
    SETU_PAN_CLIENT_SECRET: str = ""

    # LLM Integration
    LLM_PROVIDER: str = "deterministic"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_demo_mode(self) -> bool:
        return self.APP_MODE.lower() == "demo" or self.AA_PROVIDER.lower() == "demo"

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
