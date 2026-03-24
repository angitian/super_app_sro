import asyncio
import os
import logging
from types import SimpleNamespace
from dotenv import load_dotenv

load_dotenv()

# --- All necessary imports are centralized here ---
from backend.core.database.connection import db_manager
from backend.core.ai.base_service import AIService
from backend.core.plugin_manager import PluginManager
from backend.core.database.repository import MasterRepository
from backend.core.database.repository.storage import StorageRepository
from backend.core.logic.utils.pdf_service import PDFService
from backend.core.logic.utils.text_splitter import TextSplitter
from backend.core.logic.utils.folder_scanner import FolderScanner # <<< เพิ่ม Import
# ... (All other Phase 3 & 4 service imports) ...
from backend.core.logic.standardizer.standardizer import EntityStandardizer
from backend.core.ai.service.embedder import EntityEmbedder
from backend.core.logic.scoring.risk_classifier import RiskClassifier
from backend.core.logic.graph.service import GraphService
from backend.core.logic.clustering.mapper import ClusteringMapper
from backend.core.logic.synthesis.engine import SynthesisEngine
from backend.core.logic.synthesis.reporter import SynthesisReporter


from backend.core.ai.service.embedder import EntityEmbedder
from backend.core.logic.scoring.risk_classifier import RiskClassifier
from backend.core.logic.graph.service import GraphService
from backend.core.logic.clustering.mapper import ClusteringMapper
from backend.core.logic.synthesis.engine import SynthesisEngine
from backend.core.logic.synthesis.reporter import SynthesisReporter


logger = logging.getLogger("SROEngine")

class SROEngine:
    _instance = None
    _is_running = False

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(SROEngine, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        self.ai_service = AIService(purpose="sro")
        self.db_manager = db_manager
        self.pdf_svc = PDFService()
        self.text_splitter = TextSplitter(chunk_size=1500, chunk_overlap=500)
        self.plugin_manager = PluginManager(db_manager, self.ai_service)
    
    @property
    def is_running(self):
        return self._is_running

    async def run_full_pipeline(self, user_id: int, project_id: int):
        if self._is_running:
            logger.warning("Pipeline is already running.")
            return False
        self._is_running = True
        
        try:
            logger.info(f"🚀 Starting SRO Pipeline for User {user_id}, Project {project_id}")
            
            self.plugin_manager.load_plugins()

            repo = MasterRepository(db_manager, user_id=user_id)
            storage_repo = repo.storage
            ctx = SimpleNamespace(user_id=user_id, project_id=project_id)

            # --- Instantiate Intelligence Layer Services ---
            standardizer = EntityStandardizer(repo, self.ai_service)
            embedder = EntityEmbedder(repo, self.ai_service)
            risk_classifier = RiskClassifier(repo, self.ai_service)
            graph_service = GraphService(repo)
            clustering_mapper = ClusteringMapper(repo)
            synthesis_engine = SynthesisEngine(repo, self.ai_service)
            synthesis_reporter = SynthesisReporter(repo)
            
            # --- Phase 1: Scan & Register ---
            logger.info("📄 [Phase 1 Scanning for new files and registering...")
            raw_folder = "data/raw_files"
            scanner = FolderScanner(raw_folder)
            files_to_process = scanner.scan(project_id=project_id, user_id=user_id)
            
            for file_info in files_to_process:
                await storage_repo.save_source(project_id, user_id, file_info)
            logger.info(f"✅ File registration complete.")

            # --- Phase 2: Pre-process & Chunk ---
            logger.info("🔪 [Phase 2] Pre-processing and chunking pending files...")
            with self.db_manager.get_connection(user_id=user_id) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM sources WHERE project_id = ? AND status = 'pending_extraction'", 
                    (project_id,)
                )
                pending_sources_for_chunking = cursor.fetchall()

            logger.info(f"Found {len(pending_sources_for_chunking)} sources to chunk.")
            for source in pending_sources_for_chunking:
                logger.info(f"  -> Chunking: {source['filename']}")
                full_text = self.pdf_svc.read_full_text(source['file_path'])
                chunks = self.text_splitter.split_text(full_text)
                await storage_repo.save_chunks(source['id'], chunks)

            # --- Phase 3: Plugin-Based Extraction ---
            logger.info("🚀 [Phase 3] Starting Plugin-Based Extraction...")
            sources_to_process = await storage_repo.get_pending_sources(project_id)
            
            # --- Sequential Processing to prevent DB lock issues ---
            for source in sources_to_process:
                handler = self.plugin_manager.get_handler_for_source(source)
                if handler:
                    logger.info(f"-> Dispatching source {source['id']} to plugin '{handler.plugin_name}'")
                    # Await each handler to complete fully before starting the next
                    await handler.process(source)
                else:
                    logger.warning(f"-> No plugin found for source {source['id']} with category '{source.get('category', 'N/A')}'. Skipping.")
            
            logger.info("✅ [Phase 3] Extraction finished.")

            # --- Phase 4: Intelligence Layer ---
            logger.info("🧠 [Phase 4] Starting Intelligence Layer Processing...")
            
            # 4.1 Standardize Entities
            logger.info("  -> [4.1] Standardizing entities...")
            await standardizer.standardize_entities_for_project(ctx)

            # 4.2 Generate Embeddings
            logger.info("  -> [4.2] Generating entity embeddings...")
            await embedder.generate_embeddings_for_project(ctx)

            # 4.3 Classify Risk
            logger.info("  -> [4.3] Classifying insight risks...")
            await risk_classifier.classify_risks_for_project(ctx)

            # 4.4 Build Graph
            logger.info("  -> [4.4] Building knowledge graph...")
            await graph_service.build_graph_for_project(ctx)

            # 4.5 Perform Clustering
            logger.info("  -> [4.5] Performing insight clustering...")
            await clustering_mapper.map_clusters_for_project(ctx)
            logger.info("✅ [Phase 4] Intelligence Layer finished.")

            # --- Phase 5: Synthesis & Reporting ---
            logger.info("📝 [Phase 5] Starting Synthesis and Reporting...")
            
            # 5.1 Generate Synthesis
            logger.info("  -> [5.1] Generating synthesis from clusters...")
            await synthesis_engine.synthesize_for_project(ctx)

            # 5.2 Generate Report
            logger.info("  -> [5.2] Generating final report...")
            report_content = await synthesis_reporter.create_report_for_project(ctx)
            
            report_path = f"reports/project_{project_id}_report.md"
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report_content)
            logger.info(f"  -> ✅ Report saved to {report_path}")
            logger.info("✅ [Phase 5] Synthesis and Reporting finished.")
            
            logger.info("✅ Pipeline Execution Finished.")
            return True
        except Exception as e:
            logger.error(f"❌ Pipeline Failed: {e}", exc_info=True)
            return False
        finally:
            self._is_running = False

# Create the dependencies required by the engine
engine_instance = SROEngine()

