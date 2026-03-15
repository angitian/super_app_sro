import json
import os
import logging
from typing import Tuple, Dict, Any, Optional

logger = logging.getLogger("PayloadHandler")

class PayloadHandler:
    @staticmethod
    def load_input(file_path: str = "input_payload.json") -> Tuple[Optional[Dict], Optional[Dict]]:
        """โหลด ตรวจสอบ และ Normalize ข้อมูล JSON สำหรับระบบ Plugin"""
        
        if not os.path.exists(file_path):
            logger.error(f"❌ ไม่พบไฟล์ Input: {file_path}")
            return None, None
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            context = data.get("context", {})
            payload = data.get("payload", {})

            # 1. Mandatory Fields Validation (สิ่งที่ขาดไม่ได้ใน v.5.2)
            required_context = ["user_id", "project_id", "plugin_key"]
            for field in required_context:
                if field not in context:
                    # ถ้าเป็นโหมด Dev/Test ให้ใส่ค่า Default แต่ถ้าขึ้น Production ควร Raise Error
                    logger.warning(f"⚠️ Context field '{field}' is missing. Using default.")
                    if field == "plugin_key": context[field] = "paper_research"
                    else: context[field] = 1

            # 2. Payload Validation (ตรวจสอบแหล่งที่มาข้อมูล)
            if not payload.get("input_source"):
                logger.error("❌ Payload error: 'input_source' (file path or data) is missing.")
                return None, None

            # 3. เตรียม Metadata เบื้องต้นสำหรับตาราง sources
            # เพื่อให้ Repository ทำงานง่ายขึ้น
            context["plugin_id"] = PayloadHandler._resolve_plugin_id(context["plugin_key"])

            logger.info(f"✅ Payload Loaded: Plugin={context['plugin_key']}, Source={payload['input_source']}")
            return context, payload

        except json.JSONDecodeError:
            logger.error(f"❌ รูปแบบไฟล์ JSON ไม่ถูกต้อง: {file_path}")
            return None, None
        except Exception as e:
            logger.error(f"❌ Payload Handling Error: {e}")
            return None, None

    @staticmethod
    def _resolve_plugin_id(plugin_key: str) -> int:
        """แปลง plugin_key เป็น ID (ในอนาคตควรดึงจาก DB หรือ Cache)"""
        # Mapping เบื้องต้นเพื่อให้ Logic ใน Repository ไม่พัง
        mapping = {
            "paper_research": 1,
            "kru_edtech": 2,
            "medical_research": 3
        }
        return mapping.get(plugin_key, 1)
    
class ExtractionLogger:
    """Helper สำหรับแยก Log การสกัดออกมาเป็นรายไฟล์ (Source Specific Log)"""
    def __init__(self, source_id: int, file_path: str):
        self.source_id = source_id
        # สร้างโฟลเดอร์ logs ในระดับเดียวกับที่ Plugin นั้นตั้งอยู่
        log_dir = os.path.join(os.path.dirname(file_path), "logs")
        if not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
            
        self.log_file = os.path.join(log_dir, f"source_{source_id}.log")
        self.logger = logging.getLogger(f"Extractor_Source_{source_id}")
        
        # ป้องกันการเพิ่ม handler ซ้ำซ้อน
        if not self.logger.handlers:
            fh = logging.FileHandler(self.log_file, encoding='utf-8')
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            fh.setFormatter(formatter)
            self.logger.addHandler(fh)
            self.logger.setLevel(logging.INFO)

    def info(self, message: str):
        self.logger.info(message)

    def error(self, message: str):
        self.logger.error(message)

    def warning(self, message: str):
        self.logger.warning(message)