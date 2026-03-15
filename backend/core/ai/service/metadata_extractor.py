import logging
import json
from typing import Dict, Any, List, Optional
from backend.core.ai.base_service import AIService
from backend.core.logic.utils.json_helper import JSONHelper
from backend.plugins.research.prompts import METADATA_PROMPT, BIBLIOGRAPHY_PROMPT

logger = logging.getLogger("MetadataExtractor")

class MetadataExtractor:
    def __init__(self, ai_service: AIService):
        self.ai_service = ai_service

    async def extract_metadata(self, first_page_text: str) -> Dict[str, Any]:
        """สกัดข้อมูล Metadata พื้นฐาน (Title, Authors, Year, Abstract)"""
        if not first_page_text:
            return {}

        try:
            response_text, _ = await self.ai_service.process_with_prompt(
                system_prompt=METADATA_PROMPT,
                user_content=f"Extract metadata from this research paper text:\n\n{first_page_text[:3000]}"
            )
            metadata = JSONHelper.repair_and_parse(response_text)
            return metadata or {}
        except Exception as e:
            logger.error(f"❌ Metadata Extraction Error: {e}")
            return {}

    async def extract_bibliography(self, last_pages_text: str) -> List[Dict[str, Any]]:
        """สกัดรายชื่อเอกสารอ้างอิงท้ายเล่ม"""
        if not last_pages_text:
            return []

        try:
            response_text, _ = await self.ai_service.process_with_prompt(
                system_prompt=BIBLIOGRAPHY_PROMPT,
                user_content=f"Extract bibliography list from this text:\n\n{last_pages_text}"
            )
            bib_list = JSONHelper.repair_and_parse(response_text)
            return bib_list if isinstance(bib_list, list) else []
        except Exception as e:
            logger.error(f"❌ Bibliography Extraction Error: {e}")
            return []
