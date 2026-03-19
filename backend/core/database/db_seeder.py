import sqlite3
import os
import logging
import importlib
import inspect
from dotenv import load_dotenv

from backend.core.database.schema import CoreSchema
from backend.core.plugin_manager import PluginManager
from backend.core.database.connection import db_manager
from backend.core.ai.base_service import AIService

logger = logging.getLogger("DBSeeder")

try:
    from sqlcipher3 import dbapi2 as sqlite3 # ✅ บังคับใช้ตัวนี้เท่านั้น
    logger.info("🔐 SQLCipher engine active")
except ImportError:
    import sqlite3
    logger.warning("⚠️ SQLCipher not found! Encrypted databases will not be accessible.")
class DBSeeder:
    def __init__(self, db_path="data/master_vault.db"):
        self.db_path = os.path.abspath(db_path)  # Make path absolute
        load_dotenv()
        self.master_key = self._get_master_key()

    def _get_master_key(self) -> str:
        """Loads the master key from environment variables."""
        import os
        return os.getenv("SRO_MASTER_KEY", "your_default_strong_key_here")

    def seed_initial_data(self, user_id: int = None):
        """Creates base schemas and data, supporting SQLCipher and dynamic plugins."""
        conn = None
        try:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            # 1. เชื่อมต่อฐานข้อมูล
            conn = sqlite3.connect(self.db_path, timeout=60.0)
            cursor = conn.cursor()

            # ✅ 2. ดึงค่ามาก่อนใช้งาน
            master_key = self.master_key

           # 3. 🔐 ปลดล็อคและยืนยันสถานะ
            if master_key:
                master_key = master_key.strip()
                try:
                    cursor.execute(f"PRAGMA key = \"x'{master_key}'\";")
                    cursor.execute("SELECT count(*) FROM sqlite_master;")
                    cursor.execute("PRAGMA journal_mode=WAL;")
                    logger.info(f"🔐 Database unlocked: {os.path.basename(self.db_path)}")
                except sqlite3.DatabaseError as e:
                    logger.error(f"❌ Invalid key or DB is locked for {os.path.basename(self.db_path)}. Possible SRO_MASTER_KEY mismatch! Delete the DB file and restart. Error: {e}")
                    raise

            # --- [Part 1: Gather Queries] ---
            if "master_vault" in os.path.basename(self.db_path):  # Use basename for comparison
                all_queries = CoreSchema.get_master_queries()
            else:
                all_queries = CoreSchema.get_user_queries()

            logger.info("🔍 Scanning for plugin schemas...")
            mock_ai_service = AIService(api_key="dummy")
            plugin_manager = PluginManager(db_manager, mock_ai_service)

            for plugin in plugin_manager._plugins:
                try:
                    schema_module_name = f"backend.plugins.{plugin.plugin_name}.schema"
                    schema_module = importlib.import_module(schema_module_name)

                    for name, obj in inspect.getmembers(schema_module):
                        if inspect.isclass(obj) and hasattr(obj, 'get_plugin_queries'):
                            logger.info(f"  + Found and adding queries from '{plugin.plugin_name}' schema.")
                            all_queries.extend(obj.get_plugin_queries())
                            break
                except (ImportError, AttributeError):
                    continue

            # --- [Part 2: Execute Table & Index Creation] ---
            created_count = 0
            if all_queries:
                for query in all_queries:
                    clean_query = query.strip()
                    if clean_query:
                        try:
                            cursor.execute(clean_query)
                            created_count += 1
                        except Exception as e:
                            # แก้ไขตรงนี้: ตรวจสอบ Error ให้อยู่ในบล็อกที่ถูกต้อง
                            if "already exists" in str(e).lower():
                                continue
                            logger.error(f"❌ Query Error: {clean_query[:50]}... | {e}")
                            raise e  # ยกเลิกการทำงานทั้งหมดหาก Query สำคัญพัง

                # ย้ายการบันทึกมาไว้ในระดับที่ถูกต้อง
                conn.commit()
                logger.info(f"💾 Schema saved to {self.db_path} ({created_count} commands executed).")

            # --- [Part 3: Seed Initial Data] ---
            if "master_vault" in os.path.basename(self.db_path):  # Use basename for comparison
                self._seed_master_data(cursor)
            else:
                self._seed_user_initial_data(cursor)

            # บันทึกข้อมูล Seed
            conn.commit()

            # ปิด WAL mode กลับเป็น DELETE เพื่อ Flush ลง Disk
            cursor.execute("PRAGMA journal_mode=DELETE;")
            logger.info(f"📊 Seeding complete and committed to disk.")

        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"❌ DB Seeding failed: {e}", exc_info=True)
            raise e
        finally:
            if conn:
                conn.close()

    def _seed_master_data(self, cursor):
        """Seeds data for tables in the Master Vault."""
        # สร้าง Tiers พื้นฐาน
        cursor.execute("INSERT OR IGNORE INTO core_tiers (id, tier_name) VALUES (1, 'free'), (2, 'pro')")
        # ลงทะเบียนปลั๊กอิน
        cursor.execute("INSERT OR IGNORE INTO core_plugins (id, plugin_key, plugin_name) VALUES (1, 'research', 'Research Intelligence')")
        cursor.execute("INSERT OR IGNORE INTO core_plugins (id, plugin_key, plugin_name) VALUES (2, 'generic', 'Generic Document Analysis')")
        
        # Create the admin user
        cursor.execute("INSERT OR IGNORE INTO core_users (id, username, role) VALUES (1, 'admin', 'admin')")
        
        logger.info("📦 Master data seeded.")

    def _seed_user_initial_data(self, cursor):
        """Seeds initial data for a new user."""
        # For now, we don't seed any user-specific data by default.
        # cursor.execute("INSERT OR IGNORE INTO core_projects (id, user_id, project_name) VALUES (1, 1, 'My First Research')")
        logger.info("👤 User initial data seeded (no default data).")

if __name__ == "__main__":
    # ตั้งค่า Logging ให้เห็นผลลัพธ์ใน Terminal
    logging.basicConfig(level=logging.INFO)

    # สั่งรัน Seeder
    seeder = DBSeeder()
    seeder.seed_initial_data()
