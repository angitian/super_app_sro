# backend/plugins/research/chat_api.py

from fastapi import APIRouter, Depends, HTTPException, Body
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

from backend.core.ai.chat_manager import ChatManager
from backend.core.database.repository.chat_repo import ChatRepository

# --- (Placeholder) โค้ดส่วนนี้ควรจะอยู่ในไฟล์ของตัวเอง ---
# สมมติว่าไฟล์เหล่านี้มีอยู่จริงตามโครงสร้างที่เราออกแบบไว้

# from backend.plugins.research.logic import ResearchLogic
# from backend.plugins.research.prompts import RESEARCH_SYSTEM_PROMPT

# Placeholder สำหรับ logic.py
class ResearchLogic:
    def __init__(self, db_path: str):
        self.db_path = db_path
        
    def get_context_chunks_for_sources(self, source_ids: List[int]) -> List[Dict[str, Any]]:
        """
        (Dummy Logic) ดึงข้อมูล Chunk ที่เกี่ยวข้องจาก Source IDs ที่ระบุ
        ในความเป็นจริง ฟังก์ชันนี้จะทำการ Query ที่ซับซ้อนจากตาราง res_chunks, knowledge_graph เป็นต้น
        """
        print(f"Logic: Fetching chunks for source IDs: {source_ids}")
        if not source_ids:
            return []
        
        # คืนค่าข้อมูลตัวอย่างเพื่อให้ ChatManager ทำงานต่อได้
        dummy_chunks = [
            {'id': 101, 'source_id': source_ids[0], 'chunk_text': 'This is the first piece of evidence about methodology.'},
            {'id': 102, 'source_id': source_ids[0], 'chunk_text': 'This second chunk discusses the results and findings.'},
        ]
        if len(source_ids) > 1:
            dummy_chunks.append({'id': 201, 'source_id': source_ids[1], 'chunk_text': 'Evidence from another document shows a conflicting view.'})
            
        return dummy_chunks

# Placeholder สำหรับ prompts.py
RESEARCH_SYSTEM_PROMPT = "You are a specialized research assistant. Your goal is to answer questions based *only* on the provided evidence. Synthesize the information and cite the evidence number `[number]` for every claim you make."

# --- จบส่วน Placeholder ---


# --- Pydantic Models สำหรับ Request/Response ---

class ResearchChatRequest(BaseModel):
    project_id: int
    user_query: str
    source_ids: List[int]
    thread_id: Optional[int] = None

class ResearchChatResponse(BaseModel):
    thread_id: int
    response: Dict[str, Any]


# --- Dependency Injection ---

# ตั้งค่า Path ของ Database (อาจจะย้ายไปอยู่ใน Config)
DB_PATH = "user_database.db"

def get_chat_repo():
    return ChatRepository(db_path=DB_PATH)

def get_chat_manager(chat_repo: ChatRepository = Depends(get_chat_repo)):
    return ChatManager(chat_repo=chat_repo)

def get_research_logic():
    return ResearchLogic(db_path=DB_PATH)


# --- API Router ---

router = APIRouter(
    prefix="/api/chat/research",
    tags=["Plugin: Research Chat"]
)

@router.post("/ask", response_model=ResearchChatResponse)
async def ask_research_question(
    request: ResearchChatRequest,
    chat_manager: ChatManager = Depends(get_chat_manager),
    research_logic: ResearchLogic = Depends(get_research_logic),
    chat_repo: ChatRepository = Depends(get_chat_repo) # เรียกใช้โดยตรงเพื่อสร้าง thread
):
    """
    Endpoint หลักสำหรับรับคำถามในบริบทของงานวิจัย
    """
    try:
        # 1. ตรวจสอบหรือสร้าง Chat Thread
        thread_id = request.thread_id
        if not thread_id:
            thread_id = chat_repo.create_chat_thread(
                project_id=request.project_id, 
                title=f"Chat about: {request.user_query[:30]}..."
            )
            print(f"Created new thread with ID: {thread_id}")

        # 2. [Plugin Logic] ดึง Context/Evidence จาก Source IDs ที่ระบุ
        context_chunks = research_logic.get_context_chunks_for_sources(request.source_ids)
        
        if not context_chunks:
            # ตอบกลับไปก่อนโดยไม่เรียก AI ถ้าไม่มีหลักฐาน
            raise HTTPException(
                status_code=404, 
                detail="No evidence found for the selected sources. Please select valid sources to chat with."
            )

        # 3. [Core Engine] เรียกใช้ ChatManager เพื่อสร้างคำตอบ
        response_data = chat_manager.generate_response_with_rag(
            thread_id=thread_id,
            user_query=request.user_query,
            context_chunks=context_chunks,
            system_prompt=RESEARCH_SYSTEM_PROMPT
        )
        
        return ResearchChatResponse(thread_id=thread_id, response=response_data)

    except Exception as e:
        print(f"An error occurred in /ask endpoint: {e}")
        # ควรมี Logging ที่ดีกว่านี้ในระบบจริง
        raise HTTPException(status_code=500, detail=str(e))
