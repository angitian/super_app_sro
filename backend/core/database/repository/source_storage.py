import json
import logging
import os
import hashlib
from typing import List, Dict, Any, Optional

logger = logging.getLogger("SourceStorage")

class SourceStorage:
    """
    [Layer 1: Database Access - Source Module]
    จัดการด้านความคงทนของข้อมูลไฟล์ (Sources), Metadata และการทำ Deduplication
    """

    def __init__(self, db_manager, user_id: int = None):
        self.db = db_manager
        self.user_id = user_id

    def _get_conn(self):
        """ดึงการเชื่อมต่อฐานข้อมูลตาม User ID"""
        return self.db.get_connection(user_id=self.user_id)

    async def save_source(self, job_data: Dict[str, Any], first_page_text: str = "") -> int:
        """
        บันทึกแหล่งข้อมูลใหม่ พร้อมคัดแยกประเภทและจองแถว Metadata (v.6.1.0)
        รองรับการทำงานร่วมกับ DocClassifier และระบบหั่น Chunk
        """
        metadata = job_data.get('metadata', {})
        payload = job_data.get('payload', {})
        
        # 1. 🔥 การคัดแยกประเภทเอกสาร (Classification)
        # หากยังไม่มี plugin_id ให้ใช้ DocClassifier วิเคราะห์จากเนื้อหาหน้าแรก
        if not metadata.get('plugin_id'):
            try:
                from backend.core.logic.utils.doc_classifier import DocClassifier
                # ค้นหา ai_service จาก job_data หรือระบบส่วนกลาง
                ai_service = job_data.get('ai_service')
                
                if ai_service and first_page_text:
                    classifier = DocClassifier(ai_service)
                    classification = await classifier.classify_document(first_page_text)
                    metadata['plugin_id'] = classification['plugin_id']
                    metadata['doc_type'] = classification['doc_type']
                else:
                    # Default เป็น Generic Plugin (2) หากวิเคราะห์ไม่ได้
                    metadata['plugin_id'] = 2
                    metadata['doc_type'] = 'general_doc'
                    logger.warning("⚠️ ไม่พบ ai_service หรือเนื้อหาหน้าแรก: ใช้ Generic Plugin เป็นค่าเริ่มต้น")
            except Exception as e:
                logger.error(f"❌ Classification Error: {e}")
                metadata['plugin_id'] = 2

        file_hash = metadata.get('file_hash') or payload.get('file_hash')
        file_name = metadata.get('file_name') or payload.get('filename')

        if not file_hash:
            logger.error("❌ ไม่สามารถบันทึกได้เนื่องจากไม่มี file_hash")
            return 0

        # 2. SQL สำหรับการบันทึกข้อมูลพื้นฐานของไฟล์
        query = """
            INSERT INTO sources (
                project_id, plugin_id, file_hash, filename, 
                metadata_json, total_chunks, processed_chunks, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        try:
            with self._get_conn() as conn:
                # 3. Deduplication: ตรวจสอบว่าเคยประมวลผลไฟล์นี้ในโปรเจกต์นี้หรือยัง
                existing = await self.find_source_by_hash(metadata.get('project_id', 1), file_hash)
                if existing:
                    logger.info(f"⏭️ พบไฟล์เดิมในระบบ (ID: {existing['id']}) ข้ามการบันทึกใหม่")
                    return existing['id']

                # 4. บันทึกข้อมูลลงตาราง sources
                cursor = conn.execute(query, (
                    metadata.get('project_id', 1),
                    metadata.get('plugin_id'),
                    file_hash,
                    file_name,
                    json.dumps(metadata, ensure_ascii=False),
                    payload.get('total_chunks', 0),
                    0,
                    'pending'
                ))
                source_id = cursor.lastrowid
                
                # 5. จองแถวในตารางเฉพาะของแต่ละ Plugin (Phase 2 Preparation)
                p_id = int(metadata.get('plugin_id', 2))
                if p_id == 1:
                    conn.execute("INSERT INTO res_papers (source_id, file_hash, status) VALUES (?, ?, 'pending')", 
                                 (source_id, file_hash))
                    logger.info(f"🆕 ลงทะเบียนไฟล์ในระบบวิจัย (res_papers) เรียบร้อย")
                elif p_id == 2:
                    conn.execute("INSERT INTO gen_documents (source_id, file_hash, status) VALUES (?, ?, 'pending')", 
                                 (source_id, file_hash))
                
                # 6. บันทึก Chunks ดิบ (เรียกใช้ผ่าน conn เดียวกันเพื่อความปลอดภัยของ Transaction)
                chunks = payload.get('chunks', [])
                if chunks:
                    chunk_query = "INSERT INTO res_chunks (source_id, chunk_index, chunk_text, status) VALUES (?, ?, ?, 'pending')"
                    data = [(source_id, i, text) for i, text in enumerate(chunks)]
                    conn.executemany(chunk_query, data)
                
                conn.commit()
                return source_id
                
        except Exception as e:
            logger.error(f"❌ save_source Critical Error: {e}")
            return 0

    async def find_source_by_hash(self, project_id: int, file_hash: str) -> Optional[Dict]:
        """ค้นหาไฟล์เดิมตาม Hash"""
        query = "SELECT id, status, total_chunks, processed_chunks FROM sources WHERE project_id = ? AND file_hash = ?"
        with self._get_conn() as conn:
            row = conn.execute(query, (project_id, file_hash)).fetchone()
            return dict(row) if row else None

    async def update_source_status(self, source_id: int, status: str):
        """อัปเดตสถานะหลักของไฟล์ (pending -> completed/failed)"""
        query = "UPDATE sources SET status = ? WHERE id = ?"
        try:
            with self._get_conn() as conn:
                conn.execute(query, (status, source_id))
                conn.commit()
        except Exception as e:
            logger.error(f"❌ update_source_status Error: {e}")

    async def update_source_processing_log(self, source_id: int, log_message: str):
        """บันทึก Log การทำงานของไฟล์"""
        query = "UPDATE sources SET processing_log = ? WHERE id = ?"
        try:
            with self._get_conn() as conn:
                conn.execute(query, (log_message, source_id))
                conn.commit()
        except Exception as e:
            logger.error(f"❌ update_source_processing_log Error: {e}")