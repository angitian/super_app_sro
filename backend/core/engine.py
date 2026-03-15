import asyncio
import os
import logging
import json
from dotenv import load_dotenv
from types import SimpleNamespace

load_dotenv()
from backend.core.database.connection import db_manager
from backend.core.database.repository import MasterRepository

# Services
from backend.core.ai.base_service import AIService
from backend.core.logic.utils.pdf_service import PDFService
from backend.core.ai.service.extractor import SROExtractor
from backend.core.ai.service.embedder import EntityEmbedder
from backend.core.logic.standardizer.standardizer import EntityStandardizer
from backend.core.logic.scoring.risk_classifier import RiskClassifier
from backend.core.logic.graph.service import GraphService
from backend.core.logic.clustering.mapper import ClusteringMapper
from backend.core.logic.synthesis.engine import SynthesisEngine
from backend.plugins.research.prompts import SRO_EXTRACT_PROMPT

logger = logging.getLogger("SROEngine")

class SROEngine:
    _instance = None
    _is_running = False

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(SROEngine, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        # ✅ แยกท่อประมวลผล SRO (High-Volume)
        self.ai_service = AIService(purpose="sro")
        self.pdf_svc = PDFService()
        self.current_task = None

    @property
    def is_running(self):
        return self._is_running

    async def run_pipeline(self, user_id: int, project_id: int):
        if self._is_running:
            logger.warning("Pipeline is already running.")
            return False
            
        self._is_running = True
        try:
            logger.info(f"🚀 Starting SRO Pipeline for User {user_id}, Project {project_id}")
            
            repo = MasterRepository(db_manager, user_id=user_id)
            repo.storage.ai_service = self.ai_service
            
            logger.info(f"🔍 Accessing DB for User {user_id}, Project {project_id}")
            
            ctx = SimpleNamespace(user_id=user_id, project_id=project_id)

            # 📑 Phase 1: Registration (Scanning pending sources in DB)
            # ในระบบใหม่ เราอัปโหลดเข้า DB เลย ดังนั้นเราแค่ต้องเช็คตัวที่ยังไม่ได้ทำ PDF Extraction
            with db_manager.get_connection(user_id=user_id) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, file_path, filename FROM sources WHERE project_id = ? AND status = 'pending'", (project_id,))
                pending_sources = cursor.fetchall()

            # 📑 Phase 1: Registration (Parallel Metadata & Bibliography)
            from backend.core.ai.service.metadata_extractor import MetadataExtractor
            meta_ext = MetadataExtractor(self.ai_service)

            async def process_single_source_metadata(src):
                try:
                    logger.info(f"📑 Processing PDF (Parallel): {src['filename']}")
                    
                    # 1. Full Text & Sections (CPU Bound - still sequential per file but fast)
                    full_text = self.pdf_svc.extract_full_text(src['file_path'])
                    job_data = self.pdf_svc.get_job_summary(src['file_path'], project_id)
                    
                    # 2. Extract Metadata & Bib (AI Parallel)
                    first_page = job_data.get('first_page_text', "")
                    last_pages = full_text[-4000:] if len(full_text) > 4000 else full_text
                    
                    # รัน Metadata และ Bibliography พร้อมกันสำหรับไฟล์นี้
                    meta_task = meta_ext.extract_metadata(first_page)
                    bib_task = meta_ext.extract_bibliography(last_pages)
                    metadata, bib = await asyncio.gather(meta_task, bib_task)
                    
                    # 3. Merge & Save
                    combined_meta = {
                        **src,
                        "ai_metadata": metadata,
                        "bibliography": bib,
                        "file_path": src['file_path']
                    }

                    # Save Chunks
                    chunks = job_data.get('payload', {}).get('chunks', [])
                    if chunks:
                        await repo.storage.save_chunks(src['id'], chunks)
                    
                    # Update Source
                    await repo.storage.execute(
                        "UPDATE sources SET metadata_json = ? WHERE id = ?",
                        (json.dumps(combined_meta, ensure_ascii=False), src['id'])
                    )
                    await repo.storage.update_source_status(src['id'], 'metadata_ready')
                    logger.info(f"✅ Metadata Ready: {src['filename']}")
                except Exception as e:
                    logger.error(f"❌ Failed to process metadata for {src['filename']}: {e}")

            # รันการดึง Metadata ของทุกไฟล์พร้อมกัน
            if pending_sources:
                logger.info(f"⚡ สั่งรัน Metadata Parallel สำหรับเอกสาร {len(pending_sources)} ชุด...")
                await asyncio.gather(*[process_single_source_metadata(src) for src in pending_sources])

            # 🚀 Phase 2: SRO Extraction (Multi-node parallel - Super-SRO Mode)
            extractor = SROExtractor(repo=repo, ai_service=self.ai_service, max_concurrency=15)
            await extractor.process_project(project_id, SRO_EXTRACT_PROMPT)

            # 🧹 Phase 3: Intelligence Refinement
            logger.info("🧹 Standardization & Alignment...")
            await EntityStandardizer(repo=repo, ai_service=self.ai_service).standardize_project_entities(ctx)
            
            logger.info("🔮 Vector Embeddings...")
            await EntityEmbedder(repo=repo, ai_service=self.ai_service).process_pending_entities(project_id)
            
            logger.info("⚖️ Reliability Analysis...")
            await RiskClassifier(repo=repo, ai_service=self.ai_service).analyze_project_reliability(project_id)
            
            logger.info("🔗 Causal Mapping...")
            await GraphService(repo=repo, ai_service=self.ai_service).identify_upstream_downstream(project_id)

            # ✅ Mark all sources as completed
            for src in pending_sources:
                await repo.storage.update_source_status(src['id'], 'completed')

            logger.info("✅ Pipeline Execution Finished.")
            return True
        except Exception as e:
            logger.error(f"❌ Pipeline Failed: {e}", exc_info=True)
            return False
        finally:
            self._is_running = False

engine_instance = SROEngine()
