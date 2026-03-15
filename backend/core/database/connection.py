import os
import re
import logging
import hashlib
import sqlite3 as standard_sqlite
from contextlib import contextmanager
from typing import Optional, Dict, Any
from .schema import CoreSchema

# ✅ การ Import ที่เสถียรที่สุดสำหรับ SQLCipher
try:
    from sqlcipher3 import dbapi2 as sqlite
    HAS_CIPHER = True
except ImportError:
    import sqlite3 as sqlite
    HAS_CIPHER = False
    logging.warning("⚠️ SQLCipher not found. Running in Standard SQLite mode.")

logger = logging.getLogger("DBConnection")

class DBConnection:
    def __init__(self, base_data_dir: str = "data"):
        self.base_dir = os.path.abspath(base_data_dir)
        self.master_path = os.path.join(self.base_dir, "master_vault.db")
        self.users_dir = os.path.join(self.base_dir, "users")
        os.makedirs(self.users_dir, exist_ok=True)
        
        # โหลด Master Key (แนะนำให้เป็นค่าลับใน .env)
        self.master_key = os.getenv("SRO_MASTER_KEY", "7b61737465725f6465765f6b65795f323032365f7365637572655f303031")
        self._ensure_master_exists()

    def _get_user_key(self, user_id: Optional[int]) -> str:
        """✅ สร้าง Key เฉพาะสำหรับแต่ละ User (Hex 64 chars) เพื่อความปลอดภัยสูงสุด"""
        if not user_id: 
            return self.master_key
        # ใช้การ Hash เพื่อให้กุญแจของแต่ละคนต่างกันแต่คงที่
        seed = f"{self.master_key}:{user_id}".encode()
        return hashlib.sha256(seed).hexdigest()

    @contextmanager
    def get_connection(self, user_id: Optional[int] = None):
        conn = None
        is_user_request = user_id is not None
        target_path = os.path.join(self.users_dir, f"user_{user_id}.db") if is_user_request else self.master_path
        is_new_db = not os.path.exists(target_path)
        
        try:
            # 1. เชื่อมต่อพร้อมตั้งค่า Timeout นานขึ้นเป็น 100 วินาที
            conn = sqlite.connect(target_path, timeout=120.0, isolation_level=None)
            
            # 2. ตั้งค่า Row Factory เป็น Dictionary
            conn.row_factory = lambda cursor, row: dict(zip([col[0] for col in cursor.description], row))
            
            cursor = conn.cursor()

            if HAS_CIPHER:
                key = self._get_user_key(user_id)
                cursor.execute(f"PRAGMA key = \"x'{key}'\";")
                cursor.execute("SELECT count(*) FROM sqlite_master;")

            # 🏗️ [NEW] ถ้าเป็น DB ใหม่ ให้ลง Schema ทันที
            if is_new_db:
                logger.info(f"🏗️ Initializing DB: {os.path.basename(target_path)}")
                if is_user_request:
                    for query in CoreSchema.get_user_queries():
                        cursor.execute(query)
                else:
                    for query in CoreSchema.get_master_queries():
                        cursor.execute(query)
            elif is_user_request:
                # 🛠️ [REPAIR] ตรวจสอบ Column ทีละตัวอย่างละเอียด (Migration แบบแม่นยำ)
                try:
                    cursor.execute("PRAGMA table_info(sources)")
                    columns = [row['name'] for row in cursor.fetchall()]
                    
                    if 'file_path' not in columns:
                        logger.warning(f"🛠️ Migrating: adding file_path to {os.path.basename(target_path)}")
                        cursor.execute("ALTER TABLE sources ADD COLUMN file_path TEXT")
                    
                    if 'category' not in columns:
                        logger.warning(f"🛠️ Migrating: adding category to {os.path.basename(target_path)}")
                        cursor.execute("ALTER TABLE sources ADD COLUMN category TEXT")
                    
                    if 'plugin_id' not in columns:
                        logger.warning(f"🛠️ Migrating: adding plugin_id to {os.path.basename(target_path)}")
                        cursor.execute("ALTER TABLE sources ADD COLUMN plugin_id INTEGER DEFAULT 1")
                    
                    conn.commit()
                except Exception as e:
                    logger.error(f"⚠️ Quick Repair Failed: {e}")

            if is_user_request:
                if os.path.exists(self.master_path):
                    # 🔗 ATTACH Master DB เพื่อให้ User DB มองเห็นตารางโปรไฟล์และโควต้า
                    attach_query = f"ATTACH DATABASE '{self.master_path}' AS master KEY \"x'{self.master_key}'\";"
                    cursor.execute(attach_query)
                else:
                    logger.error(f"❌ Master Vault file missing at {self.master_path}")

            # 4. เปลี่ยนกลับมาโหมดปกติ (Manual Transaction Management)
            conn.isolation_level = "DEFERRED" 
            yield conn

        except Exception as e:
            logger.error(f"❌ DB Access Error ({os.path.basename(target_path)}): {e}")
            raise
        finally:
            if conn:
                conn.close()

    def _ensure_master_exists(self):
        if not os.path.exists(self.master_path):
            logger.info("🏗️ Initializing Master Vault...")
            # ใช้ sqlite (sqlcipher3) เท่านั้น ห้ามใช้ standard_sqlite
            conn = sqlite.connect(self.master_path) 
            try:
                if HAS_CIPHER:
                    # ตั้งรหัสผ่านทันทีที่สร้างไฟล์
                    conn.execute(f"PRAGMA key = \"x'{self.master_key}'\";")
                
                # ดึงคำสั่งสร้างตาราง Master ทั้งหมด
                for query in CoreSchema.get_master_queries():
                    conn.execute(query)
                
                # ✅ ประกันว่ามีตาราง core_usage_logs ใน Master
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS core_usage_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        project_id INTEGER,
                        feature_name TEXT,
                        prompt_tokens INTEGER,
                        completion_tokens INTEGER,
                        total_tokens INTEGER,
                        model_name TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                conn.commit()
            finally:
                conn.close()

# สร้าง Instance เดียวให้ทั้งระบบ
db_manager = DBConnection()