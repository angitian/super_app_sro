import logging
import asyncio
from typing import List, Dict, Any, Optional

logger = logging.getLogger("ChunkStorage")

class ChunkStorage:
    """
    [Layer 1: Database Access - Chunk Module]
    จัดการด้านการจัดเก็บก้อนเนื้อหา (Chunks), สถานะการประมวลผล, 
    และระบบหั่นย่อยเนื้อหาอัตโนมัติ (Retry with Sub-division)
    """

    def __init__(self, db_manager, user_id: int = None):
        self.db = db_manager
        self.user_id = user_id

    def _get_conn(self):
        return self.db.get_connection(user_id=self.user_id)

    async def get_chunks_for_source(self, source_id: int) -> List[Dict]:
        """
        Retrieves all chunks belonging to a specific source ID, ordered by their index.
        This is a fundamental method used by plugins to get their raw materials.
        """
        query = "SELECT * FROM res_chunks WHERE source_id = ? ORDER BY chunk_index ASC;"
        try:
            # Since this is a simple read, we can define the execution in a sync function
            # and run it in a separate thread to avoid blocking the async event loop.
            def _fetch():
                with self._get_conn() as conn:
                    rows = conn.execute(query, (source_id,)).fetchall()
                    # The row_factory set in DBManager will return dict-like rows
                    return [dict(row) for row in rows]
            
            return await asyncio.to_thread(_fetch)
        except Exception as e:
            logger.error(f"❌ Error fetching chunks for source_id {source_id}: {e}", exc_info=True)
            return []

    async def get_pending_chunks(self, project_id: int, include_stale: bool = True) -> List[Dict]:
        """
        ดึง Chunk ที่ค้างอยู่ (pending) หรือเคยล้มเหลว (failed) 
        รวมถึงก้อนที่สถานะ 'processing' ค้างไว้นานเกินไป (Stale Recovery)
        """
        if include_stale:
            # ดึง pending, failed หรือ processing ที่ค้างเกิน 30 นาที (เพื่อ Resume งานที่หลุด)
            query = """
                SELECT rc.id, rc.chunk_text as content, rc.source_id, s.project_id, rc.status
                FROM res_chunks rc
                JOIN sources s ON rc.source_id = s.id
                WHERE s.project_id = ? 
                  AND (rc.status IN ('pending', 'failed') 
                       OR (rc.status = 'processing' AND rc.created_at < datetime('now', '-30 minutes')))
                ORDER BY rc.chunk_index ASC
            """
        else:
            query = """
                SELECT rc.id, rc.chunk_text as content, rc.source_id, s.project_id, rc.status
                FROM res_chunks rc
                JOIN sources s ON rc.source_id = s.id
                WHERE s.project_id = ? AND rc.status IN ('pending', 'failed')
                ORDER BY rc.chunk_index ASC
            """
        try:
            def _fetch():
                with self._get_conn() as conn:
                    rows = conn.execute(query, (project_id,)).fetchall()
                    return [dict(row) for row in rows]
            return await asyncio.to_thread(_fetch)
        except Exception as e:
            logger.error(f"❌ get_pending_chunks Error: {e}")
            return []

    async def update_chunk_status(self, chunk_id: int, status: str, error_log: Optional[str] = None):
        """
        อัปเดตสถานะรายก้อน พร้อมระบบนับ Progress อัตโนมัติ
        หากพบปัญหา JSON Truncated จะเตรียมเข้าสู่กระบวนการ split_failed_chunk
        """
        try:
            def _update():
                with self._get_conn() as conn:
                    # 1. อัปเดตสถานะของ Chunk ปัจจุบัน
                    conn.execute(
                        "UPDATE res_chunks SET status = ?, error_log = ? WHERE id = ?",
                        (status, error_log, chunk_id)
                    )

                    # 2. หากสำเร็จ (completed) ให้ไปเพิ่มเลขหน้าไมล์ที่ตาราง sources
                    if status == 'completed':
                        row = conn.execute("SELECT source_id FROM res_chunks WHERE id = ?", (chunk_id,)).fetchone()
                        if row:
                            source_id = row['source_id']
                            conn.execute(
                                "UPDATE sources SET processed_chunks = processed_chunks + 1 WHERE id = ?",
                                (source_id,)
                            )
                            # ตรวจสอบว่าไฟล์นี้เสร็จครบทุกก้อนหรือยัง
                            conn.execute("""
                                UPDATE sources SET status = 'completed' 
                                WHERE id = ? AND processed_chunks >= total_chunks
                            """, (source_id,))
                    conn.commit()
            
            await asyncio.to_thread(_update)
        except Exception as e:
            logger.error(f"❌ update_chunk_status Error: {e}")

    async def split_failed_chunk(self, chunk_id: int, error_log: Optional[str] = None) -> bool:
        """
        [v.6.1.0 Robust System] 
        หั่น Chunk ที่พัง (JSON Truncated) ให้เล็กลงครึ่งหนึ่งและบันทึกเป็นก้อนใหม่
        เพื่อลดภาระ AI ในการสกัด SRO รอบที่สอง
        """
        try:
            def _split():
                with self._get_conn() as conn:
                    # 1. ดึงเนื้อหาที่พังออกมา
                    row = conn.execute("SELECT source_id, chunk_text, chunk_index FROM res_chunks WHERE id = ?", (chunk_id,)).fetchone()
                    if not row: return False
                    
                    source_id = row['source_id']
                    original_text = row['chunk_text']
                    original_index = row['chunk_index']

                    # 2. คำนวณจุดตัด (หาจุดตัดที่เป็นช่องว่างใกล้จุดกึ่งกลางที่สุด)
                    mid = len(original_text) // 2
                    split_pos = original_text.find(' ', mid)
                    if split_pos == -1: split_pos = mid

                    part1 = original_text[:split_pos].strip()
                    part2 = original_text[split_pos:].strip()

                    # 3. บันทึกก้อนย่อย 2 ก้อนใหม่ (ใช้ Index ย่อยเพื่อรักษาลำดับ)
                    conn.execute("INSERT INTO res_chunks (source_id, chunk_index, chunk_text, status) VALUES (?, ?, ?, 'pending')",
                                 (source_id, original_index + 0.1, part1))
                    conn.execute("INSERT INTO res_chunks (source_id, chunk_index, chunk_text, status) VALUES (?, ?, ?, 'pending')",
                                 (source_id, original_index + 0.2, part2))

                    # 4. เปลี่ยนสถานะ Chunk เดิมเป็น 'splitted' และบันทึก Log
                    conn.execute("UPDATE res_chunks SET status = 'splitted', error_log = ? WHERE id = ?", (error_log, chunk_id))
                    
                    # 5. เพิ่มจำนวน Total Chunks ในตารางหลัก
                    conn.execute("UPDATE sources SET total_chunks = total_chunks + 1 WHERE id = ?", (source_id,))
                    
                    conn.commit()
                    logger.info(f"✂️ Chunk {chunk_id} ถูกหั่นย่อยเป็น 2 ส่วนเนื่องจาก JSON พัง")
                    return True
            
            return await asyncio.to_thread(_split)
        except Exception as e:
            logger.error(f"❌ split_failed_chunk Error: {e}")
            return False

    async def save_chunks(self, source_id: int, chunks: List[str]):
        """
        บันทึกรายการ Chunk ใหม่ลงฐานข้อมูล (แทนที่ของเดิมทั้งหมดสำหรับ Source นี้)
        """
        def _save():
            try:
                with self._get_conn() as conn:
                    # ลบ chunks เก่าของ source_id นี้ (ป้องกันข้อมูลซ้ำซ้อน)
                    conn.execute("DELETE FROM res_chunks WHERE source_id = ?", (source_id,))
                    
                    # บันทึกก้อนใหม่
                    for i, text in enumerate(chunks):
                        conn.execute(
                            "INSERT INTO res_chunks (source_id, chunk_index, chunk_text, status) VALUES (?, ?, ?, 'pending')",
                            (source_id, i, text)
                        )
                    
                    # อัปเดต total_chunks ของไฟล์ในตาราง sources
                    conn.execute(
                        "UPDATE sources SET total_chunks = ?, processed_chunks = 0, status = 'processing' WHERE id = ?",
                        (len(chunks), source_id)
                    )
                    conn.commit()
            except Exception as e:
                logger.error(f"❌ save_chunks Error: {e}")
                raise e
        return await asyncio.to_thread(_save)