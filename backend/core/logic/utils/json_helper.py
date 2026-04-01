import re
import json
import logging
from typing import Any, Optional, Dict

logger = logging.getLogger("JSONHelper")

class JSONHelper:
    """
    JSON Helper v.5.8 (Industrialized)
    - สืบทอด Logic การซ่อมจาก v.5.11
    - เพิ่ม Schema Validation สำหรับ Worker ต่างๆ
    """

    @staticmethod
    def parse_list(text: str) -> list:
        data = JSONHelper.repair_and_parse(text)
        if data is None:
            return []
        if isinstance(data, dict):
            return [data]
        if isinstance(data, list):
            return data
        return []

    @staticmethod
    def repair_and_parse(text: str) -> Optional[Dict[str, Any]]:
        if not text:
            return None

        # 1. Extract JSON from potential surrounding text/markdown
        # Look for the first '{' and last '}'
        try:
            start_idx = text.find('{')
            end_idx = text.rfind('}')
            
            # Also check for arrays if it's not an object
            array_start = text.find('[')
            array_end = text.rfind(']')
            
            if start_idx == -1 or (array_start != -1 and array_start < start_idx):
                start_idx = array_start
                end_idx = array_end
                
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                text = text[start_idx:end_idx + 1]
        except Exception as e:
            logger.warning(f"Error extracting JSON boundaries: {e}")

        # 2. ล้าง Markdown และส่วนหัว/ท้ายที่อาจจะยังหลงเหลือ
        text = re.sub(r"```json\s?|```", "", text).strip()
        
        # ✅ เพิ่ม: ลบคอมม่าค้างก่อนปิดวงเล็บ (Trailing Commas)
        text = re.sub(r',\s*([\]}])', r'\1', text) 

        # 3. 🛡️ แก้ไขปัญหา Truncated JSON
        if not (text.endswith('}') or text.endswith(']')):
            if text.count('"') % 2 != 0:
                text += '"'
            
            # ปิดวงเล็บตามลำดับชั้น (Object -> List -> Items)
            open_braces = text.count('{') - text.count('}')
            open_brackets = text.count('[') - text.count(']')
            
            # กรณีเฉพาะของ SRO: ถ้าเห็นก้อน list เปิดอยู่แต่ยังไม่ปิด
            if open_brackets > 0 and "extracted_knowledge" in text:
                text += ']'
                open_brackets -= 1
            
            if open_braces > 0:
                text += '}' * open_braces

        # 4. จัดการ Backslash (เปลี่ยนเฉพาะที่ผิดมาตรฐาน)
        text = re.sub(r'\\(?![/u"\\bfnrt])', r'\\\\', text) 
        text = re.sub(r"[\x00-\x1f\x7f]", "", text)

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            # 🛡️ LAST RESORT: หากพัง ให้พยายามตัดและปิดใหม่
            logger.warning(f"⚠️ JSON พังที่ {e.pos} กำลังกู้คืนบางส่วน...")
            truncated = text[:e.pos].strip()
            
            # ลบอักขระที่ทำให้ JSON ไม่สมบูรณ์ท้ายข้อความ
            truncated = re.sub(r'[,:\[\{\"]+$', '', truncated)
            
            # ปิดโครงสร้างใหม่
            if truncated.count('"') % 2 != 0:
                truncated += '"'
            truncated += '}' * (truncated.count('{') - truncated.count('}'))
            truncated += ']' * (truncated.count('[') - truncated.count(']'))
            
            try:
                return json.loads(truncated)
            except Exception:
                # 🚩 หากกู้คืนไม่ได้ ให้คืน None เพื่อให้ Extractor สั่ง split_failed_chunk
                return None

    @staticmethod
    def validate_sro_schema(data: Any) -> bool:
        """
        ตรวจสอบว่า JSON ที่สกัดมา มีโครงสร้าง SRO ตามมาตรฐาน v.5.8 หรือไม่
        """
        if not isinstance(data, dict) or "extracted_knowledge" not in data:
            return False
        
        items = data["extracted_knowledge"]
        if not isinstance(items, list):
            return False
        
        # เช็คอย่างน้อย 1 field สำคัญ
        for item in items:
            if not all(k in item for k in ("subject", "relation", "object")):
                return False
        return True

    @staticmethod
    def _fix_inner_quotes(text: str) -> str:
        def replace_nested(match):
            k, v = match.group(1), match.group(2)
            # เปลี่ยน " ด้านในเป็น ' เพื่อไม่ให้ JSON พัง
            return f""" "{k}": "{v.replace('"', "'")}" """
        return re.sub(r'"([\w_]+)"\s*:\s*"(.*?)"(?=\s*[,}\]])', replace_nested, text)

    @staticmethod
    def _final_structural_repair(text: str) -> str:
        text = text.strip()
        text = re.sub(r',\s*([\]}])', r'\1', text) # ลบคอมม่าค้าง
        
        open_braces = text.count('{') - text.count('}')
        open_brackets = text.count('[') - text.count(']')
        
        if open_braces > 0: text += '}' * open_braces
        if open_brackets > 0: text += ']' * open_brackets
        return text