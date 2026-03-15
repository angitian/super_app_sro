import asyncio
import os
import sqlite3
import logging
from dotenv import load_dotenv
from backend.core.database.connection import db_manager
from backend.core.database.repository import Repository
from backend.core.logic.dispatcher import Dispatcher
from backend.core.ai.base_service import AIService

# ตั้งค่าการแสดงผล Log
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("SystemDebugger")

async def check_database_health(db_path):
    logger.info(f"🔍 1. กำลังตรวจสอบฐานข้อมูล: {db_path}")
    if not os.path.exists(db_path):
        logger.error("❌ ไม่พบไฟล์ฐานข้อมูล! กรุณารัน main.py เพื่อสร้าง DB ก่อน")
        return False
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # ตรวจสอบตารางที่จำเป็น
    required_tables = [
        'core_users', 'core_projects', 'core_plugins', 'core_permissions',
        'sources', 'res_chunks', 'knowledge_graph', 
        'synthesis_results', 'core_usage_logs', 'res_papers'
    ]
    for table in required_tables:
        cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}';")
        if not cursor.fetchone():
            logger.error(f"❌ ไม่พบตาราง: {table}")
        else:
            logger.info(f"✅ พบตาราง: {table}")
    
    conn.close()
    return True

async def seed_permissions(db_path):
    """
    🆕 ฟังก์ชันสร้างสิทธิ์การใช้งาน (Governance Seeding)
    เพื่อให้ Dispatcher ยอมรับการรันจาก User ID: 1
    """
    logger.info("🔐 1.5 กำลังสร้างสิทธิ์การใช้งาน (Seeding Permissions)...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    try:
        # 1. สร้าง User พื้นฐาน
        cursor.execute("INSERT OR IGNORE INTO core_users (id, username, role) VALUES (1, 'admin', 'researcher')")
        
        # 2. สร้าง Project พื้นฐาน
        cursor.execute("INSERT OR IGNORE INTO core_projects (id, user_id, project_name) VALUES (1, 1, 'Debug Project')")
        
        # 3. ลงทะเบียน Plugin
        cursor.execute("INSERT OR IGNORE INTO core_plugins (id, plugin_key, plugin_name) VALUES (1, 'paper_research', 'Paper Research')")
        
        # 4. มอบสิทธิ์ (Permission Bridge)
        cursor.execute("""
            INSERT OR IGNORE INTO core_permissions (user_id, project_id, plugin_id, access_level) 
            VALUES (1, 1, 1, 'owner')
        """)
        
        conn.commit()
        logger.info("✅ สร้างสิทธิ์สำเร็จ: User 1 -> Project 1 -> Plugin: paper_research")
    except Exception as e:
        logger.error(f"❌ Seeding Failed: {e}")
    finally:
        conn.close()

async def debug_dispatcher_flow():
    logger.info("🚀 2. เริ่มการทดสอบ Dispatcher Flow")
    
    # 0. โหลด API Key
    load_dotenv()
    # รองรับทั้งชื่อ GEMINI และ GOOGLE ตามที่คุณตั้งใน .env
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    
    if not api_key:
        logger.error("❌ ไม่พบ API_KEY ในไฟล์ .env")
        return

    # 1. เตรียม Context (ต้องตรงกับที่เรา Seed ไว้ข้างบน)
    context = {
        "project_id": 1,
        "user_id": 1,
        "plugin_key": "paper_research",
        "plugin_id": 1
    }
    
    # 2. ตรวจสอบไฟล์
    file_path = "data/raw_files/hortsci-article-p1609.pdf"
    if not os.path.exists(file_path):
        logger.error(f"❌ ไม่พบไฟล์ที่: {os.path.abspath(file_path)}")
        return
    logger.info(f"✅ พบไฟล์ต้นทาง: {file_path}")

    # 3. สร้าง Service และ Dispatcher
    ai_service = AIService(api_key=api_key) 
    ai_service.max_remote_calls = 100
    dispatcher = Dispatcher(db_manager)

    logger.info("🧪 กำลังเรียก dispatcher.execute()... (ขั้นตอนนี้คือการสกัดจริง ใช้เวลา 30-60 วินาที)")
    
    request_data = {
        "context": context,
        "payload": {"input_source": file_path}
    }
    
    try:
        result = await dispatcher.execute(request_data, ai_service)
        logger.info(f"📝 ผลลัพธ์จาก Dispatcher: {result}")

        if result.get("status") == "success":
            logger.info("🎉 SUCCESS: ยินดีด้วย! ข้อมูลไหลลง DB เรียบร้อยแล้ว")
        else:
            logger.error(f"🚩 FAILED: {result.get('message')}")
            
    except Exception as e:
        logger.error(f"💥 Crash ระหว่างรัน Pipeline: {str(e)}", exc_info=True)

if __name__ == "__main__":
    db_path = "data/main_vault.db"
    
    async def run_debug():
        health = await check_database_health(db_path)
        if health:
            await seed_permissions(db_path) # หยอดสิทธิ์ก่อนรัน
            await debug_dispatcher_flow()
        
    asyncio.run(run_debug())