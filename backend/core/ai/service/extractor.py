import asyncio
import logging
from typing import Any, Dict, List
from backend.core.database.repository import MasterRepository
from backend.core.ai.base_service import AIService
from backend.core.logic.utils.json_helper import JSONHelper

logger = logging.getLogger("ExtractorWorker")

class SROExtractor:
    def __init__(self, repo: MasterRepository, ai_service: AIService, max_concurrency: int = 15):
        self.repo = repo
        self.ai_service = ai_service
        self.semaphore = asyncio.Semaphore(max_concurrency) # คุม Rate Limit ของ AI (เพิ่มเป็น 15 ท่อ)

    async def process_project(self, project_id: int, plugin_prompt: str):
        """
        🚀 [Main Entry] ดึงงานที่ค้างทั้งหมดในโปรเจกต์มาสกัดขนาน (วนลูปจนกว่าจะหมด)
        """
        logger.info(f"⚡ เริ่มตรวจสอบงานที่ค้างในระบบสำหรับโปรเจกต์ {project_id}")
        
        while True:
            # 1. ดึง Chunks ที่ยังมีสถานะ 'pending' หรือ 'failed' หรือค้าง 'processing' นานเกินไป
            pending_work = await self.repo.storage.get_pending_chunks(project_id)
            
            if not pending_work:
                logger.info(f"✅ Project {project_id}: ไม่มีงานค้างในระบบ (เสร็จสิ้นทุกก้อน)")
                break

            logger.info(f"⚡ เริ่มการสกัด SRO รอบใหม่สำหรับ {len(pending_work)} chunks (Parallel Mode)")

            # 2. สร้าง Tasks สำหรับการสกัดขนาน
            tasks = [
                self._extract_single_chunk(chunk, plugin_prompt) 
                for chunk in pending_work
            ]
            
            # 3. รันงานทั้งหมดพร้อมกันในรอบนี้
            await asyncio.gather(*tasks)
            
        logger.info(f"🏁 การสกัด SRO โปรเจกต์ {project_id} เสร็จสิ้นลูปการทำงานทั้งหมด")

    async def _extract_single_chunk(self, chunk: Dict[str, Any], system_prompt: str):
        chunk_id = chunk['id']
        project_id = chunk['project_id']
        source_id = chunk['source_id']
        chunk_content = chunk['content']

        async with self.semaphore:
            # 🛡️ 0. Marker: Mark as 'processing' to avoid other workers picking it up (Robust Resume)
            await self.repo.storage.update_chunk_status(chunk_id, 'processing')
            
            try:
                # 🛡️ 1. AI API Call
                response_text, usage = await self.ai_service.process_with_prompt(
                    system_prompt=system_prompt,
                    user_content=f"Extract knowledge from this text:\n{chunk_content}"
                )

                # 🛡️ 2. JSON Parsing & Recovery
                sro_data = JSONHelper.repair_and_parse(response_text)

                if not sro_data:
                    # ✅ [RECOVERY LOGIC] หาก JSON พัง (มักเกิดจากข้อความยาวเกินไปจน AI พ่น JSON ไม่จบ)
                    logger.warning(f"✂️ [JSON Collapse] Chunk {chunk_id}: กำลังสั่งหั่นย่อย (Split-Retry) เพื่อรันใหม่รอบหน้า")
                    
                    # เรียกเมธอดใหม่ที่เราเพิ่มไว้ใน Master Repository (ผ่าน ChunkStorage)
                    # ข้อควรระวัง: ไม่ต้องอัปเดตสถานะเป็น 'failed' ซ้ำ เพราะเมธอด split_failed_chunk จะตั้งเป็น 'splitted' ให้เอง
                    await self.repo.storage.split_failed_chunk(chunk_id, error_log="JSON Truncated: Splitted into sub-chunks")
                    return

                # 🛡️ 3. Database Writing
                sro_list = sro_data.get('extracted_knowledge', [])
                
                # บันทึก SRO Batch
                sro_results = await self.repo.knowledge.save_sro_batch(
                    project_id=project_id,
                    source_id=source_id,
                    chunk_id=chunk_id,
                    sro_list=sro_list
                )

                # ✅ 3.2 บันทึกข้อมูลสถิติ (ระบบใหม่ใน StatsStorage จะช่วย Clean ค่าให้เอง)
                for idx, sro in enumerate(sro_list):
                    stats = sro.get('stats')
                    if stats:
                        # ส่งข้อมูลดิบไปให้ StatsStorage จัดการแปลงเป็นตัวเลขมาตรฐาน
                        await self.repo.storage.save_experimental_context(
                            source_id=source_id,
                            kg_id=sro_results[idx] if idx < len(sro_results) else None,
                            sample_size=stats.get('sample_size') or stats.get('n'),
                            p_value=stats.get('p_value') or stats.get('p') or stats.get('significance'),
                            statistical_method=stats.get('test_method'),
                            control_condition=stats.get('control_condition')
                        )

                # บันทึกสถานะสำเร็จ
                await self.repo.storage.update_chunk_status(chunk_id, 'completed')
                logger.info(f"✅ [Success] Chunk {chunk_id}: {len(sro_list)} SROs extracted.")

            except Exception as e:
                logger.error(f"💥 [Critical Error] Chunk {chunk_id}: {e}")
                # หากพังด้วยสาเหตุอื่น ให้บันทึก error_log เพื่อการ Debug
                await self.repo.storage.update_chunk_status(chunk_id, 'failed', error_log=str(e))