import logging
import json
import asyncio
from typing import Dict, Any

from backend.plugins.base_plugin import BasePlugin
from .prompts import METADATA_PROMPT, SRO_EXTRACT_PROMPT
from .repository import ResearchRepository

# --- Core Services and Repositories ---
from backend.core.database.repository.storage import StorageRepository
from backend.core.database.repository.knowledge import KnowledgeRepository
from backend.core.logic.utils.pdf_service import PDFService
from backend.core.logic.utils.text_splitter import TextSplitter

logger = logging.getLogger("ResearchPlugin")
# เพิ่ม console handler เพื่อให้ log แสดงใน terminal
if not logger.handlers:
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    logger.addHandler(console_handler)
    logger.setLevel(logging.INFO)

class ResearchPlugin(BasePlugin):
    """
    [V4 - Concurrency Controlled]
    Plugin for processing research papers with controlled parallel SRO extraction.
    """
    @property
    def plugin_name(self) -> str:
        return "research_paper"

    def can_handle(self, source: Dict[str, Any]) -> bool:
        return source.get("category") == self.plugin_name

    # --- Worker Function (อัปเกรดให้รับ Semaphore) ---
    async def _process_single_chunk(self, chunk: Dict[str, Any], project_id: int, source_id: int, user_id: int, semaphore: asyncio.Semaphore):
        """
        [WORKER] Processes a single chunk, respecting the concurrency limit.
        """
        async with semaphore:
            chunk_id = chunk.get('id')
            
            # Create fresh repo instances
            core_knowledge_repo = KnowledgeRepository(self.db_manager, user_id)
            core_storage_repo = StorageRepository(self.db_manager, user_id)

            try:
                # --- THIS IS THE FIX ---
                # Removed the problematic logging line that used private attributes
                logger.info(f"    -> Processing chunk_id: {chunk_id}")
                # -----------------------
                
                sro_text, _ = await self.ai_service.process_with_prompt(
                    system_prompt=SRO_EXTRACT_PROMPT,
                    user_content=chunk.get('chunk_text', ''), is_json=True
                )
                sro_data = json.loads(sro_text)
                sro_list = sro_data.get("extracted_knowledge", [])

                if sro_list:
                    await core_knowledge_repo.save_sro_batch(
                        project_id=project_id,
                        source_id=source_id,
                        chunk_id=chunk_id,
                        sro_list=sro_list
                    )
                await core_storage_repo.update_chunk_status(chunk_id, 'completed')
                logger.info(f"    -> Successfully processed chunk_id: {chunk_id}")
            except Exception as e:
                logger.error(f"    -> Failed to process chunk {chunk_id}: {e}")
                await core_storage_repo.update_chunk_status(chunk_id, 'failed', str(e))

    async def process(self, source: Dict[str, Any]):
        source_id = source.get('id')
        user_id = source.get('user_id')
        file_path = source.get('file_path')
        file_hash = source.get('file_hash')
        project_id = source.get('project_id')
        
        # Generate file_hash if missing
        if not file_hash:
            import hashlib
            file_hash = hashlib.md5(str(source_id).encode()).hexdigest()
            logger.info(f"  -> Generated file_hash: {file_hash}")
        
        logger.info(f"[{self.plugin_name}] Starting processing for source_id: {source_id}")

        research_repo = ResearchRepository(self.db_manager, user_id)
        core_storage_repo = StorageRepository(self.db_manager, user_id)
        pdf_service = PDFService()
        text_splitter = TextSplitter(chunk_size=1500, chunk_overlap=150)

        try:
            # --- Chunking (เหมือนเดิม) ---
            chunks = await core_storage_repo.get_chunks_for_source(source_id)
            if not chunks:
                logger.info(f"  -> No chunks found for source_id {source_id}. Creating them now...")
                full_text = pdf_service.read_full_text(file_path)
                if not full_text:
                    raise ValueError("Failed to read text from PDF.")
                chunk_texts = text_splitter.split_text(full_text)
                if not chunk_texts:
                    raise ValueError("Splitting resulted in zero chunks.")
                await core_storage_repo.save_chunks(source_id, chunk_texts)
                chunks = await core_storage_repo.get_chunks_for_source(source_id)
            logger.info(f"  -> Found {len(chunks)} chunks to process.")

            # --- Metadata Extraction (ปรับปรุงให้ดีขึ้น) ---
            if chunks:
                logger.info("  -> Step 3: Extracting metadata...")
                
                # Combine multiple chunks for better metadata extraction
                combined_text = ""
                max_chunks_for_metadata = min(3, len(chunks))  # Use first 3 chunks
                
                for i in range(max_chunks_for_metadata):
                    chunk_text = chunks[i].get('chunk_text', '')
                    combined_text += chunk_text + "\n\n"
                
                logger.info(f"  -> Using {max_chunks_for_metadata} chunks for metadata extraction (total length: {len(combined_text)} characters)")
                
                try:
                    metadata_text, _ = await self.ai_service.process_with_prompt(
                        system_prompt=METADATA_PROMPT,
                        user_content=combined_text, is_json=True
                    )
                    metadata = json.loads(metadata_text)
                    logger.info(f"  -> Extracted metadata: {json.dumps(metadata, indent=2, ensure_ascii=False)}")
                    
                    # บันทึก metadata ลง sources.metadata_json
                    logger.info("  -> Saving metadata to sources.metadata_json...")
                    await research_repo.update_source_metadata(source_id, metadata)
                    logger.info("  -> Saved to sources.metadata_json")
                    
                    # บันทึก metadata ลง res_papers table
                    logger.info("  -> Saving metadata to res_papers table...")
                    await research_repo.save_paper_metadata(source_id, file_hash, metadata)
                    logger.info("  -> Saved to res_papers table")
                    
                    logger.info("  -> Metadata extracted and saved.")
                except Exception as e:
                    logger.error(f"  -> Metadata extraction failed: {e}")
                    import traceback
                    traceback.print_exc()

            # --- SRO Extraction (ปรับปรุงให้มี "วาล์วควบคุม") ---
            logger.info(f"  -> Step 4: Dispatching {len(chunks)} chunks for parallel SRO extraction...")
            
            # 4.1 สร้าง "วาล์ว"
            concurrency_limit = 10 # <-- ปรับค่าตรงนี้
            semaphore = asyncio.Semaphore(concurrency_limit)
            
            # 4.2 สร้างรายการ "งาน" โดยส่ง "วาล์ว" เข้าไปด้วย
            sro_tasks = []
            for chunk in chunks:
                sro_tasks.append(self._process_single_chunk(chunk, project_id, source_id, user_id, semaphore))
                
            # 4.3 สั่งรันงานทั้งหมด
            if sro_tasks:
                await asyncio.gather(*sro_tasks)
            
            logger.info("  -> All SRO extraction tasks complete.")

            # --- Final Status Update ---
            await core_storage_repo.update_source_status(source_id, 'completed')
            logger.info(f"[{self.plugin_name}] ✅ Successfully finished processing for source_id: {source_id}")

        except Exception as e:
            logger.error(f"[{self.plugin_name}] ❌ An error occurred while processing source_id {source_id}: {e}", exc_info=True)
            await core_storage_repo.update_source_status(source_id, 'failed', str(e))