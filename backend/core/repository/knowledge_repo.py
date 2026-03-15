# backend/core/database/repository/knowledge.py

import re
import sqlite3
import json
import logging
from typing import List, Optional, Dict, Any
# ตรวจสอบว่า Path ของ Domain ถูกต้อง
try:
    from ..domain.sro import SRODomain 
except ImportError:
    # Fallback กรณีโครงสร้างไฟล์ต่างกันเล็กน้อย
    SRODomain = Any 

logger = logging.getLogger("KnowledgeRepository")

class KnowledgeRepository: # เปลี่ยนชื่อให้สื่อสารชัดเจนขึ้น
    """
    [Layer 1: Database Access - Knowledge Module]
    จัดการด้าน Knowledge Graph (SRO) และ Entity สอดประสานกับระบบ Multi-tenant
    """

    def __init__(self, db_manager, user_id: int = None):
        # ✅ รับ db_manager และ user_id จาก MasterRepository
        self.db = db_manager
        self.user_id = user_id

    def _get_conn(self):
        # ✅ มั่นใจว่าเปิดไฟล์ user_x.db ถูกต้องเสมอ
        return self.db.get_connection(user_id=self.user_id)

    def save_batch(self, sro_list: List[Any], project_id: int) -> bool:
        """บันทึก SRO หลายรายการพร้อมกันในหนึ่ง Transaction"""
        if not sro_list: return True

        # ใช้ Schema ล่าสุด: subject_entity_id, object_entity_id, confidence_score
        query = """
            INSERT INTO knowledge_graph 
            (project_id, source_id, subject_entity_id, relation, object_entity_id, confidence_score, status)
            VALUES (?, ?, ?, ?, ?, ?, 'active')
        """

        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                data = []
                for sro in sro_list:
                    # ดึงข้อมูลจาก Domain Object (ปรับชื่อ field ตาม sro.py ของคุณ)
                    data.append((
                        project_id,
                        getattr(sro, 'source_id', 0),
                        getattr(sro, 'subject_id', 0), 
                        getattr(sro, 'relation', ''),
                        getattr(sro, 'object_id', 0),
                        sro.attributes.get('confidence', 1.0) if hasattr(sro, 'attributes') else 1.0
                    ))
                
                cursor.executemany(query, data)
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"❌ save_batch Error (Project {project_id}): {e}")
            return False

    def get_by_source(self, source_id: int) -> List[Dict]:
        """ดึงข้อมูล SRO ทั้งหมดภายใต้เอกสารต้นฉบับเดียวกัน"""
        query = "SELECT * FROM knowledge_graph WHERE source_id = ?"
        try:
            with self._get_conn() as conn:
                #conn.row_factory = sqlite3.Row
                rows = conn.execute(query, (source_id,)).fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ get_by_source Error (Source {source_id}): {e}")
            return []

    async def update_status(self, sro_id: int, new_status: str) -> bool:
        """อัปเดตสถานะของความสัมพันธ์ (เช่น verified, flagged, archived)"""
        query = "UPDATE knowledge_graph SET status = ? WHERE id = ?"
        try:
            with self._get_conn() as conn:
                conn.execute(query, (new_status, sro_id))
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"❌ update_status Error (SRO ID {sro_id}): {e}")
            return False

    def _map_row_to_domain(self, row: dict) -> Dict[str, Any]:
        """แปลง Row จาก DB เป็นโครงสร้างข้อมูลที่ระบบ Logic เข้าใจ"""
        return {
            "id": row.get('id'),
            "subject_id": row.get('subject_entity_id'),
            "relation": row.get('relation'),
            "object_id": row.get('object_entity_id'),
            "confidence": row.get('confidence_score'),
            "status": row.get('status')
        }

# หมายเหตุ: ไม่ต้องสร้าง Instance ทิ้งไว้ที่นี่ 
# ให้ MasterRepository เป็นผู้จัดการผ่าน constructor