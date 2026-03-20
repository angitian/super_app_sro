import os
import logging
import hashlib
from contextlib import contextmanager
from typing import Optional, List

from dotenv import load_dotenv

try:
    from sqlcipher3 import dbapi2 as sqlite
    HAS_CIPHER = True
except ImportError:
    import sqlite3 as sqlite
    HAS_CIPHER = False
    logging.warning("⚠️ SQLCipher not found. Running in Standard SQLite mode.")

from .schema import CoreSchema
# --- THIS IS THE FIX ---
# Manually import all plugin schemas that need to be created in a user DB.
from backend.plugins.research.schema import ResearchSchema
from backend.plugins.full_research.schema import FullResearchSchema
# ------------------------

logger = logging.getLogger("DBConnection")


class DBConnection:
    def __init__(self, base_data_dir: str = "data"):
        load_dotenv()
        self.base_dir = os.path.abspath(base_data_dir)
        self.master_path = os.path.join(self.base_dir, "master_vault.db")
        self.users_dir = os.path.join(self.base_dir, "users")
        #self.master_key = os.getenv("SRO_MASTER_KEY", "your_default_strong_key_here")
        self._ensure_master_exists()

    @property
    def master_key(self) -> str:
        """Loads the master key just-in-time from environment variables."""
        # ต้อง import os ที่นี่อีกครั้ง หรือ import ไว้บนสุดของไฟล์
        import os
        return os.getenv("SRO_MASTER_KEY", "your_default_strong_key_here")

    def _get_user_key(self, user_id: Optional[int]) -> str:
        if not user_id:
            return self.master_key
        seed = f"{self.master_key}:{user_id}".encode()
        return hashlib.sha256(seed).hexdigest()

    # แก้ไขฟังก์ชัน get_connection ใน connection.py
@contextmanager
def get_connection(self, user_id: Optional[int] = None):
    """Gets a connection to the master database using a SINGLE MASTER KEY."""
    conn = None # Fix: Initialize conn to None
    target_path = self.master_path
    
    try:
        is_new_db = not os.path.exists(target_path)
        conn = sqlite.connect(target_path, timeout=120.0)
        conn.row_factory = sqlite.Row
        cursor = conn.cursor()

        if HAS_CIPHER:
            # ใช้ Master Key เพียงอย่างเดียวสำหรับ Master DB
            key = self.master_key 
            # แนะนำให้ใช้ Key แบบ String ปกติ หรือ x'hex' ให้แน่นอน
            cursor.execute(f"PRAGMA key = '{key}';") 
            cursor.execute("SELECT count(*) FROM sqlite_master;") # Test the key

        if is_new_db:
            logger.info(f"🏗️ Initializing NEW Master DB: {os.path.basename(self.master_path)}")
            # รวม Schema ทั้งหมดเข้าด้วยกัน
            all_queries = CoreSchema.get_master_queries() + \
                          CoreSchema.get_user_queries() + \
                          ResearchSchema.get_queries() + \
                          FullResearchSchema.get_queries()

            for query in all_queries:
                if query.strip():
                    cursor.execute(query.strip())
            conn.commit()
            logger.info(f" -> Schema creation complete.")
                
        yield conn
    except Exception as e:
        # หากเกิดปัญหาเรื่อง Key ให้แจ้งเตือนชัดเจน
        if "is not a database" in str(e):
             logger.error("❌ Key Mismatch! Please check SRO_MASTER_KEY or delete master_vault.db to reset.")
        raise
    finally:
        if conn:
            conn.close()

db_manager = DBConnection()
