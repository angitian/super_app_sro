import json
import logging
import os
import time
import asyncio # ✅ เพิ่มเพื่อใช้ gather
from typing import List, Dict, Any, Optional
from unittest import result

# --- 🔌 Import Plugins Components ---
from backend.core.logic.utils.json_helper import JSONHelper
from backend.plugins.research.prompts import SRO_EXTRACT_PROMPT, METADATA_PROMPT
from backend.core.logic.utils.payload_handler import ExtractionLogger

logger = logging.getLogger("ResearchExtractor")

class ResearchExtractor:
    """
    ResearchExtractor v.5.7 (Enterprise Parallel Edition)
    สกัด SRO แบบขนาน (Parallel) เพื่อประสิทธิภาพสูงสุด โดยยังคงรักษา Full Logging
    """
    def __init__(self):
        self.json_helper = JSONHelper()

    async def run(self, context: Dict[str, Any], payload: Dict[str, Any], ai_service: Any, repo: Any):
        source_id = payload.get("source_id")
        project_id = context.get("project_id")

        ex_logger = ExtractionLogger(source_id, __file__) 
        start_time = time.time()
        
        print(f"\n🔍 [Source {source_id}] เริ่มต้นกระบวนการสกัดแบบขนาน...")
        ex_logger.info(f"🚀 Started Parallel Extraction for Source ID: {source_id}")

        try:
            # 1. 🧬 ดึง Chunks (ใช้ก้อนใหญ่ 6,000 ตัวอักษรตามตรรกะเดิม)
            chunks = await repo.get_pending_chunks(source_id)
            total_chunks = len(chunks)
            
            if not chunks:
                print(f"✅ [Source {source_id}] ไม่มี Chunk ค้างในระบบ")
                await repo.update_source_status(source_id, 'completed')
                return {"status": "success", "total_sros": 0}

            print(f"📦 [Step 1] พบข้อมูลทั้งหมด {total_chunks} ก้อนใหญ่ พร้อมสกัดขนาน")

            # 2. 📑 Metadata Phase (Sequential - ทำก่อนเพื่อความถูกต้องของ Source)
            if not payload.get("metadata_exists"):
                print(f"📑 [Step 2] กำลังสกัด Metadata...", end=" ", flush=True)
                try:
                    raw_meta_text = chunks[0]['chunk_text']
                    first_chunk_text = raw_meta_text.decode('utf-8', errors='ignore') if isinstance(raw_meta_text, bytes) else str(raw_meta_text)
                    metadata = await self._extract_metadata(first_chunk_text, ai_service)
                    await repo.update_source_metadata(source_id, metadata)
                    print(f"✅ สำเร็จ")
                except Exception as e:
                    print("❌ ล้มเหลว")

            # 3. 🧠 SRO Extraction Phase (Parallel - ส่งสกัดพร้อมกันทุก Chunk)
            print(f"🧠 [Step 3] ส่งสกัดขนาน {total_chunks} Chunks (Token-Optimized)...")
            
            # สร้างรายการ Task สำหรับสกัดพร้อมกัน
            tasks = [
                self._process_single_chunk(i, chunk, context, source_id, ai_service, repo, ex_logger, total_chunks)
                for i, chunk in enumerate(chunks)
            ]
            
            # ⚡ รันขนานและรอผลลัพธ์ทั้งหมด
            results = await asyncio.gather(*tasks)
            
            # สรุปผลจากการสกัดขนาน
            total_sros_extracted = sum(res['sros'] for res in results)
            total_tokens_used = sum(res['tokens'] for res in results)

            # 4. 🏁 สรุปผลลัพธ์
            duration = round(time.time() - start_time, 2)
            await repo.update_source_status(source_id, 'completed')
            
            print(f"\n🏁 [Source {source_id}] เสร็จสมบูรณ์ (Parallel Mode)")
            print(f"   📊 สถิติ: สกัดได้ {total_sros_extracted} SROs | ใช้ไป {total_tokens_used} Tokens | เวลา {duration} วินาที")
            
            return {
                "status": "success",
                "source_id": source_id,
                "total_sros": total_sros_extracted
            }

        except Exception as e:
            ex_logger.error(f"Critical Pipeline Failure: {str(e)}")
            await repo.update_source_status(source_id, "failed", str(e))
            print(f"❌ [Source {source_id}] เกิดข้อผิดพลาดรุนแรง: {e}")
            return {"status": "error", "message": str(e)}

    async def _process_single_chunk(self, index, chunk, context, source_id, ai_service, repo, ex_logger, total_chunks):
        chunk_id = chunk['id']
        project_id = context.get("project_id") # ✅ ดึง project_id มาเตรียมไว้
        result = {'sros': 0, 'tokens': 0}
        
        try:
            # เตรียมข้อความ
            raw_chunk_text = chunk['chunk_text']
            chunk_text = raw_chunk_text.decode('utf-8', errors='ignore') if isinstance(raw_chunk_text, bytes) else str(raw_chunk_text)
            
            # 1. เรียก AI สกัด SRO พร้อม Statistical Backing
            raw_ai_response, usage = await ai_service.process_with_prompt(
                system_prompt=SRO_EXTRACT_PROMPT,
                user_content=f"Analyze this research segment. Extract SROs AND their statistical backing (p-values, n, methods):\n{chunk_text}"
            )

            chunk_tokens = usage.get("total_tokens", 0) if usage else 0
            result['tokens'] = chunk_tokens
            
            # 2. Parse ข้อมูลโดยใช้ Key 'extracted_knowledge' ตาม LOCKED SCHEMA ใหม่
            data = self.json_helper.repair_and_parse(raw_ai_response)
            sro_list = data.get("extracted_knowledge", []) if isinstance(data, dict) else []
            
            if sro_list:
                # 3. เตรียม Metadata พื้นฐานสำหรับแต่ละ SRO (ไม่ต้องใส่ Stats ตรงนี้ เพราะ Repo จะจัดการเอง)
                for s in sro_list: 
                    s['model'] = getattr(ai_service, 'model_name', 'gemini-2.0-flash')
                
                # 🚀 [จุดสำคัญ] เรียกใช้ Repo v.5.8 พร้อมพารามิเตอร์ที่ครบถ้วน
                await repo.save_knowledge_batch_v58(
                    project_id=project_id,
                    source_id=source_id,
                    chunk_id=chunk_id,
                    sro_list=sro_list
                ) 
                
                await repo.update_chunk_status(chunk_id, 'completed')
                result['sros'] = len(sro_list)
                print(f"   ✅ Chunk {index+1}/{total_chunks} (+{len(sro_list)} SROs with Stats)")
                
                if usage:
                    await repo.register_usage(context, {"action_type": "sro_extraction_v58", "source_id": source_id, **usage})
            else:
                await repo.update_chunk_status(chunk_id, 'completed')
                ex_logger.warning(f"Chunk {chunk_id} returned no data")

        except Exception as e:
            ex_logger.error(f"❌ Error in Parallel Chunk {chunk_id}: {e}")
            await repo.update_chunk_status(chunk_id, 'failed')
            
        return result

    async def _extract_metadata(self, text: str, ai_service: Any) -> Dict:
        """สกัดบรรณานุกรม (เหมือนเดิม)"""
        raw_response, _ = await ai_service.process_with_prompt(
            system_prompt=METADATA_PROMPT,
            user_content=f"Extract bibliography (Title, Author, Year) from:\n{text[:3000]}"
        )
        return self.json_helper.repair_and_parse(raw_response) or {}