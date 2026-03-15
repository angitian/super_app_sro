import os
import hashlib
import logging
from dotenv import load_dotenv
from sqlcipher3 import dbapi2 as sqlcipher

# ตั้งค่าพื้นฐาน
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger("DBToolKit")

load_dotenv()

class DBToolKit:
    def __init__(self, user_id: int = 1):
        self.user_id = user_id
        self.master_key = os.getenv("SRO_MASTER_KEY")
        
        # คำนวณกุญแจ User Key ตามมาตรฐานใน connection.py
        user_seed = f"{self.master_key}:{self.user_id}".encode()
        self.user_key = hashlib.sha256(user_seed).hexdigest()
        
        self.db_path = f"data/users/user_{self.user_id}.db"
        self.unlocked_path = f"data/users/user_{self.user_id}_unlocked.db"

    def check_details(self):
        """ตรวจสอบโครงสร้างและจำนวนแถวในแต่ละตาราง"""
        if not os.path.exists(self.db_path):
            logger.error(f"❌ ไม่พบไฟล์ฐานข้อมูลที่: {self.db_path}")
            return

        try:
            conn = sqlcipher.connect(self.db_path)
            # ใช้กุญแจรูปแบบ x'HEX' ตามที่กำหนดในระบบหลัก
            conn.execute(f"PRAGMA key = \"x'{self.user_key}'\";")
            cursor = conn.cursor()

            # ดึงรายชื่อตารางทั้งหมด
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()

            print(f"\n📊 [REPORT] ข้อมูลในไฟล์: {os.path.basename(self.db_path)}")
            print("-" * 50)
            for table_name in [t[0] for t in tables]:
                cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                count = cursor.fetchone()[0]
                print(f"🔹 {table_name:<25} | {count:>6} แถว")
            print("-" * 50)
            
            conn.close()
        except Exception as e:
            logger.error(f"❌ ไม่สามารถอ่านฐานข้อมูลได้ (กุญแจอาจผิด): {e}")

    def clone_to_plaintext(self):
        """โคลนฐานข้อมูลออกมาเป็นไฟล์ SQLite ปกติ (ไม่มีรหัสผ่าน)"""
        if not os.path.exists(self.db_path): return

        if os.path.exists(self.unlocked_path):
            os.remove(self.unlocked_path)

        try:
            conn = sqlcipher.connect(self.db_path)
            conn.execute(f"PRAGMA key = \"x'{self.user_key}'\";")

            print(f"🔓 กำลังถอดรหัสและโคลนข้อมูลไปที่: {self.unlocked_path}...")
            
            # ใช้ฟังก์ชันพิเศษของ SQLCipher เพื่อส่งออกข้อมูลแบบไม่มีรหัส
            conn.execute(f"ATTACH DATABASE '{self.unlocked_path}' AS plaintext KEY '';")
            conn.execute("SELECT sqlcipher_export('plaintext');")
            conn.execute("DETACH DATABASE plaintext;")
            
            conn.close()
            print("✅ สำเร็จ! คุณสามารถเปิดไฟล์ '_unlocked.db' ได้ด้วย DB Browser ทันที")
        except Exception as e:
            logger.error(f"❌ โคลนไม่สำเร็จ: {e}")

if __name__ == "__main__":
    # ระบุ User ID ที่ต้องการจัดการ
    tool = DBToolKit(user_id=1)
    
    # 1. รันการตรวจสอบข้อมูล
    tool.check_details()
    
    # 2. รันการโคลนไฟล์แบบไม่ติดรหัส
    tool.clone_to_plaintext()