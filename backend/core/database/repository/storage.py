import logging
import asyncio
from typing import List, Dict, Any, Optional

# ✅ 1. Import Modules ใหม่ที่แยกไฟล์ออกมา
# มั่นใจว่าไฟล์เหล่านี้อยู่ในโฟลเดอร์เดียวกัน
from .source_storage import SourceStorage
from .chunk_storage import ChunkStorage
from .stats_storage import StatsStorage

logger = logging.getLogger("StorageRepositoryHub")

class StorageRepository:
    """
    [V2 - Refactored Hub
    This class acts as a central hub, forwarding calls to specialized storage modules.
    It has been updated to support the new plugin-based architecture.
    """

    def __init__(self, db_manager: Any, user_id: int = None):
        self.db = db_manager
        self.user_id = user_id
        self.ai_service = None  # ✅ รองรับการตั้งค่าจาก main.py
        
        # ✅ 2. สร้าง Instance ของหน่วยงานย่อย
        self._source_mod = SourceStorage(db_manager, user_id)
        self._chunk_mod = ChunkStorage(db_manager, user_id)
        self._stats_mod = StatsStorage(db_manager, user_id)
        
        # ✅ 3. ล็อคชื่อ storage เพื่อให้โค้ดเก่าเรียกใช้ได้โดยไม่พัง
        self.storage = self

    # --- 🛡️ Section 1: Source & File Management (Forward ไป SourceStorage) ---

    async def save_source(self, project_id: int, user_id: int, file_info: Dict[str, Any]) -> Optional[int]:
        """
        [UPDATED] Forwards the call to the new save_source method in SourceStorage.
        """
        return await self._source_mod.save_source(project_id, user_id, file_info)

    async def get_pending_sources(self, project_id: int) -> List[Dict]:
        """
        [NEW] Forwards the call to the new get_pending_sources method in SourceStorage.
        """
        return await self._source_mod.get_pending_sources(project_id)

    async def find_source_by_hash(self, project_id: int, file_hash: str) -> Optional[Dict]:
        return await self._source_mod.find_source_by_hash(project_id, file_hash)

    async def update_source_processing_log(self, source_id: int, log_message: str):
        # Assuming SourceStorage has this method, if not, it needs to be added.
        if hasattr(self._source_mod, 'update_source_processing_log'):
            return await self._source_mod.update_source_processing_log(source_id, log_message)
        logger.warning("Attempted to call 'update_source_processing_log' which is not defined in SourceStorage.")
        return None

    async def update_source_status(self, source_id: int, status: str, error_msg: Optional[str] = None):
        """Forwards the call to the update_source_status method in SourceStorage."""
        return await self._source_mod.update_source_status(source_id, status, error_msg)

    # --- 📦 Section 2: Chunk & Status Management (Forward ไป ChunkStorage) ---
    async def get_chunks_for_source(self, source_id: int) -> List[Dict]:
        """Forwards the call to the get_chunks_for_source method in ChunkStorage."""
        return await self._chunk_mod.get_chunks_for_source(source_id)


    async def get_pending_chunks(self, project_id: int) -> List[Dict]:
        return await self._chunk_mod.get_pending_chunks(project_id)

    async def update_chunk_status(self, chunk_id: int, status: str, error_log: Optional[str] = None):
        return await self._chunk_mod.update_chunk_status(chunk_id, status, error_log)

    async def split_failed_chunk(self, chunk_id: int):
        """✅ ระบบใหม่: หั่นย่อย Chunk เมื่อ AI พ่น JSON ไม่จบ"""
        return await self._chunk_mod.split_failed_chunk(chunk_id)

    async def save_chunks(self, source_id: int, chunks: List[str]):
        """บันทึกรายการ Chunk ใหม่ลงฐานข้อมูล"""
        return await self._chunk_mod.save_chunks(source_id, chunks)

    # --- 🧬 Section 3: Statistical Context (Forward ไป StatsStorage) ---

    async def save_experimental_context(self, *args, **kwargs):
        """✅ ระบบใหม่: ส่งต่อไปทำความสะอาดค่า p-value และ n-value อัตโนมัติ"""
        return await self._stats_mod.save_experimental_context(*args, **kwargs)

    # --- ⚙️ Section 4: Core Execution (คำสั่ง SQL ทั่วไป) ---

    async def execute(self, sql: str, params: tuple = ()):
        def _run():
            try:
                with self.db.get_connection(user_id=self.user_id) as conn:
                    cursor = conn.execute(sql, params)
                    upper_sql = sql.strip().upper()

                    # ✅ แก้ไข: เพิ่ม PRAGMA เพื่อให้เช็ค Schema ได้ไม่พัง
                    if upper_sql.startswith("SELECT") or upper_sql.startswith("PRAGMA"):
                        return [dict(row) for row in cursor.fetchall()]

                    conn.commit()
                    return cursor.lastrowid
            except Exception as e:
                logger.error(f"❌ Storage Hub SQL Error: {e}")
                raise e
        return await asyncio.to_thread(_run)

# ... โค้ด StorageRepository เดิมของคุณ ...

class MasterRepository:
    """
    [Hub Layer ศูนย์รวม Repository ทั้งหมด
    ทำหน้าที่เป็นทางเข้าหลักสำหรับระบบ Intelligence
    """
    def __init__(self, db_manager, user_id: int = 1):
        self.db_manager = db_manager
        self.user_id = user_id

        # เชื่อมต่อ Storage Hub (ตัว StorageRepository ด้านบน)
        from .storage import StorageRepository # import ภายในเพื่อกัน Circular
        self.storage = StorageRepository(db_manager, user_id)

        # เชื่อมต่อ Repository ส่วนอื่นๆ
        from .knowledge import KnowledgeRepository
        from .insight import InsightRepository
        from .governance import GovernanceRepository

        self.knowledge = KnowledgeRepository(db_manager, user_id)
        self.insight = InsightRepository(db_manager, user_id)
        self.governance = GovernanceRepository(db_manager, user_id)

    def get_connection(self):
        return self.db_manager.get_connection(user_id=self.user_id)

    # ในไฟล์ insight.py (คลาส InsightRepository)
async def get_project_clusters(self, project_id: int) -> List[Dict]:
    """ดึงกลุ่มความรู้ (Clusters) จากตาราง Standardized"""
    query = """
        SELECT standard_name as cluster_name,
               GROUP_CONCAT(raw_name, ', ') as members
        FROM res_entity_map
        WHERE project_id = ?
        GROUP BY standard_name
        HAVING COUNT(raw_name) > 1
    """
    # ✅ เรียกผ่าน storage.execute ของ Hub
    return await self.db.execute(query, (project_id,))

async def get_entity_causal_roles(self, project_id: int) -> List[Dict]:
    """ดึงบทบาทต้นน้ำ/ปลายน้ำ จากคอลัมน์ category (Schema v.5.2)"""
    query = """
        SELECT DISTINCT standard_name as name,
               category as role
        FROM res_entity_map
        WHERE project_id = ?
          AND category IN ('upstream', 'outcome', 'mechanism')
    """
    return await self.db.execute(query, (project_id,))
