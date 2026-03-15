import os
import logging
from typing import Any
from .pdf_processor import PDFProcessor
# from .doc_processor import DocxProcessor  # ปลดล็อกเมื่อสร้างไฟล์เสร็จ
# from .video_processor import VideoProcessor # ปลดล็อกเมื่อสร้างไฟล์เสร็จ

logger = logging.getLogger("ProcessorFactory")

class FileProcessorFactory:
    """
    Unified File Processor Factory (v.5.2)
    - เลือก Processor อัตโนมัติจากนามสกุลไฟล์
    - รองรับ PDF, DOCX, TXT และ Video (อนาคต)
    """

    @staticmethod
    def get_processor(file_path: str) -> Any:
        """
        วิเคราะห์นามสกุลไฟล์และคืนค่า Processor Instance ที่เหมาะสม
        """
        if not os.path.exists(file_path):
            logger.error(f"❌ File not found: {file_path}")
            raise FileNotFoundError(f"ไม่พบไฟล์: {file_path}")

        ext = file_path.split('.')[-1].lower()

        if ext == 'pdf':
            logger.info(f"🔍 Factory: Selected PDFProcessor for .{ext}")
            return PDFProcessor()
        
        elif ext in ['docx', 'doc']:
            # logger.info(f"🔍 Factory: Selected DocxProcessor for .{ext}")
            # return DocxProcessor()
            raise NotImplementedError("DocxProcessor กำลังอยู่ระหว่างการพัฒนา")

        elif ext in ['txt', 'md']:
            # return TextProcessor()
            raise NotImplementedError("TextProcessor กำลังอยู่ระหว่างการพัฒนา")

        elif ext in ['mp4', 'mov', 'avi', 'm4a', 'mp3']:
            # logger.info(f"🔍 Factory: Selected VideoProcessor for .{ext}")
            # return VideoProcessor()
            raise NotImplementedError("VideoProcessor สำหรับ Plugin KRU กำลังอยู่ระหว่างการพัฒนา")

        else:
            logger.error(f"❌ Unsupported file type: .{ext}")
            raise ValueError(f"ระบบยังไม่รองรับไฟล์นามสกุล .{ext}")

    @staticmethod
    def get_file_info(file_path: str) -> dict:
        """ดึงข้อมูลเบื้องต้นของไฟล์ก่อนเริ่มประมวลผล"""
        return {
            "filename": os.path.basename(file_path),
            "extension": file_path.split('.')[-1].lower(),
            "size_mb": round(os.path.getsize(file_path) / (1024 * 1024), 2)
        }