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

    @contextmanager
    def get_connection(self, user_id: Optional[int] = None):
        """Gets a connection to the master database."""
        conn = None
        # The following line is not needed anymore
        # os.makedirs(self.users_dir, exist_ok=True)

        is_user_request = user_id is not None
        target_path = self.master_path
        
        try:
            is_new_db = not os.path.exists(target_path)
            conn = sqlite.connect(target_path, timeout=120.0)
            conn.row_factory = sqlite.Row
            cursor = conn.cursor()

            if HAS_CIPHER:
                try:
                    key = self._get_user_key(user_id)
                    cursor.execute(f"PRAGMA key = \"x'{key}'\";")
                    cursor.execute("SELECT count(*) FROM sqlite_master;") # Test the key
                except sqlite.DatabaseError as e:
                    logger.error(f"❌ Database decryption failed for {os.path.basename(target_path)}: {e}")
                    logger.warning("🔑 Possible SRO_MASTER_KEY mismatch detected! Database might be encrypted with a different key.")
                    # Handle the case where the database exists but cannot be decrypted.
                    # You might want to add a mechanism to reset the database here.
                    raise  # Re-raise the exception to prevent further operations

            if is_new_db:
                logger.info(f"🏗️ Initializing NEW Master DB: {os.path.basename(self.master_path)}")
                all_queries = []
                all_queries = CoreSchema.get_master_queries() + CoreSchema.get_user_queries()

                if all_queries:
                    for query in all_queries:
                        cursor.execute(query.strip())
                    conn.commit()
                    logger.info(f"  -> Schema creation complete with {len(all_queries)} queries.")
                    
            # The following lines are not needed anymore
            #if is_user_request and os.path.exists(self.master_path):
            
            yield conn
        except Exception as e:
            logger.error(f"❌ DB Access Error ({os.path.basename(target_path)}): {e}", exc_info=True)
            raise
        finally:
            if conn:
                conn.close()

    def _ensure_master_exists(self):
        if not os.path.exists(self.master_path):
            logger.info("Master DB not found, creating...")
            with self.get_connection(): # Will use master queries by default
                pass
            logger.info("Master DB created successfully.")

db_manager = DBConnection()
