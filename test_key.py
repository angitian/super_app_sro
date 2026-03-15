# เซฟเป็น test_key.py แล้วรัน: python test_key.py
import os
from sqlcipher3 import dbapi2 as sqlite
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("SRO_MASTER_KEY")
db_test = "data/debug_test.db"

if os.path.exists(db_test): os.remove(db_test)

try:
    conn = sqlite.connect(db_test)
    # ทดสอบส่งแบบ x'HEX'
    conn.execute(f"PRAGMA key = \"x'{key}'\";")
    conn.execute("CREATE TABLE test (id INTEGER);")
    conn.execute("SELECT count(*) FROM sqlite_master;")
    print("✅ มาตรฐานกุญแจ Hex ทำงานถูกต้อง!")
except Exception as e:
    print(f"❌ มาตรฐานนี้มีปัญหา: {e}")
finally:
    if 'conn' in locals(): conn.close()