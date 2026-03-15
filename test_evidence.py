import asyncio
from backend.core.database.connection import db_manager
from backend.core.database.repository import MasterRepository

async def check_and_test():
    repo = MasterRepository(db_manager, user_id=1)
    
    try:
        # 1. ตรวจสอบโครงสร้างตารางจริงในไฟล์ DB
        print("🔍 กำลังตรวจสอบโครงสร้างตาราง kg_evidence...")
        columns_info = await repo.storage.execute("PRAGMA table_info(kg_evidence)")
        cols = [c['name'] for c in columns_info]
        print(f"📍 คอลัมน์ที่พบใน DB จริง: {cols}")

        # 2. ปรับ SQL ให้ตรงกับสิ่งที่เจอ
        if 'subject_id' in cols:
            sql = "INSERT INTO kg_evidence (subject_id, object_id, evidence_text) VALUES (?, ?, ?)"
            params = (1, 2, "Test Evidence v5.2")
        elif 'entity_id' in cols:
            sql = "INSERT INTO kg_evidence (entity_id, evidence_text) VALUES (?, ?)"
            params = (1, "Test Evidence (Old Schema)")
        else:
            print("❌ ไม่พบโครงสร้างที่รู้จัก")
            return

        await repo.storage.execute(sql, params)
        print("✅ บันทึกสำเร็จด้วยโครงสร้างที่พบ!")

    except Exception as e:
        print(f"❌ ทดสอบล้มเหลว: {e}")

if __name__ == "__main__":
    asyncio.run(check_and_test())