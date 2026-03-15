import logging
import os
import sys
from datetime import datetime

def setup_custom_logger(name: str):
    """
    ระบบ Logger กลางสำหรับ Research Thinking OS v.5.1
    - บันทึกลงไฟล์ใน backend/logs/แยกตามวัน
    - แสดงผลที่หน้าจอ Console
    - รองรับ UTF-8 สำหรับภาษาไทย
    """
    
    # 1. สร้างโฟลเดอร์เก็บ Log ถ้ายังไม่มี
    log_dir = os.path.join("backend", "logs")
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    logger = logging.getLogger(name)
    
    # ป้องกันการสร้าง Handler ซ้ำซ้อนถ้ามีการเรียกใช้หลายครั้ง
    if not logger.handlers:
        logger.setLevel(logging.INFO)

        # 2. File Handler: บันทึกละเอียดลงไฟล์ (UTF-8)
        today = datetime.now().strftime("%Y-%m-%d")
        log_file = os.path.join(log_dir, f"research_{today}.log")
        
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_formatter = logging.Formatter(
            '%(asctime)s - [%(name)s] - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(file_formatter)

        # 3. Console Handler: แสดงหน้าจอ (ใช้สีหรือรูปแบบที่อ่านง่าย)
        console_handler = logging.StreamHandler(sys.stdout)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - [%(name)s] %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)

        # เพิ่ม Handlers เข้ากับ Logger
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger