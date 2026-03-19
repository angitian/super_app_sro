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
        os.makedirs(self.users_dir, exist_ok=True)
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
        """
        [V4 - Simplified]
        Gets a connection. If the DB is new, it now creates ALL schemas
        (Core + all imported plugin schemas) automatically.
        The 'initial_queries' argument is no longer needed.
        """
        conn = None
        is_user_request = user_id is not None
        target_path = os.path.join(self.users_dir, f"user_{user_id}.db") if is_user_request else self.master_path
        
        try:
            is_new_db = not os.path.exists(target_path)
            conn = sqlite.connect(target_path, timeout=120.0)
            conn.row_factory = sqlite.Row
            cursor = conn.cursor()

            if HAS_CIPHER:
                key = self._get_user_key(user_id)
                try:
                    cursor.execute(f"PRAGMA key = \"x'{key}'\";")
                    cursor.execute("SELECT count(*) FROM sqlite_master;")
                except sqlite.DatabaseError as e:
                    logger.error(f"❌ Database decryption failed for {os.path.basename(target_path)}: {e}")
                    logger.warning("🔑 Possible SRO_MASTER_KEY mismatch detected! Database might be encrypted with a different key.")
                    # Handle the case where the database exists but cannot be decrypted.
                    # You might want to add a mechanism to reset the database here.
                    raise  # Re-raise the exception to prevent further operations

            if is_new_db:
                logger.info(f"🏗️ Initializing NEW DB: {os.path.basename(target_path)}")
                all_queries = []
                if is_user_request:
                    # --- THIS IS THE FIX ---
                    # Combine all schemas for a user DB automatically
                    all_queries.extend(CoreSchema.get_user_queries())
                    all_queries.extend(ResearchSchema.get_queries())
                    all_queries.extend(FullResearchSchema.get_plugin_queries())
                    logger.info("  -> Combined schemas for Core, Research, and Full Research plugins.")
                    # ------------------------
                else: # Master DB
                    all_queries = CoreSchema.get_master_queries()

                if all_queries:
                    for query in all_queries:
                        cursor.execute(query.strip())
                    conn.commit()
                    logger.info(f"  -> Schema creation complete with {len(all_queries)} queries.")


                if is_user_request:
                    logger.info("  -> Seeding initial user data...")
                    cursor.execute(
                        "INSERT OR IGNORE INTO core_projects (id, user_id, project_name, objective) VALUES (?, ?, ?, ?)",
                        (1, user_id, "My First Research Project", "This is an auto-generated project to get you started.")
                    )
                    conn.commit()
                    logger.info("  -> Default project created successfully.")
                    
            if is_user_request and os.path.exists(self.master_path):
                # (ATTACH logic remains the same)
                try:
                    cursor.execute("DETACH DATABASE master;")
                except sqlite.OperationalError: pass
                attach_query = f"ATTACH DATABASE '{self.master_path}' AS master KEY \"x'{self.master_key}'\";"
                cursor.execute(attach_query)
            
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
