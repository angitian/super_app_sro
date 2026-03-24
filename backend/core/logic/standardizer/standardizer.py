import logging
import os
import yaml
import re
import json
import asyncio
from typing import List, Dict, Any, Optional

# --- 🔌 Import Correct Components ---
from backend.core.database.repository import MasterRepository
from backend.core.logic.utils.json_helper import JSONHelper
from backend.core.logic.standardizer.prompts import ENTITY_RESOLVE_PROMPT

logger = logging.getLogger("EntityStandardizer")

# 🛡️ Configuration Flag สำหรับโหมดรื้อถอนฐานข้อมูล
# สามารถตั้งค่าผ่าน Environment Variable หรือ Config File ได้ในอนาคต
REFRACTORING_MODE = False 

class EntityStandardizer:
    def __init__(self, repo: MasterRepository, ai_service=None, config_path: str = "configs/core_settings.yaml"):
        self.repo = repo
        self.ai_service = ai_service
        
        # 🛡️ [Configurability Layer] โหลดค่าจากไฟล์ภายนอก
        self.settings = self._load_settings(config_path)
        
        # ดึงค่าผ่าน settings แทนการ Hard-code
        self.threshold = self.settings.get('threshold', 0.70)
        self.batch_size = self.settings.get('batch_size', 100)
        self.refactoring_mode = self.settings.get('refactoring_mode', False)

        if self.refactoring_mode:
            logger.warning("🛡️ [Guardian] Active: REFACTORING_MODE is ON (DB Bypass Enabled)")

    def _load_settings(self, path: str) -> Dict:
        """Helper สำหรับโหลดค่าจาก YAML (Industrial Style)"""
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    full_config = yaml.safe_load(f)
                    return full_config.get('standardizer', {})
        except Exception as e:
            logger.error(f"⚠️ ไม่สามารถโหลด Config ได้ (ใช้ค่า Default): {e}")
        return {}

    async def standardize_entities_for_project(self, context: Any):
        """Phase 2: จัดระเบียบ Entity พร้อมระบบตรวจสอบความถูกต้อง (Validation Layer)"""
        logger.info(f"🧹 [Standardization] เริ่มวิเคราะห์ความซ้ำซ้อน Project ID: {context.project_id}")
        
        # 1. ดึง Entity ที่มีอยู่ในกราฟ (Handle Missing DB Gracefully)
        entities = await self._get_project_entities(context.project_id)
        if not entities:
            status_msg = "โหมดรื้อถอน" if REFRACTORING_MODE else "ข้อมูลสะอาดแล้ว"
            logger.info(f"✅ [{status_msg}] ไม่พบ Entity ที่ต้องจัดระเบียบ")
            return

        raw_names = list(set([ent['name'] for ent in entities]))
        logger.info(f"🔍 พบ {len(raw_names)} entities ที่ต้องตรวจสอบ...")
        
        if self.ai_service:
            for i in range(0, len(raw_names), self.batch_size):
                batch = raw_names[i:i + self.batch_size]
                logger.info(f"📦 Processing Batch {i//self.batch_size + 1}")
                
                # AI วิเคราะห์หาตัวตนที่ซ้ำกัน (standard_name)
                resolved_map = await self._ai_resolve_entities(batch, context)
                
                # 2. ทำการยุบรวมด้วยระบบ Atomic Transaction
                for raw_name, target_id in resolved_map.items():
                    source_id = next((e['id'] for e in entities if e['name'] == raw_name), None)
                    
                    # 🛡️ Validation 1: ป้องกัน Self-merging หรือข้อมูลไม่มีตัวตน
                    if source_id and target_id and source_id != target_id:
                        await self._safe_merge_process(source_id, target_id, raw_name)
                    else:
                        if source_id == target_id:
                            logger.debug(f"⏭️ Skip merge: '{raw_name}' เป็นโหนดมาตรฐานอยู่แล้ว")
        else:
            logger.warning("⚠️ AI Service ไม่พร้อมใช้งาน ข้ามขั้นตอนการจัดระเบียบ")

    async def _safe_merge_process(self, source_id: int, target_id: int, source_name: str):
        """
        [v.6.1.0 Atomic Hub] ยุบรวมโหนดและโอนถ่ายบทบาท (Category)
        เพื่อให้ Key Drivers/Outcomes ในรายงานไม่เป็น Unknown
        """
        if self.refactoring_mode:
            logger.warning(f"🛡️ [Refactoring Mode] Skip Database Update: '{source_name}' -> ID:{target_id}")
            return

        try:
            with self.repo.get_connection() as conn:
                try:
                    conn.execute("BEGIN IMMEDIATE")
                    conn.execute("PRAGMA foreign_keys = OFF;")
                    
                    # 1. 🔗 โอนถ่ายความสัมพันธ์ (สร้าง Hub Node)
                    conn.execute("UPDATE knowledge_graph SET subject_entity_id = ? WHERE subject_entity_id = ?", (target_id, source_id))
                    conn.execute("UPDATE knowledge_graph SET object_entity_id = ? WHERE object_entity_id = ?", (target_id, source_id))
                    
                    # 2. 📊 โอนถ่ายข้อมูลสถิติ (p-value / sample size)
                    conn.execute("UPDATE res_experimental_context SET treatment_entity_id = ? WHERE treatment_entity_id = ?", (target_id, source_id))

                    # 3. 🎯 อัปเดตตาราง res_entity_map (ดึงค่า standard_name ของโหนดแม่มาใช้)
                    # เราใช้ subquery เพื่อดึงชื่อมาตรฐานที่ถูกต้องของ target_id มาใส่ให้ raw_name ของ source
                    update_map_query = """
                        UPDATE res_entity_map 
                        SET standard_name = (SELECT standard_name FROM core_entities WHERE id = ?),
                            confidence = MIN(confidence + 0.1, 1.0)
                        WHERE raw_name = ?
                    """
                    conn.execute(update_map_query, (target_id, source_name))

                    # 4. 🧬 [จุดแก้สำคัญ] โอนถ่าย Category (บทบาท) เพื่อให้รายงานไม่เป็น Unknown
                    # ใช้ COALESCE เพื่อให้มั่นใจว่าถ้าโหนดแม่ไม่มี category จะใช้ของโหนดลูก (source) แทน
                    update_category_query = """
                        UPDATE res_entity_map 
                        SET category = (
                            SELECT category FROM res_entity_map 
                            WHERE raw_name = ? OR standard_name = (SELECT standard_name FROM core_entities WHERE id = ?)
                            ORDER BY CASE WHEN category IN ('Treatment', 'Outcome') THEN 1 ELSE 2 END
                            LIMIT 1
                        )
                        WHERE standard_name = (SELECT standard_name FROM core_entities WHERE id = ?)
                    """
                    # ส่งค่า: source_name, target_id, target_id
                    conn.execute(update_category_query, (source_name, target_id, target_id))

                    # 5. 📝 บันทึกประวัติและสถานะในตารางหลัก
                    conn.execute("UPDATE core_entities SET merged_into_id = ?, status = 'merged' WHERE id = ?", (target_id, source_id))
                    
                    # 6. 🏷️ จัดการ Alias เพื่อความสมบูรณ์ของระบบ Search
                    conn.execute("UPDATE OR IGNORE entity_aliases SET entity_id = ? WHERE entity_id = ?", (target_id, source_id))
                    conn.execute("INSERT OR IGNORE INTO entity_aliases (entity_id, alias_name) VALUES (?, ?)", (target_id, source_name))
                    
                    conn.commit()
                    logger.debug(f"🤝 [Merge Success] '{source_name}' -> ID:{target_id} (Category & Stats Transferred)")
                    
                except Exception as inner_e:
                    conn.rollback()
                    logger.error(f"❌ [Merge Failed] {source_name}: {inner_e}")
                    raise inner_e 
                finally:
                    conn.execute("PRAGMA foreign_keys = ON;")
                    
        except Exception as e:
            logger.error(f"❌ [Connection Error] Merge process interrupted: {e}")
                    
        
    async def _ai_resolve_entities(self, names: List[str], context: Any) -> Dict[str, int]:
        if not names: return {}
        
        formatted_list = "\n".join([f"- {n}" for n in names])
        try:
            # 🛠️ จุดแก้ที่ 1: ปรับ Prompt ให้ AI ยุบรวมโหนดแบบดุดัน (Aggressive Merging)
            # และสั่งให้ AI ระบุความสำคัญ (Confidence/Importance) เพื่อใช้ระบุ Key Drivers
            instruction = (
                "ACT AS A RESEARCH DOMAIN EXPERT: Your goal is to consolidate entities into core scientific variables. "
                "MERGE synonyms aggressively: e.g., 'Shoot dry weight', 'Shoot mass', 'Above-ground biomass' -> 'Shoot Biomass'. "
                "MERGE variations of light treatments: e.g., 'Far-red LED', 'Supplemental FR light' -> 'Far-Red Light'. "
                "IDENTIFY CATEGORIES: 'Treatment' (Independent variables), 'Outcome' (Dependent variables), or 'Mechanism'. "
                "Return JSON with 'standard_name', 'category', 'aliases', and 'confidence' (0.0-1.0)."
            )

            response, _ = await self.ai_service.process_with_prompt(
                system_prompt=ENTITY_RESOLVE_PROMPT,
                user_content=f"{instruction}\n\nProject Entities:\n{formatted_list}"
            )
            
            data = JSONHelper.repair_and_parse(response)
            resolved_map = {}
            
            if data and "mappings" in data:
                with self.repo.get_connection() as conn:
                    conn.execute("BEGIN IMMEDIATE")
                    
                    for item in data["mappings"]:
                        std_name = item.get("standard_name")
                        if not std_name: continue
                        
                        # ✅ จุดแก้ที่ 2: ใช้ _find_or_create_entity_internal ที่รับ conn เพื่อป้องกัน Deadlock
                        std_id = await self.repo.knowledge._find_or_create_entity_internal(
                            conn, 
                            std_name, 
                            item.get("category", "general")
                        )
                        
                        # บันทึกข้อมูลลง res_entity_map พร้อม Confidence ที่ได้จาก AI
                        # ข้อมูลนี้จะถูก Synthesis Engine ดึงไปวิเคราะห์หา Key Drivers
                        for alias in item.get("aliases", []):
                            resolved_map[alias] = std_id
                            conn.execute("""
                                INSERT OR REPLACE INTO res_entity_map 
                                (project_id, raw_name, standard_name, confidence) 
                                VALUES (?, ?, ?, ?)
                            """, (
                                context.project_id, 
                                alias, 
                                std_name, 
                                item.get("confidence", 0.95) # ให้คะแนนสูงขึ้นถ้ามีการยุบรวมสำเร็จ
                            ))
                    
                    conn.commit() 
                
                return resolved_map
        except Exception as e:
            logger.error(f"❌ [AI Error] การวิเคราะห์ Batch ล้มเหลว: {e}")
            return {}

    async def _get_project_entities(self, project_id: int) -> List[Dict]:
        """ดึงเฉพาะโหนดที่ยังไม่ถูก Merge และรองรับโหมดรื้อถอน (Refactoring Mode)"""
        if REFRACTORING_MODE:
            logger.warning("⚠️ Database Bypass: Returning Stub Data for Testing")
            return [{"id": 1, "name": "Mock Entity A"}, {"id": 2, "name": "Mock Entity B"}]

        query = """
            SELECT DISTINCT e.id, e.standard_name as name
            FROM core_entities e
            WHERE e.merged_into_id IS NULL AND (
                -- ดึง Entity ที่มีความสัมพันธ์ในโปรเจกต์นี้
                EXISTS (
                    SELECT 1 FROM knowledge_graph kg 
                    WHERE (kg.subject_entity_id = e.id OR kg.object_entity_id = e.id) 
                    AND kg.project_id = ?
                )
                OR 
                -- ดึง Entity ที่มีข้อมูลสถิติในโปรเจกต์นี้
                EXISTS (
                    SELECT 1 FROM res_experimental_context rec 
                    JOIN sources s ON rec.source_id = s.id
                    WHERE rec.treatment_entity_id = e.id 
                    AND s.project_id = ?
                )
            )
        """

        # ⚠️ สำคัญ: เนื่องจากมีเครื่องหมาย '?' 2 จุด คุณต้องส่ง project_id ไป 2 ครั้ง
        try:
            with self.repo.get_connection() as conn:
                # ❌ ลบบรรทัดนี้: conn.row_factory = self._dict_factory
                # ✅ ใช้ค่าเริ่มต้นจาก connection.py ได้เลย
                return conn.execute(query, (project_id, project_id)).fetchall()
        except Exception as e:
            logger.error(f"❌ [DB Error] ไม่สามารถดึงข้อมูล Entity: {e}")
            return []

    def _dict_factory(self, cursor, row):
        """แปลงผลลัพธ์ SQL เป็น List of Dictionaries"""
        return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}