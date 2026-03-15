import sqlite3
import json
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger("InsightRepository")

class InsightRepository:
    """
    [Layer 1: Database Access - Insight Module] v.5.8
    จัดการด้านสถิติโครงการ, Dashboard Progress และผลลัพธ์การสังเคราะห์ (Synthesis)
    """

    def __init__(self, db_manager, user_id: int = None): # ✅ ต้องรับ user_id เพิ่ม
        self.db = db_manager
        self.user_id = user_id # ✅ เก็บค่าไว้ใช้

    def _get_conn(self, use_master: bool = False): # ✅ ปรับให้รับ use_master (โดยเฉพาะใน governance)
        if use_master:
            return self.db.get_connection()
        return self.db.get_connection(user_id=self.user_id) # ✅ ส่ง self.user_id ออกไป

    # --- 📊 Section 1: Dashboard & Project Statistics ---

    async def get_project_stats(self, project_id: int) -> Dict[str, Any]:
        """คำนวณความก้าวหน้าโครงการสำหรับ Progress Bar"""
        query = """
            SELECT 
                COUNT(id) as total_files,
                SUM(total_chunks) as total_chunks,
                SUM(processed_chunks) as processed_chunks,
                CASE 
                    WHEN SUM(total_chunks) > 0 
                    THEN ROUND(CAST(SUM(processed_chunks) AS FLOAT) / SUM(total_chunks) * 100, 2)
                    ELSE 0 
                END as overall_progress
            FROM sources 
            WHERE project_id = ?
        """
        try:
            with self._get_conn() as conn:
                #conn.row_factory = sqlite3.Row
                row = conn.execute(query, (project_id,)).fetchone()
                return dict(row) if row and row['total_files'] > 0 else {"total_files": 0, "overall_progress": 0}
        except Exception as e:
            logger.error(f"❌ get_project_stats Error: {e}")
            return {"total_files": 0, "overall_progress": 0}

    # --- 📝 Section 2: Synthesis Results ---

    async def save_synthesis_result(self, project_id: int, topic: str, summary: str, 
                                   meta_confidence: float = 0.0, synthesis_strategy: str = None):
        """
        บันทึกผลการสังเคราะห์ (v.5.8 Final)
        รองรับทั้งเนื้อหา (summary_text) และ Metadata สำหรับรายงาน Markdown
        """
        # ปรับ Query ให้ครอบคลุมทุกคอลัมน์ที่ Reporter ต้องใช้
        query = """
            INSERT INTO synthesis_results (
                project_id, 
                insight_topic, 
                summary_text, 
                synthesis_note, 
                meta_confidence, 
                synthesis_strategy
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """
        try:
            with self._get_conn() as conn:
                # 1. บันทึก summary ลงทั้ง summary_text และ synthesis_note เพื่อความปลอดภัย
                # 2. บันทึก meta_confidence เพื่อให้รายงานไม่เป็น 0.0%
                # 3. บันทึก strategy เพื่อให้รายงานไม่เป็น None
                conn.execute(query, (
                    project_id, 
                    topic, 
                    summary, 
                    summary, 
                    meta_confidence, 
                    synthesis_strategy
                ))
                conn.commit()
                logger.info(f"✅ บันทึก Synthesis พร้อม Metadata สำหรับ Project {project_id} สำเร็จ")
        except Exception as e:
            logger.error(f"❌ save_synthesis_result Error: {e}")

    # --- 🔍 Section 3: AI Asset Readiness (Vector Status) ---

    async def get_embedding_status(self, project_id: int) -> Dict[str, int]:
        """ตรวจสอบสถานะ Vector Embedding ของ Entity ทั้งหมด"""
        query = """
            SELECT 
                COUNT(id) as total_entities,
                SUM(CASE WHEN embedding IS NOT NULL THEN 1 ELSE 0 END) as total_embedded
            FROM core_entities 
            WHERE project_id = ? AND status = 'active'
        """
        try:
            with self._get_conn() as conn:
                #conn.row_factory = sqlite3.Row
                row = conn.execute(query, (project_id,)).fetchone()
                return dict(row) if row else {"total_entities": 0, "total_embedded": 0}
        except Exception as e:
            logger.error(f"❌ get_embedding_status Error: {e}")
            return {"total_entities": 0, "total_embedded": 0}
    
    async def get_pending_embedding_entities(self, project_id: int) -> List[Dict]:
        """ดึงรายการ Entity ที่รอทำ Vector (ใช้ใน Embedder Worker)"""
        query = """
            SELECT id, standard_name, category 
            FROM core_entities 
            WHERE project_id = ? AND embedding IS NULL AND status = 'active'
        """
        try:
            with self._get_conn() as conn:
                #conn.row_factory = sqlite3.Row
                rows = conn.execute(query, (project_id,)).fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ get_pending_embedding_entities Error: {e}")
            return []
    
    # --- 🧩 Section 4: Cluster & Graph Roles (เพิ่มเพื่อแก้ปัญหารายงานเป็น 0) ---

    async def get_project_clusters(self, project_id: int) -> List[Dict]:
        """ดึงข้อมูลกลุ่มความรู้ (Clusters) ที่ได้จากการจัดกลุ่มเพื่อนำไปใส่ในรายงาน"""
        query = """
            SELECT standard_name as cluster_name, 
                   GROUP_CONCAT(raw_name, ', ') as members
            FROM res_entity_map
            WHERE project_id = ?
            GROUP BY standard_name
            HAVING COUNT(raw_name) > 1
        """
        try:
            with self._get_conn() as conn:
                rows = conn.execute(query, (project_id,)).fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ get_project_clusters Error: {e}")
            return []

    async def get_entity_causal_roles(self, project_id: int) -> List[Dict]:
        """ดึงบทบาทต้นน้ำ (Key Drivers) และปลายน้ำ (Outcomes) จาก Schema v.5.2"""
        # แก้ไข: ใช้ตาราง res_entity_map และคอลัมน์ category แทน metadata
        query = """
            SELECT DISTINCT standard_name as name, 
                category as role
            FROM res_entity_map
            WHERE project_id = ? 
            AND category IN ('upstream', 'outcome', 'mechanism')
            AND category IS NOT NULL
        """
        try:
            with self._get_conn() as conn:
                # ดึงข้อมูลผ่าน connection ปกติ
                rows = conn.execute(query, (project_id,)).fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ get_entity_causal_roles Error: {e}")
            return []