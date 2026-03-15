import os
import sys

# เพิ่ม root directory ของโปรเจกต์เข้าไปใน path เพื่อให้หาโมเดลเจอ
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__))))

from backend.core.database.connection import db_manager

def init_admin_user():
    print("🏗️ Initializing admin user...")
    try:
        with db_manager.get_connection() as conn:
            # 1. สร้าง Organization เริ่มต้น
            conn.execute("INSERT OR IGNORE INTO core_organizations (id, org_name) VALUES (1, 'SRO Standard Org')")
            
            # 2. สร้าง User Admin
            conn.execute("""
                INSERT OR IGNORE INTO core_users (id, org_id, username, email, role, status) 
                VALUES (1, 1, 'admin', 'admin@sro.local', 'expert', 'active')
            """)
            
            # 3. สร้าง Profile ของ Admin
            conn.execute("""
                INSERT OR IGNORE INTO core_user_profiles (user_id, profile_type, expertise_tags) 
                VALUES (1, 'expert', '["research", "kru", "system"]')
            """)
            
            # 4. สร้าง Project เริ่มต้น (ในโครงการนี้ User ID 1 มักจะทำงานกับ Project ID 1)
            # เราจะสร้างใน user_1.db ด้วยผ่านระบบการเชื่อมต่อปกติของแอป
            
            conn.commit()
            print("✅ Admin user 'admin' created successfully in Master Vault.")
            
    except Exception as e:
        print(f"❌ Error initializing user: {e}")

if __name__ == "__main__":
    init_admin_user()
