# backend/adapters/ai/provider.py

import asyncio
import logging
from google import genai
from google.genai import types

# ตั้งค่า Logging
logger = logging.getLogger("AI-Gateway")

class AIGateway:
    """
    [Adapter Layer] ตัวจัดการการเชื่อมต่อกับ Gemini API รุ่นใหม่ (google-genai)
    รองรับ Native Async, Exponential Backoff และ Rate Limit Management
    """
    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash"):
        # ใช้ Client รุ่นใหม่
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name
        self.max_retries = 3
        self.base_wait_time = 15 # ลดลงเล็กน้อยเพราะ SDK ใหม่จัดการดีขึ้น

    async def call_gemini_async(self, prompt: str, is_json: bool = True) -> str:
        """เรียกใช้เวอร์ชัน Full และคืนค่าเฉพาะ Text"""
        try:
            # ใช้ค่า Default System Prompt หรือส่งเป็นค่าว่างถ้า Prompt รวมมาแล้ว
            response = await self.call_gemini_async_full(
                system_prompt="You are a helpful research assistant.",
                user_content=prompt,
                is_json=is_json
            )
            return response.text if response else ""
        except Exception:
            return ""

    async def call_gemini_async_full(self, system_prompt: str, user_content: str, is_json: bool = True, **kwargs):
        """
        [v.5.8 Fixed] รองรับ max_output_tokens และ System Instruction แยกส่วน
        """
        attempt = 0
        while attempt < self.max_retries:
            try:
                # ✅ ดึงค่า max_output_tokens จาก kwargs (ถ้า AIService ส่งมา)
                max_tokens = kwargs.get('max_output_tokens', 8192)

                # ✅ แยก System Prompt ออกจาก User Content (ใช้ System Instruction ของ SDK)
                config = types.GenerateContentConfig(
                    system_instruction=system_prompt, # 👈 ส่งแยกส่วนเพื่อให้ AI นิ่งขึ้น
                    response_mime_type="application/json" if is_json else "text/plain",
                    temperature=0.1,
                    max_output_tokens=max_tokens 
                )

                # เรียกใช้ Native Async
                response = await self.client.aio.models.generate_content(
                    model=self.model_name,
                    contents=user_content, # 👈 ส่งเฉพาะเนื้อหาที่จะวิเคราะห์
                    config=config
                )

                if response:
                    return response
                
                raise Exception("Empty response from AI")

            except Exception as e:
                attempt += 1
                error_msg = str(e)
                if "429" in error_msg or "ResourceExhausted" in error_msg:
                    wait_time = self.base_wait_time * attempt
                    logger.warning(f"⚠️ [Rate Limit] (Attempt {attempt}) รอ {wait_time}s")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"❌ [AI Gateway Error]: {error_msg}")
                    if attempt >= self.max_retries:
                        raise e 
                    await asyncio.sleep(2)
        
        return None

    def call_gemini_sync(self, prompt: str, is_json: bool = True) -> str:
        """เวอร์ชัน Synchronous สำหรับสคริปต์ทั่วไป"""
        # SDK ใหม่มี Sync Client ในตัว แต่เพื่อความง่ายจะใช้แบบเดิม
        return asyncio.run(self.call_gemini_async(prompt, is_json))