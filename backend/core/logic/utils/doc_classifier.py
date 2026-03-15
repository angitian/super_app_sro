import json
from typing import Dict, Any
from loguru import logger

class DocClassifier:
    """
    [Core Utility] ทำหน้าที่เป็นด่านคัดแยกประเภทเอกสาร (Classification Layer)
    เพื่อระบุว่าเอกสารควรถูกประมวลผลด้วย Plugin ใด
    """
    
    def __init__(self, ai_service):
        self.ai_service = ai_service
        # นิยาม Plugin IDs มาตรฐาน
        self.PLUGIN_MAP = {
            "research_paper": 1,
            "book": 1,            # ปัจจุบันใช้ Research Plugin ร่วมกัน
            "annual_report": 2,    # ส่งเข้า Generic Plugin
            "general_doc": 2,      # ส่งเข้า Generic Plugin
            "lesson_plan": 3       # (รองรับอนาคต: Education Plugin)
        }

    async def classify_document(self, first_page_text: str) -> Dict[str, Any]:
        """
        วิเคราะห์เนื้อหาหน้าแรกเพื่อระบุประเภทและ Plugin ที่เหมาะสม
        """
        system_prompt = """
        [ROLE: DOCUMENT LIBRARIAN]
        Analyze the provided text from the first page of a document.
        Classify it into one of these categories: 
        1. research_paper (Academic journal, conference paper)
        2. book (Textbook, manual with ISBN)
        3. annual_report (Corporate yearly summary)
        4. lesson_plan (Educational teaching guide)
        5. general_doc (Everything else: brochures, price lists, short articles)

        RETURN ONLY VALID JSON:
        {
            "category": "category_name",
            "confidence": 0.0-1.0,
            "reasoning": "Brief explanation"
        }
        """

        try:
            # ใช้ 2,500 ตัวอักษรแรกเพื่อประหยัด Token และครอบคลุม Header
            sample_text = first_page_text[:2500]
            
            raw_response, usage = await self.ai_service.process_with_prompt(
                system_prompt=system_prompt,
                user_content=f"Classify this document content:\n{sample_text}"
            )

            # นำเข้า JSONHelper เพื่อความปลอดภัยในการ Parse
            from backend.core.logic.utils.json_helper import JSONHelper
            json_helper = JSONHelper()
            data = json_helper.repair_and_parse(raw_response)

            category = data.get("category", "general_doc")
            plugin_id = self.PLUGIN_MAP.get(category, 2) # Default เป็น Generic (2)

            logger.info(f"🏷️ [Classifier] Result: {category} (Plugin ID: {plugin_id})")
            
            return {
                "plugin_id": plugin_id,
                "doc_type": category,
                "confidence": data.get("confidence", 0),
                "metadata_hint": data # เก็บผลวิเคราะห์ไว้อ้างอิง
            }

        except Exception as e:
            logger.error(f"❌ [Classifier] Error: {e}")
            # Fallback หาก AI พัง ให้เข้า Generic Plugin
            return {"plugin_id": 2, "doc_type": "general_doc", "confidence": 0}