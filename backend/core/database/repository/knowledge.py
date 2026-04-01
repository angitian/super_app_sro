import re
import json
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger("KnowledgeRepository")

class KnowledgeRepository:
    def __init__(self, db_manager, user_id: int = None):
        self.db = db_manager
        self.user_id = user_id

    def _get_conn(self, use_master: bool = False):
        if use_master:
            return self.db.get_connection()
        return self.db.get_connection(user_id=self.user_id)

    # --- 🧠 Section 1: Entity Management (Internal Version) ---

    async def _find_or_create_entity_internal(self, conn, name: str, category: str = None) -> int:
        """[Atomic] รับ conn จากฟังก์ชันแม่เพื่อทำงานภายใต้ Transaction เดียวกัน"""
        if not name:
            return 0
        name = name.strip()
        select_query = "SELECT id FROM core_entities WHERE standard_name = ?"
        insert_query = "INSERT INTO core_entities (standard_name, category, status) VALUES (?, ?, 'active')"
        
        # ✅ ดึงข้อมูลแบบ Dict ตามกุญแจที่ตั้งไว้ใน connection.py
        row = conn.execute(select_query, (name,)).fetchone()
        if row:
            return row['id'] 
        
        cursor = conn.execute(insert_query, (name, category))
        return cursor.lastrowid

    async def find_or_create_entity(self, name: str, category: str = None) -> int:
        """เวอร์ชันปกติสำหรับเรียกใช้จากภายนอก"""
        try:
            with self._get_conn() as conn:
                res = await self._find_or_create_entity_internal(conn, name, category)
                conn.commit()
                return res
        except Exception as e:
            logger.error(f"❌ find_or_create_entity Error: {e}")
            return 0

    async def _insert_sro_internal(self, conn, project_id, source_id, chunk_id, sro) -> tuple:
        """รับ conn มาใช้งานต่อ ไม่มีการเปิด Connection ใหม่"""
        # ✅ ส่งต่อ conn เข้าไป
        sub_id = await self._find_or_create_entity_internal(conn, sro.get('subject'), sro.get('subject_type'))
        obj_id = await self._find_or_create_entity_internal(conn, sro.get('object'), sro.get('object_type'))

        if not (sub_id and obj_id):
            return 0, 0

        query = """
            INSERT INTO knowledge_graph (
                project_id, source_id, chunk_id, 
                subject_entity_id, object_entity_id, relation, 
                confidence_score, raw_evidence
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        cursor = conn.execute(query, (
            project_id, source_id, chunk_id,
            sub_id, obj_id, 
            sro.get('relation'),
            sro.get('confidence_score', 0.8),
            sro.get('raw_evidence', '')
        ))
        return cursor.lastrowid, sub_id
    
    # --- 🔗 Section 2: Knowledge Graph (SRO) ---

    async def save_knowledge_batch_v58(self, project_id: int, source_id: int, chunk_id: int, sro_list: List[Dict]):
        if not sro_list: return [] # ✅ คืนค่า List ว่างแทน None

        inserted_ids = [] # ✅ 1. สร้างตัวแปรเก็บ IDs ทั้งหมด
        try:
            with self._get_conn() as conn:
                conn.execute("BEGIN IMMEDIATE")
                
                success_count = 0
                for sro in sro_list:
                    kg_id, sub_id = await self._insert_sro_internal(conn, project_id, source_id, chunk_id, sro)
                    
                    if not kg_id: 
                        # inserted_ids.append(None) # หรือใส่ None เพื่อรักษาลำดับ Index ให้ตรงกับ sro_list
                        continue

                    inserted_ids.append(kg_id) # ✅ 2. เก็บ ID ที่บันทึกสำเร็จลงในรายการ

                    stats = sro.get("stats")
                    if stats and any(v is not None for v in stats.values()):
                        query_stats = """
                            INSERT OR REPLACE INTO res_experimental_context 
                            (kg_id, source_id, treatment_entity_id, sample_size, p_value, statistical_method, control_condition)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        """
                        p_val = self._clean_float(stats.get("p_value"))
                        n_val = self._clean_int(stats.get("sample_size"))
                        
                        if p_val is not None or n_val is not None:
                            conn.execute(query_stats, (
                                kg_id, source_id, sub_id, n_val, p_val,
                                stats.get("test_method"), 
                                stats.get("control_condition")
                            ))
                    success_count += 1
                
                conn.commit()
                logger.info(f"💾 [Source {source_id}] Saved {success_count} SROs (Chunk {chunk_id})")
                
                return inserted_ids # ✅ 3. Return รายการ IDs กลับไปให้ Extractor

        except Exception as e:
            logger.error(f"❌ save_knowledge_batch_v58 Critical Error: {e}")
            raise e
        
    async def save_sro_batch(self, project_id: int, source_id: int, chunk_id: int, sro_list: List[Dict]):
            """
            [Adapter/Alias] เพื่อรองรับการเรียกใช้งานจาก Core เดิม
            โดยส่งต่อข้อมูลไปยัง Master Method v.5.8
            """
            # ส่งต่อ Parameter ทั้งหมดไปยังฟังก์ชันใหม่ที่คุณสร้างไว้
            return await self.save_knowledge_batch_v58(
                project_id=project_id,
                source_id=source_id,
                chunk_id=chunk_id,
                sro_list=sro_list
            )


    async def get_graph_by_project(self, project_id: int) -> List[Dict]:
        """ดึงข้อมูลกราฟทั้งหมดเพื่อส่งให้ระบบวิเคราะห์เชิงลึก"""
        query = """
            SELECT 
                kg.id, 
                kg.project_id, 
                kg.relation, 
                kg.causal_direction, 
                kg.confidence_score, 
                kg.raw_evidence,
                s.standard_name AS subject, 
                o.standard_name AS object
            FROM knowledge_graph kg
            JOIN core_entities s ON kg.subject_entity_id = s.id
            JOIN core_entities o ON kg.object_entity_id = o.id
            WHERE kg.project_id = ?
        """
        try:
            with self._get_conn() as conn:
                #conn.row_factory = sqlite3.Row
                rows = conn.execute(query, (project_id,)).fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ get_graph_by_project Error: {e}")
            return []

    # --- ⚖️ Section 3: Deep Intelligence Support ---

    async def update_sro_intelligence(self, sro_id: int, reliability_score: float, risk_level: str, direction: str):
        """
        [v.5.8 Industrial Update] 
        อัปเดตผลการประเมินความเชื่อมั่นและทิศทางเชิงเหตุผลลง Graph
        """
        query = """
            UPDATE knowledge_graph 
            SET confidence_score = ?, 
                impact_intensity = ?,
                causal_direction = ?
            WHERE id = ?
        """
        try:
            with self._get_conn() as conn:
                conn.execute(query, (reliability_score, risk_level, direction, sro_id))
                conn.commit()
        except Exception as e:
            logger.error(f"❌ update_sro_intelligence Error (ID {sro_id}): {e}")

    async def bulk_update_sro_intelligence(self, updates: List[tuple]):
        """
        [NEW] อัปเดตข้อมูล Intelligence พร้อมกันหลายรายการ (Batch Write)
        :param updates: List ของ Tuple (reliability_score, risk_level, direction, sro_id)
        """
        if not updates:
            return
        query = """
            UPDATE knowledge_graph 
            SET confidence_score = ?, 
                impact_intensity = ?,
                causal_direction = ?
            WHERE id = ?
        """
        try:
            with self._get_conn() as conn:
                conn.executemany(query, updates)
                conn.commit()
                # logger.info(f"✅ Bulk Update: บันทึกข้อมูลวิเคราะห์ {len(updates)} รายการสำเร็จ")
        except Exception as e:
            logger.error(f"❌ bulk_update_sro_intelligence Error: {e}")

    async def get_causal_chain(self, project_id: int) -> List[Dict]:
        """
        [v.5.9.3 Optimized] ดึง SRO พร้อมข้อมูลสถิติ (n, p) 
        เพื่อใช้ในการคำนวณ Reliability Score และทำ Synthesis Report
        """
        query = """
            SELECT 
                kg.*, 
                s.standard_name as subject_name, 
                s.category as subject_category, -- ดึงประเภทตัวแปรต้น
                o.standard_name as object_name,
                o.category as object_category,  -- ดึงประเภทตัวแปรตาม
                rec.sample_size,
                rec.p_value
            FROM knowledge_graph kg
            JOIN core_entities s ON kg.subject_entity_id = s.id
            JOIN core_entities o ON kg.object_entity_id = o.id
            LEFT JOIN res_experimental_context rec ON kg.id = rec.kg_id 
            WHERE kg.project_id = ?
        """
        try:
            with self._get_conn() as conn:
                #conn.row_factory = sqlite3.Row
                rows = conn.execute(query, (project_id,)).fetchall()
                
                # แปลงเป็น list of dict เพื่อให้ Classifier และ SynthesisEngine ใช้งานง่าย
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ get_causal_chain Error: {e}")
            return []

    async def update_entity_embeddings(self, entity_ids: List[int], vectors: List[List[float]]):
        """เวอร์ชันปรับปรุง: ใช้ executemany เพื่อลดโอกาสเกิด DB Lock"""
        query = "UPDATE core_entities SET embedding = ? WHERE id = ?"
        try:
            # เตรียมข้อมูลในรูปแบบ [(vector_json, id), (vector_json, id), ...]
            data = [(json.dumps(vec), eid) for eid, vec in zip(entity_ids, vectors)]
            
            with self._get_conn() as conn:
                conn.executemany(query, data)
                conn.commit()
                logger.info(f"✅ บันทึก Vector สำหรับ {len(entity_ids)} รายการสำเร็จ")
        except Exception as e:
            logger.error(f"❌ update_entity_embeddings Error: {e}")

    async def update_entity_category(self, project_id: int, entity_id: int, category: str):
        """อัปเดตบทบาทของ Entity ในโปรเจกต์ (upstream/mechanism/outcome)"""
        # หมายเหตุ: ใน Schema ปัจจุบัน คอลัมน์ category อยู่ใน core_entities
        # แต่ในความหมายของ SRO บทบาทนี้อาจจะผันแปรตามโปรเจกต์ (อนาคตอาจต้องมีตารางแยก)
        query = "UPDATE core_entities SET category = ? WHERE id = ?"
        try:
            with self._get_conn() as conn:
                conn.execute(query, (category, entity_id))
                conn.commit()
        except Exception as e:
            logger.error(f"❌ update_entity_category Error: {e}")

    async def bulk_update_entity_category(self, updates: List[tuple]):
        """[NEW] บันทึกบทบาท Entity แบบกลุ่ม"""
        query = "UPDATE core_entities SET category = ? WHERE id = ?"
        try:
            with self._get_conn() as conn:
                conn.executemany(query, updates)
                conn.commit()
        except Exception as e:
            logger.error(f"❌ bulk_update_entity_category Error: {e}")

    async def bulk_insert_kg_evidence(self, evidence_data: List[tuple]):
        """[NEW] บันทึกหลักฐาน (Evidence) แบบกลุ่ม"""
        query = """
            INSERT INTO kg_evidence (kg_id, raw_evidence_text, chunk_id) 
            VALUES (?, ?, ?)
        """
        try:
            with self._get_conn() as conn:
                conn.executemany(query, evidence_data)
                conn.commit()
        except Exception as e:
            logger.error(f"❌ bulk_insert_kg_evidence Error: {e}")

    async def save_bibliography_batch(self, source_id: int, bibliography_list: List[Dict[str, Any]]):
        """
        Save bibliography references extracted from paper chunks
        :param source_id: Source ID of the paper
        :param bibliography_list: List of bibliography entries with raw_text and parsed_metadata
        """
        if not bibliography_list:
            return []
        
        inserted_ids = []
        try:
            with self._get_conn() as conn:
                conn.execute("BEGIN IMMEDIATE")
                
                for bib_entry in bibliography_list:
                    raw_text = bib_entry.get('raw_text', '')
                    parsed_metadata = bib_entry.get('parsed_metadata', {})
                    
                    # Convert parsed metadata to JSON string
                    metadata_json = json.dumps(parsed_metadata) if parsed_metadata else None
                    
                    query = """
                        INSERT INTO res_bibliography (source_id, raw_reference_text, parsed_metadata_json)
                        VALUES (?, ?, ?)
                    """
                    cursor = conn.execute(query, (source_id, raw_text, metadata_json))
                    inserted_ids.append(cursor.lastrowid)
                
                conn.commit()
                logger.info(f"💾 [Source {source_id}] Saved {len(inserted_ids)} bibliography entries")
                return inserted_ids
                
        except Exception as e:
            logger.error(f"❌ save_bibliography_batch Error: {e}")
            raise e

    async def get_bibliography_by_source(self, source_id: int) -> List[Dict[str, Any]]:
        """
        Retrieve bibliography entries for a specific source
        :param source_id: Source ID of the paper
        :return: List of bibliography entries
        """
        try:
            with self._get_conn() as conn:
                query = """
                    SELECT id, raw_reference_text, parsed_metadata_json
                    FROM res_bibliography
                    WHERE source_id = ?
                    ORDER BY id
                """
                rows = conn.execute(query, (source_id,)).fetchall()
                
                bibliography = []
                for row in rows:
                    entry = {
                        'id': row['id'],
                        'raw_text': row['raw_reference_text'],
                        'parsed_metadata': json.loads(row['parsed_metadata_json']) if row['parsed_metadata_json'] else {}
                    }
                    bibliography.append(entry)
                
                return bibliography
                
        except Exception as e:
            logger.error(f"❌ get_bibliography_by_source Error: {e}")
            return []

    def _clean_float(self, val) -> Optional[float]:
        """
        ล้างค่า String ให้เหลือเฉพาะตัวเลข Float 
        รองรับ: 'p < 0.05', '.001', '1.2e-3', '0.01 (sig)'
        """
        if val is None or val == "":
            return None
        try:
            # แปลงเป็น string และล้างช่องว่าง
            s_val = str(val).lower().strip()
            
            # Regex สำหรับดึงตัวเลข float ชุดแรก รวมถึงรูปแบบ .001 และ 1e-3
            match = re.search(r"[-+]?\d*\.\d+|\d+\.?\d*[eE][-+]?\d+|[-+]?\d+", s_val)
            
            if match:
                return float(match.group())
            return None
        except Exception:
            return None

    def _clean_int(self, val) -> Optional[int]:
        """ล้างค่ากลุ่มตัวอย่าง n"""
        try:
            if val is None or val == "":
                return None
            return int(float(val)) # แปลงผ่าน float เผื่อ AI ส่ง "12.0"
        except Exception:
            return None