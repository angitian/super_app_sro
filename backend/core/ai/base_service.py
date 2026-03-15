import logging
from typing import List, Dict, Any, Tuple
from google.genai import types
from backend.core.logic.utils.logger_config import setup_custom_logger

logger = setup_custom_logger("AI-Service")

class AIService:
    def __init__(self, api_key: str = None, purpose: str = "general"):
        """
        Initialization of AI Service.
        :param api_key: Optional fallback key
        :param purpose: 'sro' or 'chat' to select specific keys from .env
        """
        import os
        # 1. Select Key based on purpose
        env_key = None
        if purpose == "sro":
            env_key = os.getenv("GEMINI_API_KEY_SRO")
        elif purpose == "chat":
            env_key = os.getenv("GEMINI_API_KEY_CHAT")
        
        # Fallback logic: Use specific key -> use GEMINI_API_KEY -> use passed api_key
        final_key = env_key or os.getenv("GEMINI_API_KEY") or api_key

        from backend.adapters.ai.provider import AIGateway
        self.gateway = AIGateway(api_key=final_key)
        self.embed_model = "gemini-embedding-001"
        self.model_name = "gemini-2.0-flash"

    async def check_health(self) -> bool:
            """ตรวจสอบความพร้อมของ AI Gateway"""
            try:
                # ตรวจสอบผ่าน client.aio (Async)
                await self.gateway.client.aio.models.get(model=self.model_name)
                logger.info(f"✅ AI Service Health: {self.model_name} is Ready.")
                return True
            except Exception as e:
                logger.critical(f"🚨 AI Service Health Check Failed: {e}")
                return False

    # --- 🧠 Core API Wrappers (Pure Functions) ---

    async def get_embedding_batch(self, texts: List[str]) -> List[List[float]]:
        """เรียก API สำหรับทำ Vector (สูงสุด 100 ต่อครั้ง) - ไม่ยุ่งกับ DB"""
        if not texts: return []
        try:
            result = await self.gateway.client.aio.models.embed_content(
                model=self.embed_model,
                contents=texts,
                config=types.EmbedContentConfig(output_dimensionality=768)
            )
            if result and result.embeddings:
                return [emb.values for emb in result.embeddings]
            return []
        except Exception as e:
            logger.error(f"❌ API Embedding Error: {e}")
            raise e

    async def process_with_prompt(self, system_prompt: str, user_content: str, is_json: bool = True) -> Tuple[str, Dict]:
        """
        ส่งคำสั่งให้ AI และคืนค่า Text พร้อม Token Usage 
        (ย้าย Logic การบันทึก Log ออกไปให้ Caller จัดการ)
        """
        try:
            response = await self.gateway.call_gemini_async_full(
                system_prompt=system_prompt,
                user_content=user_content,
                is_json=is_json,
                max_output_tokens=8192
            )

            # ✅ ดึง Metadata การใช้ Token
            usage = response.usage_metadata
            usage_dict = {
                "prompt_tokens": getattr(usage, 'prompt_token_count', 0),
                "completion_tokens": getattr(usage, 'candidates_token_count', 0),
                "total_tokens": getattr(usage, 'total_token_count', 0),
                "model": self.model_name
            }

            return response.text, usage_dict
        
        
        except Exception as e:
            logger.error(f"❌ AI Process Error: {e}")
            return "", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": self.model_name}    