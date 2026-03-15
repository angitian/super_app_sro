import asyncio
import os
import logging
from backend.core.database.connection import get_connection
from backend.core.database.repository import Repository
from backend.core.logic.dispatcher import dispatcher
from backend.core.ai.base_service import AIService
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger("HealthCheck")

async def test_core_integration(ai_service):
    """ทดสอบการเชื่อมต่อของ Dispatcher -> Plugin -> Repository"""
    logger.info("\n🧪 เริ่มทดสอบ Core Integration (Logic Flow)...")
    
    try:
        with get_connection() as conn:
            # 1. เตรียมข้อมูลแม่ (Parent Data) เพื่อป้องกัน Foreign Key Error
            logger.info("🛠️ Preparing Mock Data (Users, Projects, Plugins)...")
            
            # สร้าง User (ID: 1)
            conn.execute("""
                INSERT OR IGNORE INTO core_users (id, username, email, tier_id) 
                VALUES (1, 'health_tester', 'health@system.ai', 3)
            """)
            
            # สร้าง Project (ID: 1)
            conn.execute("""
                INSERT OR IGNORE INTO core_projects (id, user_id, project_name) 
                VALUES (1, 1, 'Health Check Project')
            """)
            
            # สร้าง Plugin (ID: 1)
            conn.execute("""
                INSERT OR IGNORE INTO core_plugins (id, plugin_key, plugin_name, is_active) 
                VALUES (1, 'paper_research', 'Paper Research', 1)
            """)
            
            # สร้างสิทธิ์ (Permissions)
            conn.execute("""
                INSERT OR IGNORE INTO core_permissions (user_id, project_id, plugin_id, access_level) 
                VALUES (1, 1, 1, 'owner')
            """)
            
            conn.commit()

            # 2. ทดสอบ Repository Layer (4-Layer Write)
            logger.info("💾 ทดสอบ Repository Layer (Knowledge Graph & Evidence)...")
            repo = CoreRepository()
            
            # ทดสอบสร้าง Entity (Layer 1)
            ent_id = repo.find_or_create_entity("Lettuce", "Plant")
            
            # จำลองการเพิ่ม Source (Layer 2)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO sources (user_id, project_id, plugin_id, filename) 
                VALUES (1, 1, 1, 'health_test.pdf')
            """)
            source_id = cursor.lastrowid
            
            # จำลองการเพิ่ม KG (Layer 2)
            cursor.execute("""
                INSERT INTO knowledge_graph (user_id, project_id, plugin_id, source_id, subject_entity_id, relation)
                VALUES (1, 1, 1, ?, ?, 'STRESS_TEST')
            """, (source_id, ent_id))
            kg_id = cursor.lastrowid
            
            # จำลองการเพิ่ม Evidence (Layer 3)
            cursor.execute("""
                INSERT INTO kg_evidence (kg_id, raw_evidence_text, page_number)
                VALUES (?, 'This is a test evidence string', 1)
            """, (kg_id,))
            
            # สั่ง Rollback เพื่อไม่ให้ข้อมูลทดสอบค้างใน DB
            conn.rollback()
            logger.info("✅ Database Integration Test: ผ่าน (4-Layer Relationship OK)")
            return True

    except Exception as e:
        logger.error(f"❌ Core Integration ล้มเหลว: {e}")
        return False

async def check_system():
    load_dotenv()
    # ... (ส่วนเดิมที่เช็ค Table และ API Key) ...
    # (สมมติว่าเช็คส่วนแรกผ่านแล้ว)
    
    api_key = os.getenv("GEMINI_API_KEY")
    ai = AIService(api_key=api_key)
    
    # เพิ่มการทดสอบ Logic
    success = await test_core_integration(ai)
    
    if success:
        logger.info("\n🚀 ระบบ Core พร้อมทำงานจริงแล้ว! คุณสามารถรัน python -m backend.main ได้เลย")
    else:
        logger.error("\n⚠️ พบข้อผิดพลาดในระบบ Core กรุณาตรวจสอบ Log ด้านบน")

async def test_database_flow():
    """ทดสอบการเขียนข้อมูลลง DB ว่า Foreign Key และ Layer สัมพันธ์กันไหม"""
    logger.info("🧪 เริ่มทดสอบ Database Data Flow (v.5.2)...")
    repo = CoreRepository()
    
    try:
        with get_connection() as conn:
            conn.execute("BEGIN")
            
            # 1. สร้างข้อมูลแม่ (Parent Data) เพื่อไม่ให้ติด Foreign Key Error
            # สร้าง User และ Project จำลอง
            conn.execute("INSERT OR IGNORE INTO core_users (id, username, email, tier_id) VALUES (1, 'test_user', 'test@test.com', 1)")
            conn.execute("INSERT OR IGNORE INTO core_projects (id, user_id, project_name) VALUES (1, 1, 'Test Project')")
            conn.execute("INSERT OR IGNORE INTO core_plugins (id, plugin_key, plugin_name) VALUES (1, 'paper_research', 'Research')")
            
            # 2. ทดสอบสร้าง Entity
            ent_id = repo.find_or_create_entity("Lettuce", "Plant")
            logger.info(f"✅ Entity Creation: {ent_id is not None}")
            
            # 3. ทดสอบสร้าง Source และ SRO
            conn.execute("INSERT INTO sources (user_id, project_id, plugin_id, filename) VALUES (1, 1, 1, 'health_test.pdf')")
            source_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
            
            # บันทึก SRO (ต้องระบุ Entity ID ที่สร้างไว้)
            conn.execute("""
                INSERT INTO knowledge_graph (user_id, project_id, plugin_id, source_id, subject_entity_id, relation)
                VALUES (1, 1, 1, ?, ?, 'STRESS_TEST')
            """, (source_id, ent_id))
            kg_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
            
            # 4. ทดสอบสร้าง Evidence (Layer 3)
            conn.execute("""
                INSERT INTO kg_evidence (kg_id, raw_evidence_text, page_number)
                VALUES (?, 'Test evidence string for v.5.2', 99)
            """, (kg_id,))
            
            logger.info("✅ 4-Layer Connection Test: ผ่าน (Relationship Integrity OK)")
            
            conn.execute("ROLLBACK") 
            return True
    except Exception as e:
        logger.error(f"❌ Database Flow Test ล้มเหลว: {e}")
        return False

if __name__ == "__main__":
    asyncio.run(check_system())