import sqlite3
import json
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger("GovernanceRepository")

class GovernanceRepository:
    """
    [Layer 1: Database Access - Governance Module]
    จัดการด้านสิทธิ์ (Permissions), โปรไฟล์บริบทผู้ใช้ (User Context), และการควบคุมโควต้า (Usage)
    (หมายเหตุ: ระบบ Resume ไฟล์หลัก [save_source, get_pending_chunks, update_chunk_status] 
    ถูกจัดสรรไปที่ storage.py เพื่อความปลอดภัยตามมาตรฐาน Industrial Grade)
    """

    def __init__(self, db_manager, user_id: int = None):
        self.db = db_manager
        self.user_id = user_id

    def _get_conn(self, use_master=False):
        # ✅ ถ้าเป็นงาน Master Vault ไม่ต้องส่ง user_id
        if use_master:
            return self.db.get_connection()
        # ✅ ถ้าเป็นงานส่วนตัว ต้องส่ง user_id
        return self.db.get_connection(user_id=self.user_id)

    # --- 👤 Section 1: User Profile (Master Vault) ---

    async def get_user_profile(self, user_id: int) -> Optional[Dict]:
        """ดึงข้อมูลโปรไฟล์ผู้ใช้จาก Master Vault"""
        # 1. กำหนด Query
        query = "SELECT * FROM core_user_profiles WHERE user_id = ?"
        
        try:
            # 2. ✅ ใช้ _get_conn(use_master=True) เพื่อเปิดไฟล์ master_vault.db
            # และใช้โครงสร้าง with เพียงชั้นเดียวให้ครอบคลุมการทำงาน
            with self._get_conn(use_master=True) as conn: 
                #conn.row_factory = sqlite3.Row
                
                # 3. รันคำสั่ง SQL
                row = conn.execute(query, (user_id,)).fetchone()
                
                # 4. แปลง Row เป็น Dictionary เพื่อให้นำไปใช้ต่อได้ง่าย
                return dict(row) if row else None
                
        except Exception as e:
            logger.error(f"❌ get_user_profile Error (User ID: {user_id}): {e}")
            return None

    # --- 💰 Section 2: Usage Monitoring (Master Vault) ---

    async def register_usage(self, user_id: int, project_id: int, usage_data: Dict):
        """บันทึกข้อมูลการใช้ Token ลง Master Vault"""
        query = """
            INSERT INTO core_usage_logs (
                user_id, project_id, feature_name, 
                prompt_tokens, completion_tokens, total_tokens, model_name
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        try:
            with self._get_conn() as conn:
                conn.execute(query, (
                    user_id,
                    project_id,
                    usage_data.get('feature_name', 'extraction'),
                    usage_data.get('prompt_tokens', 0),
                    usage_data.get('completion_tokens', 0),
                    usage_data.get('total_tokens', 0),
                    usage_data.get('model_name', 'gemini-2.0-flash')
                ))
                conn.commit()

                logger.info(f"📊 Usage Registered for User {user_id}")
        except Exception as e:
            logger.error(f"❌ register_usage Error: {e}")

    async def list_projects(self, user_id: int) -> List[Dict]:
        """ดึงรายชื่อโปรเจกต์ทั้งหมด พร้อมไฟล์ sources ที่อยู่ข้างใน"""
        projects_query = "SELECT id, project_name, objective, status, created_at FROM core_projects WHERE user_id = ? ORDER BY id DESC"
        #sources_query = "SELECT id, project_id, filename FROM sources WHERE project_id IN ({','.join('?' for _ in project_ids)})"  # ดึงเฉพาะ field ที่จำเป็น

        try:
            with self._get_conn() as conn:
                # 1. ลองดึงข้อมูลตาม user_id ที่ส่งมา (ปกติคือ 1)
                projects = [dict(row) for row in conn.execute(projects_query, (user_id,)).fetchall()]

                # 💡 [จุดสำคัญ] ถ้าไม่เจอ ให้ทำ Re-map หรือ Seed ก่อนดึง Sources
                if not projects and user_id == 1:
                    logger.info("⚠️ ไม่พบข้อมูลสำหรับ User 1 กำลังตรวจสอบ User 0...")
                    check_zero = conn.execute("SELECT COUNT(*) FROM core_projects WHERE user_id = 0").fetchone()[0]
                    
                    if check_zero > 0:
                        # ย้ายข้อมูลจาก 0 ไป 1
                        conn.execute("UPDATE core_projects SET user_id = 1 WHERE user_id = 0")
                        conn.execute("UPDATE sources SET user_id = 1 WHERE user_id = 0")
                        conn.commit()
                        logger.info(f"✅ Re-mapped {check_zero} projects to User 1")
                        projects = [dict(row) for row in conn.execute(projects_query, (user_id,)).fetchall()]
                    else:
                        # 🌱 ถ้าไม่มีทั้ง 0 และ 1 ให้ Seed ข้อมูลใหม่เลย
                        logger.info("🫘 Auto-seeding initial project...")
                        conn.execute("INSERT INTO core_projects (user_id, project_name, objective, status) VALUES (1, 'งานวิจัยการเกษตร (Seed)', 'วิเคราะห์ข้อมูลการเกษตรแม่นยำ', 'active')")
                        new_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                        conn.execute("INSERT INTO sources (project_id, user_id, filename, status) VALUES (?, 1, 'research_paper_01.pdf', 'completed')", (new_id,))
                        conn.commit()
                        projects = [dict(row) for row in conn.execute(projects_query, (user_id,)).fetchall()]

                # 2. เมื่อมี projects แล้วค่อยดึง sources มาใส่
                project_ids = tuple(p['id'] for p in projects)
                if not project_ids:
                    return []

                # ใช้ placeholder สำหรับ sources_query
                sources_query_for_projects = f"SELECT id, project_id, filename, status FROM sources WHERE project_id IN ({','.join('?' for _ in project_ids)})"
                sources = [dict(row) for row in conn.execute(sources_query_for_projects, project_ids).fetchall()]

                # 3. จัดกลุ่มใส่ Project
                for p in projects:
                    p['sources'] = [s for s in sources if s['project_id'] == p['id']]

                return projects
        except Exception as e:
            logger.error(f"❌ list_projects (with sources) Error: {e}")
            return []

    async def create_project(self, user_id: int, project_name: str, objective: str = "") -> Optional[int]:
        """สร้างโปรเจกต์ใหม่และส่งคืน ID"""
        query = """
            INSERT INTO core_projects (user_id, project_name, objective, status)
            VALUES (?, ?, ?, 'active')
        """
        try:
            with self._get_conn() as conn:
                cursor = conn.execute(query, (user_id, project_name, objective))
                conn.commit()
                # SQLite returns last row id
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"❌ create_project Error: {e}")
            return None

    async def update_project(self, user_id: int, project_id: int, project_name: str, objective: str = "") -> bool:
        """อัปเดตข้อมูลโปรเจกต์ที่มีอยู่"""
        query = """
            UPDATE core_projects 
            SET project_name = ?, objective = ?
            WHERE id = ? AND user_id = ?
        """
        try:
            with self._get_conn() as conn:
                cursor = conn.execute(query, (project_name, objective, project_id, user_id))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"❌ update_project Error: {e}")
            return False

    async def get_project_tree(self, user_id: int) -> List[Dict]:
        """ดึงข้อมูลโปรเจกต์และไฟล์จริง (ดึงทั้งหมดเพื่อตรวจสอบ)"""
        # 1. ปรับ Query ให้ดึงโปรเจกต์ทั้งหมดที่มีในระบบก่อน (เพื่อหาว่าข้อมูลจริงอยู่ที่ไหน)
        projects_query = "SELECT id, project_name, user_id FROM core_projects ORDER BY id DESC"
        sources_query = "SELECT id as source_id, project_id, filename, status, metadata_json FROM sources ORDER BY id DESC"

        try:
            with self._get_conn() as conn:
                # ดึงโปรเจกต์ทั้งหมด (Temporary remove WHERE user_id)
                projects = [dict(row) for row in conn.execute(projects_query).fetchall()]
                
                if not projects:
                    logger.warning("🔎 No projects found at all in master_vault.db")
                    return []

                # ดึง Sources ทั้งหมด
                sources = [dict(row) for row in conn.execute(sources_query).fetchall()]

                # Parse Metadata (display_name)
                for s in sources:
                    try:
                        s['display_name'] = s['filename']
                        if s.get('metadata_json'):
                            meta = json.loads(s['metadata_json']) if isinstance(s['metadata_json'], str) else s['metadata_json']
                            s['display_name'] = meta.get('ai_metadata', {}).get('title') or s['filename']
                    except:
                        s['display_name'] = s['filename']

                # Grouping
                for p in projects:
                    p['sources'] = [s for s in sources if s['project_id'] == p['id']]
                    logger.info(f"📁 Project '{p['project_name']}' (ID:{p['id']}) has {len(p['sources'])} files.")

                return projects
        except Exception as e:
            logger.error(f"❌ get_project_tree Error: {e}")
            return []

    # --- 🛡️ Section 3: Project Ownership (User Vault) ---

    async def get_project_owner(self, user_id: int, project_id: int) -> bool:
        """ตรวจสอบเจ้าของโครงการในไฟล์ user_x.db ของแต่ละคน"""
        query = "SELECT id FROM core_projects WHERE id = ? AND user_id = ?"
        try:
            # ✅ _get_conn() จะใช้ self.user_id อยู่แล้ว
            with self._get_conn() as conn:
                row = conn.execute(query, (project_id, user_id)).fetchone()
                return True if row else False
        except Exception as e:
            logger.error(f"❌ get_project_owner Error: {e}")
            return False
    
    async def log_usage(self, project_id, usage_data, feature):
        query = "INSERT INTO core_usage_logs (project_id, feature_name, total_tokens) VALUES (?, ?, ?)"
        with self.db.get_connection() as conn:
            conn.execute(query, (project_id, feature, usage_data.get('total_token_count', 0)))
            conn.commit()
