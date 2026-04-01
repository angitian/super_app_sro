"""
Research Task Service - Handles RESEARCH task type
Refactored from original SROEngine to work with Task Orchestrator
"""

import os
import logging
from types import SimpleNamespace
from typing import Dict, Any, Optional

from backend.core.task_orchestrator import BaseTaskHandler
from backend.shared_models.models import TaskRequest
from backend.core.ai.base_service import AIService
from backend.core.logic.utils.pdf_service import PDFService
from backend.core.logic.utils.text_splitter import TextSplitter
from backend.core.database.persistence_service import persistence_service
from backend.core.database.repository import MasterRepository
from backend.core.logic.utils.folder_scanner import FolderScanner
from backend.core.logic.standardizer.standardizer import EntityStandardizer
from backend.core.ai.service.embedder import EntityEmbedder
from backend.core.logic.scoring.risk_classifier import RiskClassifier
from backend.core.logic.graph.service import GraphService
from backend.core.logic.clustering.mapper import ClusteringMapper
from backend.core.logic.synthesis.engine import SynthesisEngine
from backend.core.logic.synthesis.reporter import SynthesisReporter
from backend.core.logic.plugins.plugin_manager import PluginManager

logger = logging.getLogger("ResearchTaskService")

class ResearchTaskHandler(BaseTaskHandler):
    """Handler for RESEARCH task type - implements the original SRO pipeline"""
    
    def __init__(self, db_manager, task_id: str):
        super().__init__(db_manager, task_id)
        self.ai_service = AIService(purpose="sro")
        self.pdf_svc = PDFService()
        self.text_splitter = TextSplitter(chunk_size=1500, chunk_overlap=500)
        self.plugin_manager = PluginManager(db_manager, self.ai_service)
    
    def get_task_name(self) -> str:
        return "Research Analysis Pipeline"
    
    def get_task_type(self) -> str:
        return "research"
    
    async def execute(self, request: TaskRequest) -> Dict[str, Any]:
        """Execute the full research pipeline"""
        user_id = request.user_id
        project_id = request.project_id
        
        logger.info(f"🚀 Starting Research Pipeline for User {user_id}, Project {project_id}")
        
        # Load plugins
        await self.update_progress(5, "Loading plugins...")
        self.plugin_manager.load_plugins()

        # Initialize repositories and services
        repo = MasterRepository(self.db_manager, user_id=user_id)
        storage_repo = repo.storage
        ctx = SimpleNamespace(user_id=user_id, project_id=project_id)

        # Intelligence Layer Services
        standardizer = EntityStandardizer(repo, self.ai_service)
        embedder = EntityEmbedder(repo, self.ai_service)
        risk_classifier = RiskClassifier(repo, self.ai_service)
        graph_service = GraphService(repo)
        clustering_mapper = ClusteringMapper(repo)
        synthesis_engine = SynthesisEngine(repo, self.ai_service)
        synthesis_reporter = SynthesisReporter(repo)
        
        results = {
            "processed_files": 0,
            "extracted_entities": 0,
            "generated_insights": 0,
            "report_path": None
        }
        
        try:
            # --- Phase 1: Scan & Register ---
            await self.update_progress(10, "Scanning for new files...")
            raw_folder = "data/raw_files"
            scanner = FolderScanner(raw_folder)
            files_to_process = scanner.scan(project_id=project_id, user_id=user_id)
            
            for file_info in files_to_process:
                if self.should_stop():
                    raise InterruptedError("Task was stopped")
                await storage_repo.save_source(project_id, user_id, file_info)
            
            results["processed_files"] = len(files_to_process)
            logger.info(f"✅ File registration complete. Found {len(files_to_process)} files.")

            # --- Phase 2: Pre-process & Chunk ---
            await self.update_progress(20, "Pre-processing and chunking files...")
            with self.db_manager.get_connection(user_id=user_id) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM sources WHERE project_id = ? AND status = 'pending_extraction'", 
                    (project_id,)
                )
                pending_sources_for_chunking = cursor.fetchall()

            logger.info(f"Found {len(pending_sources_for_chunking)} sources to chunk.")
            for i, source in enumerate(pending_sources_for_chunking):
                if self.should_stop():
                    raise InterruptedError("Task was stopped")
                    
                progress = 20 + (i / len(pending_sources_for_chunking)) * 10
                await self.update_progress(int(progress), f"Chunking: {source['filename']}")
                
                full_text = self.pdf_svc.read_full_text(source['file_path'])
                chunks = self.text_splitter.split_text(full_text)
                await storage_repo.save_chunks(source['id'], chunks)

            # --- Phase 3: Plugin-Based Extraction ---
            await self.update_progress(30, "Starting extraction...")
            sources_to_process = await storage_repo.get_pending_sources(project_id)
            
            for i, source in enumerate(sources_to_process):
                if self.should_stop():
                    raise InterruptedError("Task was stopped")
                    
                progress = 30 + (i / len(sources_to_process)) * 30
                await self.update_progress(int(progress), f"Extracting from: {source['filename']}")
                
                handler = self.plugin_manager.get_handler_for_source(source)
                if handler:
                    logger.info(f"-> Dispatching source {source['id']} to plugin '{handler.plugin_name}'")
                    await handler.process(source)
                else:
                    logger.warning(f"-> No plugin found for source {source['id']}")

            # --- Phase 4: Intelligence Layer ---
            await self.update_progress(60, "Starting intelligence layer processing...")
            
            # 4.1 Standardize Entities
            await self.update_progress(65, "Standardizing entities...")
            await standardizer.standardize_entities_for_project(ctx)

            # 4.2 Generate Embeddings
            await self.update_progress(75, "Generating embeddings...")
            await embedder.generate_embeddings_for_project(ctx)

            # 4.3 Classify Risk
            await self.update_progress(80, "Classifying risks...")
            await risk_classifier.classify_risks_for_project(ctx)

            # 4.4 Build Graph
            await self.update_progress(85, "Building knowledge graph...")
            await graph_service.build_graph_for_project(ctx)

            # 4.5 Perform Clustering
            await self.update_progress(90, "Performing clustering...")
            await clustering_mapper.map_clusters_for_project(ctx)
            
            # Count extracted entities
            with self.db_manager.get_connection(user_id=user_id) as conn:
                entity_count = conn.execute(
                    "SELECT COUNT(*) as count FROM core_entities WHERE project_id = ?",
                    (project_id,)
                ).fetchone()['count']
                results["extracted_entities"] = entity_count
                
                insight_count = conn.execute(
                    "SELECT COUNT(*) as count FROM knowledge_graph WHERE project_id = ?",
                    (project_id,)
                ).fetchone()['count']
                results["generated_insights"] = insight_count

            # --- Phase 5: Synthesis & Reporting ---
            await self.update_progress(95, "Generating synthesis and report...")
            
            # Generate synthesis
            await synthesis_engine.synthesize_for_project(ctx)

            # Generate report
            report_content = await synthesis_reporter.create_report_for_project(ctx)
            
            report_path = f"reports/project_{project_id}_research_report.md"
            os.makedirs("reports", exist_ok=True)
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report_content)
            
            results["report_path"] = report_path
            await self.update_progress(100, "Research analysis completed successfully")
            
            logger.info(f"✅ Research Pipeline Completed. Report saved to {report_path}")
            
            # Store results in database
            await self._store_research_results(user_id, project_id, results)
            
            return results
            
        except InterruptedError:
            logger.info(f"Research task {self.task_id} was stopped")
            raise
        except Exception as e:
            logger.error(f"❌ Research Pipeline Failed: {e}", exc_info=True)
            raise
    
    async def _store_research_results(self, user_id: int, project_id: int, results: Dict[str, Any]):
        """Store research results in res_papers and res_experimental_context tables"""
        try:
            # Get processed sources for this project
            with self.db_manager.get_connection(user_id=user_id) as conn:
                cursor = conn.execute(
                    "SELECT * FROM sources WHERE project_id = ? AND status = 'completed_extraction'",
                    (project_id,)
                )
                sources = cursor.fetchall()
            
            for source in sources:
                source_id = source['id']
                
                # Extract paper information using AI
                paper_data = await self._extract_paper_metadata(source)
                if paper_data:
                    await persistence_service.store_research_paper(
                        self.task_id, user_id, project_id, source_id, paper_data
                    )
                
                # Extract experimental context if applicable
                context_data = await self._extract_experimental_context(source)
                if context_data:
                    await persistence_service.store_experimental_context(
                        self.task_id, user_id, project_id, source_id, context_data
                    )
            
            logger.info(f"Stored research results for {len(sources)} sources in database")
            
        except Exception as e:
            logger.error(f"Failed to store research results: {e}")
            # Don't raise - this is non-critical for the main task
    
    async def _extract_paper_metadata(self, source: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract paper metadata from source using AI"""
        try:
            full_text = self.pdf_svc.read_full_text(source['file_path'])
            
            prompt = f"""
            Extract paper metadata from this research paper text. Return JSON with:
            {{
                "title": "Paper title",
                "authors": ["Author 1", "Author 2"],
                "abstract": "Abstract text",
                "keywords": ["keyword1", "keyword2"],
                "methodology": "Research methodology description",
                "findings": "Main findings",
                "conclusions": "Conclusions",
                "publication_year": 2023,
                "journal": "Journal name",
                "doi": "DOI if available",
                "paper_type": "research_paper|review|conference|thesis",
                "quality_score": 0.85,
                "extraction_metadata": {{"confidence": 0.9, "sections_found": ["abstract", "methodology"]}}
            }}
            
            Text (first 3000 characters):
            {full_text[:3000]}
            """
            
            response = await self.ai_service.generate_response(prompt)
            
            try:
                import json
                paper_data = json.loads(response)
                
                # Validate required fields
                if paper_data.get('title') and paper_data.get('title') != 'Paper title':
                    return paper_data
                    
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse paper metadata for source {source['id']}")
                
        except Exception as e:
            logger.error(f"Error extracting paper metadata from source {source['id']}: {e}")
        
        return None
    
    async def _extract_experimental_context(self, source: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract experimental context from source using AI"""
        try:
            full_text = self.pdf_svc.read_full_text(source['file_path'])
            
            prompt = f"""
            Extract experimental context from this research paper. Return JSON only if this paper contains experimental research:
            {{
                "experiment_type": "laboratory|field_study|survey|simulation|observational",
                "sample_size": 150,
                "population": "Study population description",
                "methodology": "Experimental methodology",
                "instruments": ["instrument1", "instrument2"],
                "variables": {{"independent": ["var1"], "dependent": ["var2"], "controlled": ["var3"]}},
                "hypotheses": ["hypothesis1", "hypothesis2"],
                "results_summary": "Summary of results",
                "statistical_methods": ["t-test", "ANOVA"],
                "limitations": "Study limitations",
                "ethical_considerations": "Ethical considerations",
                "context_metadata": {{"study_design": "randomized", "duration": "6 months"}},
                "confidence_level": 0.95
            }}
            
            If this is not an experimental study, return {{"is_experimental": false}}
            
            Text (first 3000 characters):
            {full_text[:3000]}
            """
            
            response = await self.ai_service.generate_response(prompt)
            
            try:
                import json
                context_data = json.loads(response)
                
                # Check if this is experimental
                if context_data.get('is_experimental') is False:
                    return None
                
                # Validate required fields for experimental context
                if context_data.get('experiment_type') and context_data.get('methodology'):
                    return context_data
                    
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse experimental context for source {source['id']}")
                
        except Exception as e:
            logger.error(f"Error extracting experimental context from source {source['id']}: {e}")
        
        return None
