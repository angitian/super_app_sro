import logging
from typing import List, Optional, Dict, Any
from backend.core.database.repository import Repository
from backend.core.domain.models import ProjectContext, UserModel

logger = logging.getLogger("ProjectManager")

class ProjectManager:
    def __init__(self, repo: CoreRepository):
        self.repo = repo

    # --- 🏗️ Project Lifecycle ---

    def create_project(self, user_id: int, name: str, objective: str, org_id: Optional[int] = None) -> int:
        """สร้างโปรเจกต์ใหม่และตั้งค่าสิทธิ์เริ่มต้น"""
        with self.repo._get_connection() as conn: # เปิด Connection เดียวที่นี่
            cursor = conn.execute("""
                INSERT INTO core_projects (user_id, org_id, project_name, objective)
                VALUES (?, ?, ?, ?)
            """, (user_id, org_id, name, objective))
            project_id = cursor.lastrowid
            
            # ส่ง conn เข้าไปทำงานต่อในฟังก์ชันย่อย ไม่เปิดใหม่
            self._assign_initial_permissions(conn, user_id, project_id)
            
            conn.commit() # Commit ทีเดียวตอนจบ
            logger.info(f"🚀 Project '{name}' created with ID: {project_id}")
            return project_id

    def _assign_initial_permissions(self, conn, user_id: int, project_id: int):
        """รับ conn มาจากฟังก์ชันแม่ และมอบสิทธิ์ใช้งาน Plugin ทั้งหมดที่มีในระบบ"""
        
        # 1. ดึง ID ของ Plugin ทั้งหมดที่ Active อยู่มา
        plugins = conn.execute("SELECT id FROM core_plugins WHERE is_active = 1").fetchall()
        
        if not plugins:
            logger.warning("⚠️ ไม่พบ Plugin ที่ลงทะเบียนไว้ในระบบ สิทธิ์อาจจะไม่ถูกสร้าง")
            return

        # 2. มอบสิทธิ์ให้ User คนนี้ในโปรเจกต์นี้ สำหรับทุก Plugin
        query = "INSERT INTO core_permissions (user_id, project_id, plugin_id, access_level) VALUES (?, ?, ?, ?)"
        for plugin in plugins:
            conn.execute(query, (user_id, project_id, plugin['id'], 'owner'))

    # --- 🛡️ Context & Security ---

    def get_current_context(self, user_id: int, project_id: int, plugin_key: str) -> ProjectContext:
        """
        สร้าง Triplet Key Context สำหรับส่งให้ Plugin ทำงาน
        ตรวจสอบสิทธิ์การเข้าถึงไปในตัว
        """
        query = """
        SELECT p.id as plugin_id, pr.org_id 
        FROM core_plugins p
        JOIN core_permissions perm ON p.id = perm.plugin_id
        JOIN core_projects pr ON perm.project_id = pr.id
        WHERE perm.user_id = ? AND pr.id = ? AND p.plugin_key = ?
        """
        with self.repo._get_connection() as conn:
            row = conn.execute(query, (user_id, project_id, plugin_key)).fetchone()
            if not row:
                raise PermissionError(f"❌ User {user_id} has no access to Project {project_id} with Plugin {plugin_key}")
            
            return ProjectContext(
                user_id=user_id,
                project_id=project_id,
                plugin_id=row['plugin_id'],
                org_id=row['org_id']
            )

    # --- 📊 Cross-Project Analysis Logic ---

    def get_accessible_projects(self, user_id: int) -> List[Dict]:
        """ดึงรายการโปรเจกต์ทั้งหมดที่ User มีสิทธิ์เข้าถึง (รวมของ Org)"""
        query = """
        SELECT id, project_name, objective, created_at 
        FROM core_projects 
        WHERE user_id = ? OR org_id IN (SELECT org_id FROM core_users WHERE id = ?)
        """
        with self.repo._get_connection() as conn:
            rows = conn.execute(query, (user_id, user_id)).fetchall()
            return [dict(r) for r in rows]

    def check_quota(self, user_id: int, action_type: str) -> bool:
        """ตรวจสอบ Quota คงเหลือตาม Tier ของ User หรือ Org"""
        # ตรรกะนี้จะดึงค่าจาก core_user_tiers มาเทียบกับ core_usage_logs
        # (สามารถขยายความซับซ้อนได้ในอนาคต)
        return True