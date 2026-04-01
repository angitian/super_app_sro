# backend/plugins/research/chat_api.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from enum import Enum
import logging

from backend.plugins.research.prompts import detect_language
from backend.plugins.research.sync_metadata import sync_metadata_to_res_papers, create_test_data_if_needed
from backend.plugins.research.chat_service import ResearchChatRequest as ServiceRequest

logger = logging.getLogger(__name__)


# --- Pydantic Models สำหรับ Request/Response ---

class ChatDepth(str, Enum):
    QUICK = "quick"
    BALANCED = "balanced"
    DEEP = "deep"

class CitationInfo(BaseModel):
    ref_id: int
    source_id: int
    chunk_id: int
    preview_text: str
    page_number: Optional[int] = None
    chunk_index: Optional[int] = None
    chunk_text: Optional[str] = None

class ResearchChatRequest(BaseModel):
    message: str
    user_id: int = 1
    project_id: int = 1
    source_ids: List[int] = []
    depth: ChatDepth = ChatDepth.BALANCED
    thread_id: Optional[int] = None

class ResearchChatResponse(BaseModel):
    thread_id: int
    answer: str
    citations: List[CitationInfo]
    usage: Optional[Dict[str, Any]] = None


# --- API Router ---

router = APIRouter(
    prefix="/api/research/chat",
    tags=["Plugin: Research Chat"]
)

class ChatThread(BaseModel):
    id: int
    title: str
    source_count: Optional[int] = 0
    created_at: str

class RenameThreadRequest(BaseModel):
    title: str

class ChatThreadResponse(BaseModel):
    status: str = "success"
    data: List[ChatThread]

@router.get("/threads", response_model=ChatThreadResponse)
async def get_all_threads():
    """Get all chat threads (global history)"""
    try:
        from backend.core.ai.chat_dispatcher import chat_service_manager
        core_chat = chat_service_manager.get_core_chat_manager()
        
        if not core_chat:
            await chat_service_manager.initialize()
            core_chat = chat_service_manager.get_core_chat_manager()
            
        threads = core_chat.chat_repo.get_all_threads()
        
        formatted_threads = []
        for t in threads:
            # Get source count for each thread
            source_ids = core_chat.chat_repo.get_thread_sources(t[0])
            formatted_threads.append(ChatThread(
                id=t[0],
                title=t[1],
                source_count=len(source_ids),
                created_at=t[2]
            ))
            
        return ChatThreadResponse(data=formatted_threads)
    except Exception as e:
        logger.error(f"Error fetching all threads: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/threads/{project_id}", response_model=ChatThreadResponse)
async def get_project_threads(project_id: int):
    """Get all chat threads for a specific project"""
    try:
        from backend.core.ai.chat_dispatcher import chat_service_manager
        core_chat = chat_service_manager.get_core_chat_manager()
        
        if not core_chat:
            await chat_service_manager.initialize()
            core_chat = chat_service_manager.get_core_chat_manager()
            
        threads = core_chat.chat_repo.get_project_threads(project_id)
        
        formatted_threads = []
        for t in threads:
            # Get source count for each thread
            source_ids = core_chat.chat_repo.get_thread_sources(t[0])
            formatted_threads.append(ChatThread(
                id=t[0],
                title=t[1],
                source_count=len(source_ids),
                created_at=t[2]
            ))
            
        return ChatThreadResponse(data=formatted_threads)
    except Exception as e:
        logger.error(f"Error fetching threads: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/thread/{thread_id}", response_model=Dict[str, Any])
async def get_thread_details(thread_id: int):
    """Get full details of a chat thread including history and selections"""
    try:
        from backend.core.ai.chat_dispatcher import chat_service_manager
        core_chat = chat_service_manager.get_core_chat_manager()
        
        if not core_chat:
            await chat_service_manager.initialize()
            core_chat = chat_service_manager.get_core_chat_manager()
            
        thread = await core_chat.get_thread(thread_id)
        if not thread:
            raise HTTPException(status_code=404, detail="Thread not found")
            
        history = await core_chat.get_history(thread_id, limit=50) # Load more for resume
        
        return {
            "status": "success",
            "thread": thread,
            "history": history
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching thread details: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/thread/{thread_id}", response_model=Dict[str, Any])
async def delete_thread(thread_id: int):
    """Delete a chat thread and its messages"""
    try:
        from backend.core.ai.chat_dispatcher import chat_service_manager
        core_chat = chat_service_manager.get_core_chat_manager()
        
        if not core_chat:
            await chat_service_manager.initialize()
            core_chat = chat_service_manager.get_core_chat_manager()
            
        success = core_chat.chat_repo.delete_chat_thread(thread_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete thread")
            
        return {"status": "success", "message": "Thread deleted successfully"}
    except Exception as e:
        logger.error(f"Error deleting thread: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.patch("/thread/{thread_id}/rename", response_model=Dict[str, Any])
async def rename_thread(thread_id: int, request: RenameThreadRequest):
    """Rename a chat thread"""
    try:
        from backend.core.ai.chat_dispatcher import chat_service_manager
        core_chat = chat_service_manager.get_core_chat_manager()
        
        if not core_chat:
            await chat_service_manager.initialize()
            core_chat = chat_service_manager.get_core_chat_manager()
            
        success = core_chat.chat_repo.rename_chat_thread(thread_id, request.title)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to rename thread")
            
        return {"status": "success", "message": "Thread renamed successfully"}
    except Exception as e:
        logger.error(f"Error renaming thread: {e}")
        raise HTTPException(status_code=500, detail=str(e))

class InsightItem(BaseModel):
    id: int
    subject: str
    relation: str
    object: str
    raw_evidence: Optional[str] = None
    confidence_score: float

class InsightsResponse(BaseModel):
    status: str = "success"
    data: List[InsightItem]

@router.post("/ask", response_model=ResearchChatResponse)
async def ask_research_question(request: ResearchChatRequest):
    """
    Enhanced endpoint for research chat with multi-depth retrieval and citations
    """
    # Simple debug log to verify request reaches this endpoint
    print("🔥🔥🔥 [DEBUG] /ask endpoint reached! 🔥🔥🔥")
    print(f"🔥 [DEBUG] Message: {request.message}")
    print(f"🔥 [DEBUG] Source IDs: {request.source_ids}")
    print(f"🔥 [DEBUG] Source Count: {len(request.source_ids)}")
    
    logger.info("🚀 [CHAT API] ========================================")
    logger.info("🚀 [CHAT API] NEW CHAT REQUEST RECEIVED")
    logger.info(f"🚀 [CHAT API] Message: {request.message}")
    logger.info(f"🚀 [CHAT API] Source IDs: {request.source_ids}")
    logger.info(f"🚀 [CHAT API] Source IDs Count: {len(request.source_ids)}")
    logger.info(f"🚀 [CHAT API] Project ID: {request.project_id}")
    logger.info(f"🚀 [CHAT API] Depth: {request.depth}")
    logger.info(f"🚀 [CHAT API] Thread ID: {request.thread_id}")
    
    # Debug: Show source IDs details
    if request.source_ids:
        logger.info("🔍 [CHAT API] Source IDs Details:")
        for i, sid in enumerate(request.source_ids):
            logger.info(f"🔍 [CHAT API]   - Source {i+1}: ID {sid}")
    else:
        logger.warning("⚠️ [CHAT API] No source IDs provided!")
    
    # Detect language from user message
    detected_language = detect_language(request.message)
    logger.info(f"🌐 [CHAT API] Detected language: {detected_language}")
    logger.info("🚀 [CHAT API] ========================================")
    
    try:
        # Import dispatcher
        from backend.core.ai.chat_dispatcher import chat_service_manager
        
        # Initialize the chat system if not already initialized
        if not chat_service_manager.get_dispatcher():
            await chat_service_manager.initialize()
        
        # Get core chat manager
        core_chat = chat_service_manager.get_core_chat_manager()
        
        # Create new thread if thread_id is not provided
        if not request.thread_id:
            thread_title = request.message[:50] + "..." if len(request.message) > 50 else request.message
            thread_id = core_chat.chat_repo.create_chat_thread(thread_title, request.project_id)
            if thread_id == -1:
                raise HTTPException(status_code=500, detail="Failed to create thread")
            
            # Add sources to thread
            if request.source_ids:
                core_chat.chat_repo.add_thread_sources(thread_id, request.source_ids)
        else:
            thread_id = request.thread_id
            # Update sources for existing thread
            if request.source_ids:
                # Remove existing sources and add new ones
                core_chat.chat_repo.remove_thread_sources(thread_id)
                core_chat.chat_repo.add_thread_sources(thread_id, request.source_ids)
        
        # Create service request compatible with ResearchChatService
        service_request = ServiceRequest(
            message=request.message,
            project_id=0,  # Not used in new architecture
            source_ids=request.source_ids,
            depth=request.depth.value,
            thread_id=thread_id,
            user_id=request.user_id,
            language=detected_language,
            chat_type="research"
        )
        
        # Route the request through the dispatcher to use modular logic
        response_data = await chat_service_manager.route_request(service_request)
        
        logger.info("✅ [CHAT API] Chat response generated via ResearchChatService!")
        
        # Return response compatible with ResearchChatResponse model
        return ResearchChatResponse(
            thread_id=thread_id,
            answer=response_data.get("answer", ""),
            citations=response_data.get("citations", []),
            usage=response_data.get("usage")
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ [CHAT API] Unexpected error: {e}")
        import traceback
        logger.error(f"❌ [CHAT API] Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Chat service error: {str(e)}")

@router.get("/sync-metadata")
async def sync_metadata():
    """
    Critical endpoint to sync metadata from sources to res_papers table
    This ensures chat system has paper headers for citations
    """
    try:
        print("🔄 [SYNC] Starting metadata sync via API endpoint...")
        
        # Create test data if needed
        create_test_data_if_needed()
        
        # Sync metadata
        synced_count = sync_metadata_to_res_papers()
        
        return {
            "status": "success",
            "message": f"Successfully synced {synced_count} papers to res_papers table",
            "synced_count": synced_count
        }
        
    except Exception as e:
        print(f"❌ [SYNC] Error during metadata sync: {e}")
        raise HTTPException(status_code=500, detail=f"Metadata sync failed: {str(e)}")

@router.get("/sources")
async def get_test_sources(project_id: Optional[int] = None):
    """Return sources for research chat frontend with optional project filtering"""
    try:
        from backend.core.database.connection import db_manager
        
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            if project_id:
                # Filter by specific project
                cursor.execute("""
                SELECT s.id, s.filename, s.metadata_json, s.project_id,
                       p.title, p.authors, p.publication_year, p.abstract
                FROM sources s
                LEFT JOIN res_papers p ON s.id = p.source_id
                WHERE s.project_id = ?
                ORDER BY s.id
                """, (project_id,))
            else:
                # Return all sources (for cross-project selection)
                cursor.execute("""
                SELECT s.id, s.filename, s.metadata_json, s.project_id,
                       p.title, p.authors, p.publication_year, p.abstract
                FROM sources s
                LEFT JOIN res_papers p ON s.id = p.source_id
                ORDER BY s.project_id, s.id
                """)
            
            sources = []
            for row in cursor.fetchall():
                # sqlite3.Row allows dict-like access
                source_id, filename, metadata_json, source_project_id, title, authors, year, abstract = row
                
                # Parse metadata for additional info
                ai_title = title or f"Research Paper {source_id}"
                ai_authors = authors or "Research Team"
                ai_year = year or "2023"
                
                sources.append({
                    "id": source_id,
                    "name": filename or f"Paper {source_id}",
                    "filename": filename or f"paper_{source_id}.pdf",
                    "ai_title": ai_title,
                    "ai_authors": ai_authors,
                    "ai_year": ai_year,
                    "ai_summary": abstract[:200] + "..." if abstract and len(abstract) > 200 else abstract,
                    "status": "completed",
                    "project_id": 1,
                    "user_id": 1
                })
            
            return {
                "status": "success",
                "data": sources
            }
        
    except Exception as e:
        print(f"❌ [SOURCES] Error getting test sources: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get sources: {str(e)}")
