import json
import logging
import sqlite3
from typing import List, Dict, Any, Optional

logger = logging.getLogger("SourceStorage")

class SourceStorage:
    """
    [V2 - Refactored]
    Handles data persistence for the 'sources' table.
    """

    def __init__(self, db_manager: Any, user_id: int = None):
        self.db = db_manager
        self.user_id = user_id

    def _get_conn(self):
        return self.db.get_connection(user_id=self.user_id)

    async def save_source(self, project_id: int, user_id: int, file_info: Dict[str, Any]) -> Optional[int]:
        file_hash = file_info.get('file_hash')
        if not file_hash:
            logger.error("❌ Cannot save source: 'file_hash' is missing from file_info.")
            return None

        existing_source = await self.find_source_by_hash(project_id, file_hash)
        if existing_source:
            logger.info(f"⏭️ Source with hash {file_hash} already exists (ID: {existing_source['id']}). Skipping registration.")
            return existing_source['id']

        query = """
        INSERT INTO sources (
            project_id, user_id, file_hash, filename, file_path, 
            category, status, metadata_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """
        
        try:
            with self._get_conn() as conn:
                params = (
                    project_id, user_id, file_hash,
                    file_info.get('filename'), file_info.get('full_path'),
                    file_info.get('category'), 'pending_extraction',
                    json.dumps({'scan_time': file_info.get('scan_time')})
                )
                cursor = conn.execute(query, params)
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"❌ Critical error in save_source for file '{file_info.get('filename')}': {e}", exc_info=True)
            return None

    async def get_pending_sources(self, project_id: int) -> List[Dict]:
        query = "SELECT * FROM sources WHERE project_id = ? AND status NOT IN ('completed', 'failed', 'error');"
        try:
            with self._get_conn() as conn:
                # ไม่จำเป็นต้องตั้งค่า row_factory ที่นี่แล้ว
                rows = conn.execute(query, (project_id,)).fetchall()
                # conn.row_factory ที่ตั้งค่าใน connection.py จะแปลงเป็น dict ให้เราเอง
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Error fetching pending sources for project_id {project_id}: {e}", exc_info=True)
            return []

    async def get_all_sources(self, project_id: int) -> List[Dict]:
        """ดึงไฟล์ทั้งหมดในโปรเจกต์ ไม่ว่าจะสถานะใดก็ตาม เพื่อโชว์ใน Sidebar"""
        query = "SELECT * FROM sources WHERE project_id = ? ORDER BY id DESC"
        try:
            with self._get_conn() as conn:
                rows = conn.execute(query, (project_id,)).fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Error fetching all sources for project_id {project_id}: {e}")
            return []
        
    async def find_source_by_hash(self, project_id: int, file_hash: str) -> Optional[Dict]:
        query = "SELECT * FROM sources WHERE project_id = ? AND file_hash = ?"
        with self._get_conn() as conn:
            # ไม่จำเป็นต้องตั้งค่า row_factory ที่นี่แล้ว
            row = conn.execute(query, (project_id, file_hash)).fetchone()
            return row if row else None

    async def update_source_status(self, source_id: int, status: str, error_msg: Optional[str] = None):
        query = "UPDATE sources SET status = ?, error_msg = ? WHERE id = ?"
        try:
            with self._get_conn() as conn:
                conn.execute(query, (status, error_msg, source_id))
                conn.commit()
        except Exception as e:
            logger.error(f"❌ Error updating source status for source_id {source_id}: {e}")

    async def get_failed_chunks_count(self, project_id: int) -> int:
        """นับจำนวน Chunk ที่พัง เพื่อโชว์แจ้งเตือนใน Dashboard"""
        query = """
            SELECT COUNT(*) FROM res_chunks rc
            JOIN sources s ON rc.source_id = s.id
            WHERE s.project_id = ? AND rc.status = 'failed'
        """
        with self._get_conn() as conn:
            return conn.execute(query, (project_id,)).fetchone()[0]