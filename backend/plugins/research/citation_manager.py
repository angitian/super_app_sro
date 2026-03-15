import os
import json
import fitz  # PyMuPDF
from typing import List, Dict, Optional
from loguru import logger
import re

class CitationManager:
    def __init__(self, ai_service, repo):
        self.ai_service = ai_service
        self.repo = repo
        self.ref_keywords = ["references", "literature cited", "bibliography", "sources"]

    async def _query(self, sql: str, params: tuple = ()):
        """
        [v.6.0.1 Ultimate Fallback] 
        แก้ปัญหา AttributeError โดยการค้นหาช่องทางรัน SQL จากโครงสร้าง Repository
        """
        try:
            # 1. รวบรวมเป้าหมายที่อาจจะมีเมธอดรัน SQL (ลำดับ: storage > repo)
            targets = []
            if hasattr(self.repo, 'storage'):
                targets.append(self.repo.storage)
            targets.append(self.repo)
            
            # 2. ค้นหาเมธอด (Priority: execute_schema > execute)
            for target in targets:
                for method_name in ['execute_schema', 'execute']:
                    method = getattr(target, method_name, None)
                    if method and callable(method):
                        # เรียกใช้งานเมธอดที่พบ
                        result = await method(sql, params)
                        # ตรวจสอบว่าผลลัพธ์เป็น None หรือไม่ (กรณี INSERT/UPDATE บางแบบ)
                        return result if result is not None else []

            # 3. แจ้งเตือนหากไม่พบช่องทางรัน SQL จริงๆ
            logger.error(f"🚫 Critical: ไม่พบเมธอดสำหรับรัน SQL ใน {type(self.repo).__name__} หรือ Storage")
            logger.info("💡 คำแนะนำ: ตรวจสอบว่า StorageRepository ใน storage.py มีเมธอด 'execute' หรือไม่")
            return []
        except Exception as e:
            logger.error(f"⚠️ SQL Execution Exception: {e}")
            return []

    async def process_paper_metadata(self, source_id: int, file_path: str):
        try:
            # ✅ 1. ตรวจสอบ Metadata เดิม
            existing = await self._query("SELECT id FROM res_papers WHERE source_id = ?", (source_id,))
            
            if existing and len(existing) > 0:
                logger.info(f"⏭️ [Resume] Source {source_id} Metadata exists.")
                
                # ✅ 2. แก้ไขจุดที่พัง: ตรวจสอบ Bibliography
                existing_bib = await self._query(
                    "SELECT COUNT(*) as count FROM res_bibliography WHERE source_id = ?", 
                    (source_id,)
                )
                
                # ตรวจสอบว่าเป็น list และมีข้อมูลข้างในหรือไม่
                if existing_bib and isinstance(existing_bib, list) and len(existing_bib) > 0:
                    # ดึง dict ตัวแรกออกมาจาก list ก่อนเรียก .get()
                    count = existing_bib[0].get('count', 0)
                    if count > 0:
                        logger.info(f"⏭️ [Resume] Source {source_id} Bibliography exists ({count} entries).")
                        return

            if not os.path.exists(file_path):
                logger.error(f"❌ File not found: {file_path}")
                return

            # สกัดข้อมูล
            with fitz.open(file_path) as doc:
                await self._extract_header_metadata(source_id, doc)
            
            await self.extract_bibliography(source_id, file_path)
            
            logger.info(f"✅ [Success] Citation processing for Source {source_id}")
        except Exception as e:
            # Log ตัวนี้จะแสดงสาเหตุที่แท้จริง
            logger.error(f"❌ [Citation Error] {e}")

    async def _extract_header_metadata(self, source_id: int, doc):
        """สกัดข้อมูลบรรณานุกรมของตัวงานวิจัยเอง"""
        header_text = ""
        for i in range(min(2, len(doc))):
            header_text += doc[i].get_text()

        from backend.plugins.research.prompts import METADATA_PROMPT
        from backend.core.logic.utils.json_helper import JSONHelper
        
        raw_ai_response, usage = await self.ai_service.process_with_prompt(
            system_prompt=METADATA_PROMPT,
            user_content=f"Extract metadata from this research header:\n{header_text}"
        )
        
        response = JSONHelper.repair_and_parse(raw_ai_response)
        if response:
            authors = response.get("authors", [])
            authors_str = ", ".join(authors) if isinstance(authors, list) else str(authors)
            
            upsert_query = """
                INSERT OR REPLACE INTO res_papers (
                    source_id, file_hash, title, authors, publication_year, 
                    journal_name, doi, journal_impact_factor, volume, 
                    issue, pages, citation_count, status
                ) VALUES (?, (SELECT file_hash FROM sources WHERE id = ?), ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'metadata_extracted')
            """
            
            db_handler = self.repo.storage if hasattr(self.repo, 'storage') else self.repo
            await db_handler.execute(upsert_query, (
                source_id, source_id, response.get("title"), authors_str,
                response.get("publication_year"), response.get("journal_name"),
                response.get("doi"), response.get("journal_impact_factor"),
                response.get("volume"), response.get("issue"),
                response.get("pages"), response.get("citation_count")
            ))

    async def extract_bibliography(self, source_id: int, file_path: str):
        """[v.6.0.2] สกัดรายชื่อเอกสารอ้างอิงท้ายเล่มแบบรองรับ Data หลายรูปแบบ"""
        try:
            from backend.core.logic.utils.pdf_service import PDFService
            from backend.plugins.research.prompts import BIBLIOGRAPHY_PROMPT
            from backend.core.logic.utils.json_helper import JSONHelper

            pdf_svc = PDFService()
            full_text = pdf_svc.extract_full_text(file_path)
            if not full_text: return

            # 1. ค้นหาตำแหน่งบรรณานุกรม (เหมือนเดิม)
            lower_text = full_text.lower()
            ref_index = -1
            for kw in self.ref_keywords:
                idx = lower_text.rfind(kw)
                if idx > ref_index: ref_index = idx
            
            bib_context = full_text[ref_index:] if ref_index != -1 else full_text[-5000:]
            
            raw_ai_response, _ = await self.ai_service.process_with_prompt(
                system_prompt=BIBLIOGRAPHY_PROMPT,
                user_content=f"Extract bibliography entries in JSON list format:\n{bib_context[:15000]}"
            )
            
            # 2. Parse และจัดการ Data Type ให้เป็น List เสมอ
            bib_data = JSONHelper.repair_and_parse(raw_ai_response)
            
            if not bib_data:
                logger.warning(f"⚠️ Source {source_id}: AI คืนค่า Bibliography ว่างเปล่า")
                return

            # ✅ แก้ไขการดึง List: รองรับทั้ง AI ที่ส่ง List มาตรงๆ หรือส่ง Dict ที่หุ้ม List ไว้
            bib_list = []
            if isinstance(bib_data, list):
                bib_list = bib_data
            elif isinstance(bib_data, dict):
                # ไล่เช็ค Key ที่เป็นไปได้
                bib_list = bib_data.get("citations") or bib_data.get("references") or bib_data.get("bibliography") or []
            
            # 3. บันทึกลงฐานข้อมูล
            if bib_list and isinstance(bib_list, list):
                db_handler = self.repo.storage if hasattr(self.repo, 'storage') else self.repo
                query = "INSERT INTO res_bibliography (source_id, raw_reference_text, parsed_metadata_json) VALUES (?, ?, ?)"
                
                success_count = 0
                for item in bib_list:
                    # ป้องกันกรณี item ไม่ใช่ dict (เช่น AI พ่น string มาใน list)
                    if not isinstance(item, dict): 
                        continue
                    
                    # สกัดข้อความดิบเพื่อใช้แสดงผลในหน้า Frontend
                    raw_text = item.get('raw_text') or item.get('text') or item.get('citation') or str(item)
                    
                    await db_handler.execute(query, (
                        source_id, 
                        raw_text, 
                        json.dumps(item, ensure_ascii=False)
                    ))
                    success_count += 1
                
                logger.info(f"📚 [Success] Source {source_id}: บันทึกบรรณานุกรมสำเร็จ {success_count} รายการ")
            else:
                logger.error(f"❌ [Format Error] Source {source_id}: ข้อมูลที่ได้ไม่ใช่รูปแบบรายการ (List)")

        except Exception as e:
            logger.error(f"❌ [Bibliography Error] Source {source_id}: {e}")