from fastapi import APIRouter, Depends

from backend.app.core.security import get_current_user
from backend.app.db.mongodb import mongo_store
from backend.app.models.sql_models import User
from backend.app.schemas.report import ChatRequest, ChatResponse
from backend.app.services.rag_chatbot_service import rag_chatbot_service

router = APIRouter(prefix="/chatbot", tags=["SARTHI AI Chatbot & RAG"])


@router.post("/ask", response_model=ChatResponse)
def ask_chatbot(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
):
    result = rag_chatbot_service.ask(
        query=payload.message,
        session_id=payload.session_id,
        user_id=current_user.id,
    )
    return ChatResponse(**result)


@router.get("/history/{session_id}")
def get_chat_history(
    session_id: str,
    current_user: User = Depends(get_current_user),
):
    return mongo_store.get_chat_session(session_id)


@router.get("/knowledge")
def get_knowledge_base_info():
    return {
        "documents": rag_chatbot_service.list_knowledge_docs(),
        "total_chunks": len(rag_chatbot_service.chunks),
    }

