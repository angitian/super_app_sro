# backend/core/ai/chat_manager.py
import os
from typing import List, Dict, Any

# สมมติว่าเรามี Gemini Client ที่ตั้งค่าไว้แล้ว
# from backend.core.ai.gemini_client import GeminiClient 

from backend.core.database.repository.chat_repo import ChatRepository

class ChatManager:
    """
    คลาส 'สมอง' กลาง ทำหน้าที่จัดการการสนทนา, สร้าง Prompt, และสื่อสารกับ AI
    - ไม่รู้จัก Logic เฉพาะทาง (เช่น 'research' หรือ 'teaching')
    - รับ Context ที่ถูกเตรียมมาแล้วจาก Plugin เท่านั้น
    """
    
    def __init__(self, chat_repo: ChatRepository, api_key: str = None):
        """
        Args:
            chat_repo (ChatRepository): Repository สำหรับคุยกับ Database
            api_key (str): Google AI API Key
        """
        self.chat_repo = chat_repo
        # self.ai_client = GeminiClient(api_key=api_key or os.getenv("GOOGLE_API_KEY"))
        self.MAX_HISTORY_MESSAGES = 10 # จำกัดการส่งประวัติย้อนหลัง (Sliding Window)

    def _build_rag_prompt(self, system_prompt: str, context_chunks: List[Dict[str, Any]], history: List[Dict], user_query: str) -> str:
        """
        สร้าง Prompt ที่สมบูรณ์แบบสำหรับ RAG (Retrieval-Augmented Generation)
        """
        # 1. ส่วนของหลักฐาน (Evidence)
        evidence_section = "--- EVIDENCE ---\n"
        for i, chunk in enumerate(context_chunks, 1):
            evidence_section += f"[{i}] {chunk['chunk_text']}\n\n"
        
        # 2. ส่วนของประวัติการแชท (Chat History)
        history_section = "--- CHAT HISTORY ---\n"
        for msg in history:
            history_section += f"{msg['role']}: {msg['content']}\n"
            
        # 3. ประกอบร่าง Prompt ทั้งหมด
        full_prompt = (
            f"{system_prompt}\n\n"
            f"{evidence_section}"
            "Based *only* on the provided evidence and chat history, answer the user's question. "
            "Cite the evidence number `[number]` in your response.\n\n"
            f"{history_section}"
            f"user: {user_query}\n"
            "assistant:"
        )
        return full_prompt

    def generate_response_with_rag(
        self, 
        thread_id: int, 
        user_query: str, 
        context_chunks: List[Dict[str, Any]], 
        system_prompt: str
    ) -> Dict[str, Any]:
        """
        กระบวนการหลักในการสร้างคำตอบแบบ RAG
        """
        # 1. บันทึกข้อความของผู้ใช้ลง Database ก่อนเสมอ
        self.chat_repo.add_chat_message(
            thread_id=thread_id, 
            role='user', 
            content=user_query, 
            references_json="" # ข้อความ user ไม่มี reference
        )

        # 2. ดึงประวัติการแชทล่าสุด (Sliding Window)
        raw_history = self.chat_repo.get_chat_messages(thread_id)
        # แปลง format และจำกัดจำนวน
        history = [
            {'role': role, 'content': content} 
            for role, content, _ in raw_history
        ][-self.MAX_HISTORY_MESSAGES:]

        # 3. สร้าง Final Prompt
        final_prompt = self._build_rag_prompt(system_prompt, context_chunks, history, user_query)
        
        print("--- FINAL PROMPT ---")
        print(final_prompt)
        print("--------------------")

        # 4. (Placeholder) เรียก Gemini API
        # ai_response_text = self.ai_client.generate_text(final_prompt)
        ai_response_text = f"This is a dummy response based on your query: '{user_query}'. I would use evidence {[f'[{i+1}]' for i in range(len(context_chunks))]}."
        
        # 5. (Placeholder) แยก References จากคำตอบของ AI
        # ในความเป็นจริง ส่วนนี้ต้องใช้ regex หรือ logic ในการดึง [1], [2] ออกมาจาก `ai_response_text`
        references_ids = [chunk['id'] for chunk in context_chunks]
        references_json = str(references_ids) # ควรแปลงเป็น JSON string จริง

        # 6. บันทึกคำตอบของ Assistant ลง Database
        self.chat_repo.add_chat_message(
            thread_id=thread_id,
            role='assistant',
            content=ai_response_text,
            references_json=references_json
        )
        
        # 7. คืนค่าผลลัพธ์
        return {
            "response_text": ai_response_text,
            "references": context_chunks # ส่งข้อมูล chunk ทั้งหมดกลับไปให้ Frontend แสดงผล
        }
