import os
import logging
import hashlib
from contextlib import contextmanager
from typing import Optional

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
        # เรียกใช้ฟังก์ชันตรวจสอบไฟล์ DB
        self._ensure_master_exists()

    @property
    def master_key(self) -> str:
        return os.getenv("SRO_MASTER_KEY", "your_default_strong_key_here")

    def _get_user_key(self, user_id: Optional[int]) -> str:
        if not user_id:
            return self.master_key
        seed = f"{self.master_key}:{user_id}".encode()
        return hashlib.sha256(seed).hexdigest()
    
    def _ensure_master_exists(self):
        """ตรวจสอบว่ามีตารางพื้นฐานหรือยัง ถ้าไม่มีให้สั่งสร้าง และทำการ Migrate ข้อมูลถ้าจำเป็น"""
        logger.info("🏗️ Checking database schema...")
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                # 1. เช็คว่ามีตารางพื้นฐานที่จำเป็นที่สุดหรือยัง (ถ้าไม่มีเลยคือ DB ใหม่)
                check = cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='core_projects';").fetchone()
                
                if not check:
                    logger.info("🏗️ core_projects table not found. Initializing full schema...")
                    # เริ่ม Transaction สำหรับการสร้างตารางทั้งหมด
                    cursor.execute("BEGIN TRANSACTION;")
                    all_queries = CoreSchema.get_master_queries() + \
                                  CoreSchema.get_user_queries() + \
                                  ResearchSchema.get_queries() + \
                                  FullResearchSchema.get_plugin_queries()
                    for query in all_queries:
                        if query.strip():
                            cursor.execute(query.strip())
                    conn.commit()
                    logger.info("✅ Full schema initialized.")
                else:
                    # 2. Migration: ตรวจสอบและเพิ่มตารางหรือคอลัมน์ที่ขาดหายไป
                    logger.info("🔍 core_projects found. Checking for missing chat tables/columns...")
                    
                    # ตรวจสอบตารางแชท (ให้แน่ใจว่าสร้างตารางใหม่ๆ ถ้ายังไม่มี)
                    chat_tables = {
                        'chat_threads': CoreSchema.CREATE_CHAT_THREADS_TABLE,
                        'chat_messages': CoreSchema.CREATE_CHAT_MESSAGES_TABLE,
                        'chat_summaries': CoreSchema.CREATE_CHAT_SUMMARIES_TABLE
                    }

                    for table_name, create_sql in chat_tables.items():
                        try:
                            cursor.execute(create_sql.strip())
                        except Exception as e:
                            logger.debug(f"Table {table_name} already exists or error: {e}")
                    
                    # ตรวจสอบคอลัมน์ที่เพิ่มใหม่ในตารางที่มีอยู่แล้ว
                    migration_queries = [
                        ("chat_threads", "selected_source_ids", "ALTER TABLE chat_threads ADD COLUMN selected_source_ids TEXT;"),
                        ("chat_threads", "summary", "ALTER TABLE chat_threads ADD COLUMN summary TEXT;")
                    ]
                    
                    for table, column, sql in migration_queries:
                        try:
                            # ตรวจสอบว่าคอลัมน์มีอยู่แล้วหรือไม่
                            cursor.execute(f"PRAGMA table_info({table});")
                            columns = [col[1] for col in cursor.fetchall()]
                            if column not in columns:
                                logger.info(f"🔄 Migrating {table}: adding {column} column")
                                cursor.execute(sql)
                                logger.info(f"✅ Migration successful: {sql}")
                        except Exception as e:
                            logger.warning(f"⚠️ Migration warning for {table}.{column}: {e}")
                
                logger.info("✅ Database schema verification completed.")
        except Exception as e:
            logger.error(f"❌ Database Schema Verification Failed: {e}", exc_info=True)

    def _looks_like_plain_sqlite(self, path: str) -> bool:
        """Best-effort check for SQLite magic header."""
        if not os.path.exists(path):
            return True
        try:
            with open(path, "rb") as f:
                return f.read(16) == b"SQLite format 3\x00"
        except Exception:
            return False

    # แก้ไขฟังก์ชัน get_connection ใน connection.py
    
    @contextmanager
    def get_connection(self, user_id: Optional[int] = None):
        """เชื่อมต่อกับ Master DB สำหรับทุก user_id และเปิด WAL Mode อย่างถูกต้อง"""
        conn = None
        target_path = self.master_path

        # ✅ เพิ่ม log user_id สำหรับการตรวจสอบ
        if user_id:
            logger.debug(f"🔍 Opening Master DB for user_id={user_id} at %s", os.path.abspath(target_path))
        else:
            logger.debug("Opening Master DB (no user_id) at %s", os.path.abspath(target_path))
        
        try:
            is_new_db = not os.path.exists(target_path)
            if not HAS_CIPHER and not is_new_db and not self._looks_like_plain_sqlite(target_path):
                raise RuntimeError(
                    "Encrypted database detected but sqlcipher3 is unavailable. "
                    "Run backend with the project venv (venv\\Scripts\\python.exe) or install sqlcipher3."
                )
            
            # --- จุดที่ต้องแก้: เพิ่ม isolation_level=None เพื่อให้รัน PRAGMA WAL ได้ ---
            conn = sqlite.connect(target_path, timeout=120.0, isolation_level=None)
            conn.row_factory = sqlite.Row
            cursor = conn.cursor()

            # 1. ใส่ Key ก่อน (สำหรับ SQLCipher)
            if HAS_CIPHER:
                key = self.master_key
                cursor.execute(f"PRAGMA key = '{key}';")
                try:
                    # ทดสอบ Key
                    cursor.execute("SELECT count(*) FROM sqlite_master;")
                    logger.info("✅ Master Key verified successfully.")
                except Exception as e:
                    logger.critical(f"❌ Master Key verification failed: {e}", exc_info=True)
                    raise

            # 2. เปิดโหมด WAL (ตอนนี้จะรันผ่านแล้วเพราะไม่อยู่ใน Transaction)
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA synchronous=NORMAL;")

            # --- จุดที่ต้องระวัง: กลับมาใช้โหมด Transaction ปกติสำหรับการเขียน Schema ---
            if is_new_db:
                logger.info("🏗️ Initializing Schema in Master DB...")
                # กลับมาเปิด Transaction สำหรับการรัน Schema จำนวนมาก
                cursor.execute("BEGIN TRANSACTION;")
                
                all_queries = CoreSchema.get_master_queries() + CoreSchema.get_user_queries()
                for schema in [ResearchSchema, FullResearchSchema]:
                    for func_name in ['get_queries', 'get_master_queries']:
                        if hasattr(schema, func_name):
                            all_queries += getattr(schema, func_name)()
                            break 
                
                for query in all_queries:
                    if query.strip():
                        cursor.execute(query.strip())
                
                conn.commit() # Commit การสร้าง Schema
                logger.info("✅ Master DB Schema created.")
            
            yield conn
        except Exception as e:
            logger.error(f"❌ DB Access Error: {e}")
            raise
        finally:
            if conn:
                conn.close()

db_manager = DBConnection()
