import sqlite3
import os

# ระบุพาธฐานข้อมูลของคุณ
db_path = os.path.join("backend", "data", "main_vault.db")

def migrate():
    if not os.path.exists(db_path):
        print(f"❌ ไม่พบไฟล์ฐานข้อมูลที่: {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    print(f"📦 กำลังตรวจสอบฐานข้อมูล: {db_path}")

    # 1. เพิ่มคอลัมน์ในตาราง sources
    sources_cols = ["title TEXT", "authors TEXT", "year INTEGER"]
    for col in sources_cols:
        try:
            cursor.execute(f"ALTER TABLE sources ADD COLUMN {col}")
            print(f"✅ เพิ่มคอลัมน์ {col.split()[0]} ในตาราง sources สำเร็จ")
        except sqlite3.OperationalError:
            print(f"ℹ️ คอลัมน์ {col.split()[0]} มีอยู่แล้วในตาราง sources")

    # 2. เพิ่มคอลัมน์ในตาราง knowledge_graph
    try:
        cursor.execute("ALTER TABLE knowledge_graph ADD COLUMN conflict_type TEXT")
        print("✅ เพิ่มคอลัมน์ conflict_type ในตาราง knowledge_graph สำเร็จ")
    except sqlite3.OperationalError:
        print("ℹ️ คอลัมน์ conflict_type มีอยู่แล้วในตาราง knowledge_graph")

    conn.commit()
    conn.close()
    print("🏁 เสร็จสิ้นกระบวนการ Migration!")

if __name__ == "__main__":
    migrate()