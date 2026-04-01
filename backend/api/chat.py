from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import logging
from backend.core.database.connection import db_manager
from backend.core.ai.chat_dispatcher import initialize_chat_services, route_chat_request, get_available_chat_types
from backend.core.ai.interfaces import BaseChatRequest

router = APIRouter(prefix="/chat", tags=["Chat"])
logger = logging.getLogger("ChatAPI")

# Initialize chat services on module load
chat_services_initialized = False

async def ensure_chat_services_initialized():
    """Ensure chat services are initialized"""
    global chat_services_initialized
    if not chat_services_initialized:
        await initialize_chat_services()
        chat_services_initialized = True
        logger.info("Chat services initialized")

class ChatQuery(BaseModel):
    """Legacy chat query for backward compatibility"""
    session_id: Optional[str] = None
    project_ids: List[int]  # Support multi-DB RAG
    source_ids: Optional[List[int]] = [] # Support fine-grained paper selection
    query: str
    user_id: int = 1
    chat_type: str = "general"
    depth: str = "balanced"

class UniversalChatRequest(BaseModel):
    """Universal chat request supporting all chat types"""
    message: str
    project_id: int
    user_id: int = 1
    thread_id: Optional[int] = None
    chat_type: str = "general"
    # Research-specific fields (ignored by other chat types)
    source_ids: List[int] = []
    depth: str = "balanced"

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
    Legacy chat endpoint for backward compatibility.
    Routes to appropriate chat service based on chat_type.
    """
    await ensure_chat_services_initialized()
    
    try:
        # Convert legacy request to universal format
        universal_request = BaseChatRequest(
            message=req.query,
            project_id=req.project_ids[0] if req.project_ids else 1,
            user_id=req.user_id,
            thread_id=req.session_id,
            chat_type=req.chat_type,
            source_ids=req.source_ids or [],
            depth=req.depth
        )
        
        # Route request through dispatcher
        response = await route_chat_request(universal_request)
        
        return {
            "status": "success",
            "answer": response.get("answer"),
            "session_id": response.get("thread_id"),
            "sources": response.get("citations", []),
            "usage": response.get("usage", {})
        }
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/ask")
async def universal_chat(req: UniversalChatRequest):
    """
    Universal chat endpoint supporting all chat types.
    Automatically routes to appropriate plugin service.
    """
    await ensure_chat_services_initialized()
    
    try:
        # Create base request
        base_request = BaseChatRequest(
            message=req.message,
            project_id=req.project_id,
            user_id=req.user_id,
            thread_id=req.thread_id,
            chat_type=req.chat_type
        )
        
        # Add plugin-specific fields
        if req.chat_type == "research":
            base_request.source_ids = req.source_ids
            base_request.depth = req.depth
        
        # Route request through dispatcher
        response = await route_chat_request(base_request)
        
        return response
        
    except Exception as e:
        logger.error(f"Universal chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/types")
async def get_chat_types():
    """
    Get list of available chat types.
    """
    await ensure_chat_services_initialized()
    
    try:
        available_types = get_available_chat_types()
        return {
            "status": "success",
            "chat_types": available_types,
            "default": "general"
        }
    except Exception as e:
        logger.error(f"Error getting chat types: {e}")
        raise HTTPException(status_code=500, detail=str(e))
