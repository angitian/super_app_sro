import json
import logging
import time
import asyncio # เพิ่มเพื่อใช้ gather
from typing import List, Dict, Any

# --- Import Plugins Components ---
from backend.core.logic.utils.json_helper import JSONHelper
from backend.plugins.research.prompts import SRO_EXTRACT_PROMPT, METADATA_PROMPT
from backend.core.logic.utils.payload_handler import ExtractionLogger

logger = logging.getLogger("ResearchExtractor")
# เพิ่ม console handler เพื่อให้ log แสดงใน terminal
if not logger.handlers:
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    logger.addHandler(console_handler)
    logger.setLevel(logging.INFO)

class ResearchExtractor:
    """
    ResearchExtractor v.5.7 (Enterprise Parallel Edition)
    สกัด SRO แบบขนาน (Parallel) เพื่อประสิทธิภาพสูงสุด โดยยังคงรักษา Full Logging
    """
    def __init__(self):
        self.json_helper = JSONHelper()

    async def run(self, context: Dict[str, Any], payload: Dict[str, Any], ai_service: Any, repo: Any):
        source_id = payload.get("source_id")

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
                print("📑 [Step 2] กำลังสกัด Metadata...", end=" ", flush=True)
                try:
                    # ตรวจสอบว่ามี ai_service หรือไม่
                    if ai_service is None:
                        raise Exception("AI Service is None - metadata extraction cannot proceed")
                    
                    raw_meta_text = chunks[0]['chunk_text']
                    first_chunk_text = raw_meta_text.decode('utf-8', errors='ignore') if isinstance(raw_meta_text, bytes) else str(raw_meta_text)
                    
                    print(f"   ข้อความ {len(first_chunk_text)} ตัวอักษร...", end=" ")
                    metadata = await self._extract_metadata(first_chunk_text, ai_service)
                    
                    if not metadata:
                        print("   ⚠️ ไม่พบ metadata")
                        logger.warning(f"[Source {source_id}] No metadata extracted from chunk")
                    else:
                        print(f"   พบ {len(metadata)} fields...", end=" ")
                        # 📋 Log JSON ที่สกัดได้
                        logger.info(f"[Source {source_id}] Extracted metadata: {json.dumps(metadata, indent=2, ensure_ascii=False)}")
                        print(f"\n   📋 Metadata JSON:")
                        for key, value in metadata.items():
                            print(f"      - {key}: {str(value)[:100]}...")
                    
                    # ✅ บันทึก metadata ลง sources.metadata_json
                    logger.info(f"[Source {source_id}] Saving metadata to sources.metadata_json...")
                    await repo.update_source_metadata(source_id, metadata)
                    logger.info(f"[Source {source_id}] ✅ Saved to sources.metadata_json")
                    
                    # ✅ บันทึก metadata ลง res_papers table
                    if metadata:
                        # ดึง file_hash จาก source
                        logger.info(f"[Source {source_id}] Fetching file_hash...")
                        with repo.db_manager.get_connection(user_id=repo.user_id) as conn:
                            cursor = conn.cursor()
                            cursor.execute("SELECT file_hash FROM sources WHERE id = ?", (source_id,))
                            result = cursor.fetchone()
                            file_hash = result[0] if result else None
                        
                        if file_hash:
                            logger.info(f"[Source {source_id}] Saving metadata to res_papers table...")
                            await repo.save_paper_metadata(source_id, file_hash, metadata)
                            logger.info(f"[Source {source_id}] ✅ Saved to res_papers table")
                        else:
                            logger.error(f"[Source {source_id}] ❌ No file_hash found - cannot save to res_papers")
                    
                    print(" สำเร็จ")
                except Exception as e:
                    print(f" ล้มเหลว: {e}")
                    import traceback
                    traceback.print_exc()

            # 2.5 Bibliography Phase (สกัดรายการอ้างอิงจากหน้าสุดท้าย)
            print("📚 [Step 2.5] กำลังสกัด Bibliography...", end=" ", flush=True)
            try:
                # ใช้ chunk สุดท้ายสำหรับ bibliography
                last_chunk_text = chunks[-1]['chunk_text']
                last_chunk_text = last_chunk_text.decode('utf-8', errors='ignore') if isinstance(last_chunk_text, bytes) else str(last_chunk_text)
                bibliography = await self._extract_bibliography(last_chunk_text, ai_service)
                
                if bibliography:
                    # บันทึก bibliography ลงฐานข้อมูล
                    await self._save_bibliography(source_id, bibliography, repo)
                    print(f" พบ {len(bibliography)} รายการ")
                else:
                    print(" ไม่พบรายการอ้างอิง")
            except Exception as e:
                print(f" ล้มเหลว: {e}")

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
            ex_logger.error(f" Error in Parallel Chunk {chunk_id}: {e}")
            await repo.update_chunk_status(chunk_id, 'failed')
            
        return result

    async def _extract_metadata(self, text: str, ai_service: Any) -> Dict:
        """สกัดข้อมูล Metadata พื้นฐาน (Title, Authors, Year, Abstract)"""
        raw_response, _ = await ai_service.process_with_prompt(
            system_prompt=METADATA_PROMPT,
            user_content=f"Extract metadata from this research paper text:\n\n{text[:3000]}"
        )
        return self.json_helper.repair_and_parse(raw_response) or {}

    async def _extract_bibliography(self, text: str, ai_service: Any) -> List[Dict]:
        """สกัดรายชื่อเอกสารอ้างอิงท้ายเล่ม"""
        from backend.plugins.research.prompts import BIBLIOGRAPHY_PROMPT
        
        raw_response, _ = await ai_service.process_with_prompt(
            system_prompt=BIBLIOGRAPHY_PROMPT,
            user_content=f"Extract bibliography list from this text:\n\n{text}"
        )
        bib_list = self.json_helper.repair_and_parse(raw_response)
        return bib_list if isinstance(bib_list, list) else []

    async def _save_bibliography(self, source_id: int, bibliography: List[Dict], repo: Any):
        """บันทึกรายการบรรณานุกรมลงฐานข้อมูล"""
        try:
            for ref in bibliography:
                if isinstance(ref, dict):
                    # สร้างข้อมูลสำหรับบันทึก
                    ref_data = {
                        'raw_reference_text': ref.get('raw_text', str(ref)),
                        'parsed_metadata_json': json.dumps(ref, ensure_ascii=False)
                    }
                    
                    # บันทึกลงฐานข้อมูลผ่าน repository
                    if hasattr(repo, 'save_bibliography'):
                        await repo.save_bibliography(source_id, ref_data)
                    elif hasattr(repo, 'research_repo'):
                        await repo.research_repo.save_bibliography(source_id, ref_data)
                    
            logger.info(f" Saved {len(bibliography)} bibliography items for source {source_id}")
        except Exception as e:
            logger.error(f" Error saving bibliography: {e}")