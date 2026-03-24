import os
import hashlib
from dotenv import load_dotenv
try:
    from sqlcipher3 import dbapi2 as sqlite
except ImportError:
    import sqlite3 as sqlite

load_dotenv()
db_path = "data/master_vault.db"
# ดึง Key จาก .env มาใช้
master_key = os.getenv("SRO_MASTER_KEY", "7b61737465725f6465765f6b65795f323032365f7365637572655f303031")

def check_encrypted_db():
    if not os.path.exists(db_path):
        print(f"❌ ไม่พบไฟล์ที่: {db_path}")
        return

    try:
        conn = sqlite.connect(db_path)
        cursor = conn.cursor()
        
        # ลองปลดล็อคด้วย Master Key
        cursor.execute(f"PRAGMA key = '{master_key}';")
        
        # ทดสอบการอ่านตาราง
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        print(f"✅ ปลดล็อคสำเร็จ! พบตารางทั้งหมด {len(tables)} ตาราง")
        for t in tables:
            count = cursor.execute(f"SELECT COUNT(*) FROM {t[0]}").fetchone()[0]
            print(f"   - {t[0]}: {count} แถว")
            
    except Exception as e:
        print(f"❌ ปลดล็อคไม่สำเร็จ: {e}")
        print("💡 คำแนะนำ: ตรวจสอบว่า SRO_MASTER_KEY ใน .env ตรงกับตอนที่สั่งสกัดข้อมูลหรือไม่")

if __name__ == "__main__":
    check_encrypted_db()