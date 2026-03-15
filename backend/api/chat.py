from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
import logging
from backend.core.database.connection import db_manager
# Assuming we have an AI Service for RAG - we'll import or mock for now
# from backend.core.ai.service.chat import ChatService 

router = APIRouter(prefix="/api/chat", tags=["Chat"])
logger = logging.getLogger("ChatAPI")

class ChatQuery(BaseModel):
    session_id: Optional[str] = None
    project_ids: List[int]  # Support multi-DB RAG
    source_ids: Optional[List[int]] = [] # Support fine-grained paper selection
    query: str
    user_id: int = 1

@router.get("/sessions")
async def list_sessions(project_id: int, user_id: int = 1):
    try:
        with db_manager.get_connection(user_id=user_id) as conn:
            sessions = conn.execute(
                "SELECT * FROM core_chat_sessions WHERE project_id = ? ORDER BY created_at DESC",
                (project_id,)
            ).fetchall()
            return {"status": "success", "data": sessions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/query")
async def chat_query(req: ChatQuery):
    """
    RAG Query logic:
    1. Collect context from all requested project_ids.
    2. Retrieve relevant SROs and Chunks.
    3. Call AI to generate response.
    4. Save to history.
    """
    try:
        # This is a placeholder for the actual RAG logic
        # Implementation will follow once we have the ChatService ready
        return {
            "status": "success",
            "answer": f"Mock answer for: '{req.query}' using projects {req.project_ids}",
            "session_id": req.session_id or "new_session_uuid",
            "sources": [] 
        }
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
