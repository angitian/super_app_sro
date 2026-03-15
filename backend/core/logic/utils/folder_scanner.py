import os
import hashlib
import json
import logging
from datetime import datetime

logger = logging.getLogger("FolderScanner")

class FolderScanner:
    def __init__(self, folder_path: str):  
        # ✅ กำหนด Path พื้นฐานสำหรับสแกนไฟล์
        self.folder_path = os.path.abspath(folder_path)
        self.allowed_extensions = {'.pdf'} 

    def scan(self, project_id=1, user_id=1):
        """
        แสกนไฟล์และคืนค่าเป็นรายการงาน (Tasks) พร้อมสร้าง/อัปเดต job_ticket.json
        """
        if not os.path.exists(self.folder_path):
            logger.error(f"❌ ไม่พบโฟลเดอร์: {self.folder_path}")
            return []

        tasks = []
        logger.info(f"🔍 กำลังแสกนไฟล์ใน: {self.folder_path}")

        for filename in os.listdir(self.folder_path):
            ext = os.path.splitext(filename)[1].lower() 
            
            if ext in self.allowed_extensions:
                file_path = os.path.join(self.folder_path, filename)
                
                # ✅ สร้าง File Hash เพื่อใช้ตรวจสอบในระบบ Resume
                try:
                    with open(file_path, "rb") as f:
                        f_hash = hashlib.md5(f.read()).hexdigest()
                except Exception as e:
                    logger.warning(f"⚠️ ไม่สามารถสร้าง Hash สำหรับ {filename}: {e}")
                    f_hash = "unknown"

                # เตรียมโครงสร้าง Task ตามมาตรฐาน Job Ticket
                tasks.append({
                    "filename": filename,
                    "full_path": file_path,
                    "file_hash": f_hash,
                    "plugin_id": 1, # Default: Research Plugin
                    "status": "pending"
                })

        # --- 🎫 ส่วนการสร้าง/อัปเดต Job Ticket (Auto-Generator) ---
        job_ticket = {
            "metadata": {
                "project_id": project_id,
                "user_id": user_id,
                "scan_time": datetime.now().isoformat(),
                "total_files": len(tasks)
            },
            "tasks": tasks
        }

        # เขียนลงไฟล์ job_ticket.json ที่ Root ของโปรเจกต์
        output_path = "job_ticket.json"
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(job_ticket, f, indent=4, ensure_ascii=False)
            logger.info(f"✅ อัปเดต {output_path} เรียบร้อย (พบ {len(tasks)} ไฟล์)")
        except Exception as e:
            logger.error(f"❌ ไม่สามารถเขียนไฟล์ job_ticket.json: {e}")
        
        # คืนค่าเพื่อให้ main.py นำไปใช้ต่อได้ทันทีโดยไม่ต้องอ่านไฟล์ซ้ำ
        return tasks