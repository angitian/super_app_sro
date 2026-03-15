# backend/plugins/research/loader.py

import os
import hashlib
import logging
import pdfplumber
import docx
import pandas as pd
import warnings
from typing import List, Dict, Any
from concurrent.futures import ProcessPoolExecutor

# ตั้งค่า Logger ให้แสดงผลเฉพาะข้อมูลสำคัญ
logger = logging.getLogger("Pipeline")

class UniversalLoader:
    def __init__(self):
        # รองรับนามสกุลไฟล์ตามที่กำหนดใน Blueprint
        self.supported_extensions = {'.pdf', '.docx', '.csv', '.xlsx', '.xls', '.txt'}

    def get_file_hash(self, file_path: str) -> str:
        """สร้าง MD5 Hash แบบ Chunk-based เพื่อประหยัด Memory สำหรับไฟล์ใหญ่"""
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        return hasher.hexdigest()

    def extract_text(self, file_path: str) -> str:
        """ตรรกะสกัดข้อความแบบ Robust (รันภายใน Worker)"""
        # ปิด Warning ภายใน Worker เพื่อไม่ให้ Log รก
        warnings.filterwarnings("ignore", category=FutureWarning)
        
        ext = os.path.splitext(file_path)[1].lower()
        filename = os.path.basename(file_path)
        try:
            content = ""
            if ext == '.pdf':
                text_parts = []
                with pdfplumber.open(file_path) as pdf:
                    for page in pdf.pages:
                        extracted = page.extract_text()
                        if extracted:
                            text_parts.append(extracted)
                content = "\n".join(text_parts)

            elif ext == '.docx':
                doc = docx.Document(file_path)
                content = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])

            elif ext in ['.csv', '.xlsx', '.xls']:
                df = pd.read_csv(file_path) if ext == '.csv' else pd.read_excel(file_path)
                df = df.dropna(how='all').dropna(axis=1, how='all')
                content = f"Table Data from {filename}:\n{df.to_string(index=False)}"

            elif ext == '.txt':
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                except Exception:
                    with open(file_path, 'r', encoding='latin-1', errors='ignore') as f:
                        content = f.read()

            # คืนค่าพร้อมระบุแหล่งที่มาเพื่อให้ AI ใช้ประเมินความน่าเชื่อถือ (Confidence Scorer)
            return content.strip()
            
        except Exception as e:
            return ""

    def process_all_in_parallel(self, folder_path: str) -> List[Dict[str, Any]]:
        """ใช้ ProcessPoolExecutor รุมสกัดข้อความพร้อมกันทุก Core"""
        if not os.path.exists(folder_path):
            logger.warning(f"⚠️ ไม่พบโฟลเดอร์: {folder_path}")
            return []

        files = [
            os.path.join(folder_path, f) for f in os.listdir(folder_path) 
            if os.path.splitext(f)[1].lower() in self.supported_extensions
        ]
        
        if not files:
            return []

        results = []
        # ใช้ ProcessPoolExecutor เพื่อกระจายงานไปยัง CPU ทุกคอร์
        # 
        with ProcessPoolExecutor() as executor:
            contents = list(executor.map(self.extract_text, files))

        # รวบรวมผลลัพธ์และทำ Idempotent Check
        for file_path, content in zip(files, contents):
            if content:
                results.append({
                    "filename": os.path.basename(file_path),
                    "file_hash": self.get_file_hash(file_path),
                    "content": content
                })
        
        logger.info(f"✅ สกัดข้อความสำเร็จ {len(results)} ไฟล์ (ใช้ระบบ Multi-core)")
        return results