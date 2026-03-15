import sqlite3
import os
from dotenv import load_dotenv

load_dotenv()
db_path = "data/users/user_1.db" # ระบุ Path ให้ตรงกับที่ Log แจ้ง
key = os.getenv("SRO_MASTER_KEY")

try:
    # หากใช้ sqlcipher3 ให้เปลี่ยนการ import เป็นด้านล่าง
    from sqlcipher3 import dbapi2 as sqlite
    conn = sqlite.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(f"PRAGMA key = \"x'{key}'\";")
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    print(f"✅ พบตารางทั้งหมด {len(tables)} ตาราง:")
    for t in tables:
        print(f" - {t[0]}")
except Exception as e:
    print(f"❌ ไม่สามารถอ่านตารางได้: {e}")