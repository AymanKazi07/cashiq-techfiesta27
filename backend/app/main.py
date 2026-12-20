import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.database.base import Base, engine, SessionLocal
from app.database.seed import seed_demo_user
from app.api import (
    auth, users, pan, banks, accounts, consents, transactions,
    analytics, recurring, health, forecast, simulator, copilot,
    recommendations, notifications, statements, public_forms,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("cashiq")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    public_forms.ensure_data_dir()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo_user(db)
        logger.info("CashIQ ready. Demo login: demo@cashiq.in / Demo@1234 (or 9876543210)")
    finally:
        db.close()
    yield


app = FastAPI(
    title="CashIQ – AI-Powered Personal Financial Copilot API",
    version="1.1.0",
    description="Modular FastAPI backend for CashIQ with Bank Statement PDF/CSV/XLSX Upload, Account Aggregator adapter, financial intelligence engines, and grounded AI Copilot.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in [
    auth.router, users.router, pan.router, banks.router, accounts.router,
    consents.router, transactions.router, analytics.router, recurring.router,
    health.router, forecast.router, simulator.router, copilot.router,
    recommendations.router, notifications.router, statements.router,
    public_forms.router,
]:
    app.include_router(router)


@app.get("/api/status", tags=["System"])
def system_status():
    return {
        "app": settings.APP_NAME,
        "mode": settings.APP_MODE,
        "is_demo_mode": settings.is_demo_mode,
        "aa_provider": settings.AA_PROVIDER,
        "pan_provider": settings.PAN_PROVIDER,
        "llm_provider": settings.LLM_PROVIDER,
    }
