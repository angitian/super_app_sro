import hashlib
import os
import logging
from typing import Optional
# --- 🔌 Import PDFService (ตัวใหม่ที่ปรับปรุงแล้ว) ---
from backend.core.logic.utils.pdf_service import PDFService 

logger = logging.getLogger("StorageHandler")

class StorageHandler:
    def __init__(self, repository):
        self.repo = repository
        # ✅ เรียกใช้ PDFService พร้อมตั้งค่า Chunk ก้อนใหญ่ตามที่คุณต้องการ
        self.pdf_service = PDFService(max_chars=3500, overlap=500)

    # ✅ เพิ่มฟังก์ชันนี้เข้าไป
    def calculate_file_hash(self, file_path: str) -> str:
        """คำนวณ Hash ของไฟล์เพื่อเช็ค Deduplication"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    async def process_and_store(self, file_path: str, project_id: int, plugin_id: int) -> Optional[int]:
        try:
            # 1. 🔍 Deduplication (Hash)
            file_hash = self.calculate_file_hash(file_path)
            existing_source = await self.repo.find_source_by_hash(project_id, file_hash)
            if existing_source:
                return existing_source['id']

            # 2. 📖 สกัด Text ด้วย PDFService (v.เก่าที่ปรับปรุงแล้ว)
            # ไม่ใช้ f.read() แบบ Binary แล้ว แต่ใช้ Service อ่าน Text จริงๆ
            raw_text = self.pdf_service.read_pdf_text(file_path)
            if not raw_text.strip():
                logger.error(f"❌ ไม่สามารถสกัดข้อความจาก: {file_path}")
                return None

            # 3. 📦 Smart Chunking (ก้อนใหญ่ 6,000 ตัวอักษร)
            chunks = self.pdf_service.chunk_text(raw_text)

            # 4. 📝 Register Source ใน Core DB
            context = {"project_id": project_id, "user_id": 1, "plugin_id": plugin_id}
            metadata = {"filename": os.path.basename(file_path), "size": os.path.getsize(file_path)}
            source_id = await self.repo.save_source(context, metadata, file_hash)

            # 5. 💾 บันทึก Binary BLOB ลง Plugin DB
            for idx, chunk_content in enumerate(chunks):
                binary_blob = chunk_content.encode('utf-8')
                await self.repo.save_res_chunk(
                    source_id=source_id,
                    index=idx,
                    binary_blob=binary_blob,
                    char_count=len(chunk_content)
                )

            # 6. ✅ Update Status
            await self.repo.update_source_status(source_id, 'chunked')
            logger.info(f"✅ [Source {source_id}] Ready with {len(chunks)} large chunks (6k).")
            return source_id

        except Exception as e:
            logger.error(f"❌ StorageHandler Error: {e}")
            return None