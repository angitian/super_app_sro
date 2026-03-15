import sqlite3
import os
import logging
from dotenv import load_dotenv
from backend.core.database.schema import CoreSchema
from backend.plugins.research.schema import ResearchSchema

logger = logging.getLogger("DBSeeder")

try:
    from sqlcipher3 import dbapi2 as sqlite3 # ✅ บังคับใช้ตัวนี้เท่านั้น
    logger.info("🔐 SQLCipher 3.51.1 engine active")
except ImportError:
    import sqlite3
    logger.error("❌ SQLCipher not found! ระบบจะไม่สามารถปลดล็อคไฟล์ได้")

class DBSeeder: 
    def __init__(self, db_path="data/master_vault.db"):
        self.db_path = db_path
        load_dotenv()

    def seed_initial_data(self):
        """สร้างข้อมูลพื้นฐานและ Schema โดยรองรับการเข้ารหัส SQLCipher"""
        conn = None
        try:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            # 1. เชื่อมต่อฐานข้อมูล
            conn = sqlite3.connect(self.db_path, timeout=60.0)
            cursor = conn.cursor()

            # ✅ 2. ดึงค่ามาก่อนใช้งาน (ย้ายขึ้นมาบรรทัดนี้)
            master_key = os.getenv("SRO_MASTER_KEY") 

            # 3. 🔐 ปลดล็อคและยืนยันสถานะ
            if master_key:
                # ล้างช่องว่างที่อาจติดมาเพื่อป้องกัน HMAC Fail
                master_key = master_key.strip() 
                
                cursor.execute(f"PRAGMA key = \"x'{master_key}'\";")
                
                try:
                    # บังคับตรวจสอบสถานะ เพื่อให้มั่นใจว่า SQLCipher ปลดล็อคหน้าแรกสำเร็จ
                    cursor.execute("SELECT count(*) FROM sqlite_master;") 
                    cursor.execute("PRAGMA journal_mode=WAL;")
                    logger.info(f"🔐 ปลดล็อคสำเร็จ: {os.path.basename(self.db_path)}")
                except Exception as e:
                    logger.error("❌ กุญแจไม่ถูกต้อง หรือไฟล์ถูกล็อคด้วยกุญแจอื่น: ลบไฟล์ DB แล้วรันใหม่")
                    raise e

            # --- [ส่วนที่ 1: การรวบรวม Queries] ---
            if "master_vault" in self.db_path:
                all_queries = CoreSchema.get_master_queries()
            else:
                # รวม Core + Research เพื่อให้มีตาราง sources, res_chunks และ knowledge_graph ครบ
                all_queries = CoreSchema.get_user_init_queries() + ResearchSchema.get_queries()

            # --- [ส่วนที่ 2: รันการสร้างตารางและ Index] ---
            created_count = 0
            for query in all_queries:
                clean_query = query.strip()
                if clean_query:
                    try:
                        cursor.execute(clean_query)
                        created_count += 1
                    except Exception as e:
                        if "already exists" in str(e).lower():
                            continue
                        logger.error(f"❌ Error ใน Query: {clean_query[:50]}... | {e}")
                        raise e 
            conn.commit() 
            logger.info(f"💾 บันทึก Schema ลงใน {self.db_path} สำเร็จ (รวม {created_count} คำสั่ง)")

            # --- [ส่วนที่ 3: Seeding Data] ---
            if "master_vault" in self.db_path:
                self._seed_master_data(cursor)
            else:
                self._seed_user_initial_data(cursor)
            
            # 3. 💾 ยืนยันการเขียนลงไฟล์จริง
            conn.commit() 
            # ปิด WAL mode กลับเป็น DELETE ชั่วคราวเพื่อให้ไฟล์เขียนลง Disk สมบูรณ์ (Optional)
            cursor.execute("PRAGMA journal_mode=DELETE;") 
            
            logger.info(f"📊 ดำเนินการสำเร็จ {created_count} คำสั่ง และ Commit ลง Disk เรียบร้อย")

        except Exception as e:
            if conn: conn.rollback()
            logger.error(f"❌ DB Seeding ล้มเหลว: {e}")
            raise e 
        finally:
            if conn:
                conn.close() # ปิดเพื่อให้ OS คลายล็อคไฟล์

    def _seed_master_data(self, cursor):
        """ข้อมูลสำหรับตารางใน Master Vault"""
        # สร้าง Tiers พื้นฐาน
        cursor.execute("INSERT OR IGNORE INTO core_tiers (id, tier_name) VALUES (1, 'free'), (2, 'pro')")
        # ลงทะเบียนปลั๊กอิน
        cursor.execute("INSERT OR IGNORE INTO core_plugins (id, plugin_key, plugin_name) VALUES (1, 'research', 'Research Intelligence')")
        cursor.execute("INSERT OR IGNORE INTO core_plugins (id, plugin_key, plugin_name) VALUES (2, 'generic', 'Generic Document Analysis')")
        logger.info("📦 ลงทะเบียน Master Data เรียบร้อย")

    def _seed_user_initial_data(self, cursor):
        """ข้อมูลเริ่มต้นสำหรับผู้ใช้ใหม่"""
        # สร้างโปรเจกต์เริ่มต้น
        cursor.execute("INSERT OR IGNORE INTO core_projects (id, user_id, project_name) VALUES (1, 1, 'My First Research')")
        logger.info("👤 ลงทะเบียน User Initial Data เรียบร้อย")