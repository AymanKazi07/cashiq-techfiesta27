from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.deps import get_db, get_current_user
from app.integrations.llm_adapter import LLMAdapter
from app.models.entities import AIChatMessage, AIChatSession, User
from app.schemas.schemas import CopilotMessageRequest
from app.services.copilot_service import SUGGESTED_PROMPTS, answer_copilot_query

router = APIRouter(prefix="/api/copilot", tags=["CashIQ AI Copilot"])


@router.get("/prompts")
def get_suggested_prompts():
    return {"prompts": SUGGESTED_PROMPTS, "llm_mode": "LLM-enhanced" if LLMAdapter.is_llm_configured() else "Deterministic Grounded Financial Engine"}


@router.get("/history")
def get_chat_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.query(AIChatSession).filter(AIChatSession.user_id == current_user.id).order_by(AIChatSession.updated_at.desc()).first()
    if not session:
        return {"session_id": None, "messages": []}
    msgs = db.query(AIChatMessage).filter(AIChatMessage.session_id == session.id).order_by(AIChatMessage.created_at.asc()).all()
    return {
        "session_id": session.id,
        "messages": [{"id": m.id, "role": m.role, "content": m.content, "tools_used": m.tools_used or [], "created_at": m.created_at} for m in msgs],
    }


@router.post("/chat")
def chat_with_copilot(payload: CopilotMessageRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.query(AIChatSession).filter(AIChatSession.id == payload.session_id, AIChatSession.user_id == current_user.id).first() if payload.session_id else None
    if not session:
        session = AIChatSession(user_id=current_user.id, title=payload.message[:60])
        db.add(session)
        db.flush()
    db.add(AIChatMessage(session_id=session.id, role="user", content=payload.message))
    reply_text, tools_used, metrics = answer_copilot_query(db, current_user.id, payload.message)
    ai_msg = AIChatMessage(session_id=session.id, role="assistant", content=reply_text, tools_used=tools_used, supporting_metrics=metrics)
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)
    return {"session_id": session.id, "reply": reply_text, "tools_used": tools_used, "message_id": ai_msg.id, "created_at": ai_msg.created_at}


@router.delete("/history")
def clear_chat_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(AIChatSession).filter(AIChatSession.user_id == current_user.id).delete()
    db.commit()
    return {"status": "cleared"}
