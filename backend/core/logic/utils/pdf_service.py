import re
import fitz  # ✅ ใช้ PyMuPDF (fitz)
import logging
import os
import hashlib
from typing import List, Dict, Any

logger = logging.getLogger("PDFService")

class PDFService:
    def __init__(self, max_chars: int = 1500, overlap: int = 300):
        self.max_chars = max_chars
        self.overlap = overlap

    def read_pdf_text(self, file_path: str) -> str:
        """สกัด Text ทั้งหมดจาก PDF โดยใช้ fitz"""
        text = ""
        try:
            with fitz.open(file_path) as doc:
                for page in doc:
                    page_text = page.get_text("text") or ""
                    text += page_text + "\n\n"
        except Exception as e:
            logger.error(f"❌ PDF Read Error (fitz): {e}")
        return text

    def chunk_text(self, text: str) -> List[str]:
        """หั่นเนื้อหาเป็นก้อนเล็กลง เพื่อให้ AI สกัด P-Value ได้แม่นยำขึ้น"""
        if not text: return []
        
        # ล้างช่องว่างส่วนเกิน
        text = re.sub(r'\n{3,}', '\n\n', text)
        paragraphs = text.split('\n\n')
        
        chunks = []
        current_chunk = ""
        
        for para in paragraphs:
            para = para.strip()
            if not para: continue
            
            # ตรวจสอบขนาด: ถ้าใส่เพิ่มแล้วไม่เกิน max_chars ให้ใส่ต่อ
            if len(current_chunk) + len(para) + 2 <= self.max_chars:
                current_chunk += para + "\n\n"
            else:
                # บันทึก Chunk เดิม
                if current_chunk:
                    chunks.append(current_chunk.strip())
                
                # เริ่มต้น Chunk ใหม่ (อาจจะมีการทำ Overlap ได้ที่นี่หากต้องการความละเอียดสูง)
                current_chunk = para + "\n\n"
                
        if current_chunk:
            chunks.append(current_chunk.strip())
            
        return chunks

    # ✅ เพิ่มฟังก์ชันนี้เพื่อรองรับการทำงานขนานใน v.5.9
    def get_job_summary(self, file_path: str, project_id: int) -> Dict[str, Any]:
        """สกัดข้อมูลพร้อมลดขนาดข้อความหน้าแรกเพื่อให้ระบบเสถียรขึ้น"""
        raw_text = self.read_pdf_text(file_path)
        chunks = self.chunk_text(raw_text)
        
        first_page_text = ""
        try:
            with fitz.open(file_path) as doc:
                if len(doc) > 0:
                    # ✅ ลดลงเหลือ 1500 เพื่อให้ Classifier ประมวลผลได้รวดเร็ว
                    first_page_text = doc[0].get_text("text")[:1500]
                    first_page_text = " ".join(first_page_text.split())
        except Exception as e:
            logger.warning(f"⚠️ สกัดหน้าแรกเพื่อคัดแยกประเภทไม่ได้: {e}")

        return {
            "metadata": {
                "project_id": project_id,
                "file_name": os.path.basename(file_path),
                "file_hash": self._generate_hash(file_path),
                "doc_type": None
            },
            "payload": {
                "chunks": chunks,
                "total_chunks": len(chunks)
            },
            "first_page_text": first_page_text
        }

    def _generate_hash(self, file_path: str) -> str:
        """สร้าง MD5 Hash เพื่อตรวจสอบความซ้ำซ้อนของไฟล์"""
        hasher = hashlib.md5()
        with open(file_path, "rb") as f:
            hasher.update(f.read())
        return hasher.hexdigest()
    
    def extract_full_text(self, file_path: str) -> str:
        """ดึงข้อความทั้งหมดจาก PDF โดยใช้ fitz"""
        import fitz
        text = ""
        with fitz.open(file_path) as doc:
            for page in doc:
                text += page.get_text()
        return text