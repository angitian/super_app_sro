import sqlite3
import os

def check_db():
    db_path = "data/master_vault.db"
    if not os.path.exists(db_path):
        print(f"❌ ไม่พบไฟล์ Database ที่: {db_path}")
        return

    try:
        # เชื่อมต่อแบบ Read-Only เพื่อความปลอดภัย
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        print("--- 📊 SRO Database Integrity Report ---")
        
        # 1. เช็คจำนวนโปรเจกต์แยกตาม User
        projects = cursor.execute("SELECT user_id, COUNT(*) as count FROM core_projects GROUP BY user_id").fetchall()
        print("\n[Projects by User]")
        if not projects: print("   Empty (ไม่พบข้อมูลโปรเจกต์)")
        for p in projects:
            print(f"   - User ID {p['user_id']}: {p['count']} projects")

        # 2. เช็คไฟล์ (Sources)
        sources = cursor.execute("SELECT status, COUNT(*) as count FROM sources GROUP BY status").fetchall()
        print("\n[Sources Status]")
        if not sources: print("   Empty (ไม่พบไฟล์ที่อัปโหลด)")
        for s in sources:
            print(f"   - Status '{s['status']}': {s['count']} files")

        # 3. เช็ค Chunks ที่พัง (Failed)
        failed = cursor.execute("SELECT COUNT(*) FROM res_chunks WHERE status = 'failed'").fetchone()[0]
        completed = cursor.execute("SELECT COUNT(*) FROM res_chunks WHERE status = 'completed'").fetchone()[0]
        print("\n[Extraction Progress]")
        print(f"   - Completed: {completed} chunks")
        print(f"   - Failed: {failed} chunks ⚠️" if failed > 0 else f"   - Failed: {failed} chunks ✅")

        conn.close()
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    check_db()