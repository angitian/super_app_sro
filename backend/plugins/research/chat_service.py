# backend/plugins/research/chat_service.py

from typing import List, Dict, Any
import logging

from backend.core.ai.interfaces import PluginChatService, BaseChatRequest
from backend.core.database.repository.knowledge import KnowledgeRepository
from backend.core.logic.utils.json_helper import JSONHelper
from backend.plugins.research.retrieval import ResearchRetrieval
from backend.plugins.research.prompts import get_system_prompt
from backend.plugins.research.chat_citation_manager import ChatCitationManager

logger = logging.getLogger(__name__)

class ResearchChatRequest(BaseChatRequest):
    """Research-specific chat request model"""
    source_ids: List[int] = []
    depth: str = "balanced"
    chat_type: str = "research"

class ResearchChatService(PluginChatService):
    """
    Research plugin chat service.
    Handles research-specific logic including multi-depth retrieval, citations, and context building.
    """
    
    def __init__(self, knowledge_repo: KnowledgeRepository, db_manager: Any):
        self.knowledge_repo = knowledge_repo
        self.retrieval = ResearchRetrieval(db_manager=db_manager)
        self.citation_manager = ChatCitationManager()
    
    @property
    def chat_type(self) -> str:
        return "research"
    
    async def build_context(self, request: ResearchChatRequest) -> Dict[str, Any]:
        """
        Build research context from selected sources and depth mode.
        Returns both context string and chunks for citation processing.
        Enhanced with Smart Context: uses user query for RAG when appropriate.
        """
        logger.info("🏗️ [CHAT SERVICE] ========================================")
        logger.info("🏗️ [CHAT SERVICE] BUILDING CONTEXT")
        
        # Debug: Print source IDs details
        print("🔥🔥🔥 [DEBUG] build_context reached! 🔥🔥🔥")
        print(f"🔥 [DEBUG] Source IDs: {request.source_ids}")
        print(f"🔥 [DEBUG] Source Count: {len(request.source_ids)}")
        print(f"🔥 [DEBUG] Message: {request.message}")
        
        logger.info(f"🏗️ [CHAT SERVICE] Request depth: {request.depth}")
        logger.info(f"🏗️ [CHAT SERVICE] Source IDs: {request.source_ids}")
        logger.info(f"🏗️ [CHAT SERVICE] Message length: {len(request.message)}")
        logger.info("🏗️ [CHAT SERVICE] ========================================")
        
        try:
            # Validate request
            if not request.source_ids:
                logger.error("❌ [CHAT SERVICE] No source IDs provided")
                raise ValueError("No source IDs provided for research chat")
            
            logger.info(f"✅ [CHAT SERVICE] Request validated with {len(request.source_ids)} sources")
            
            # Get context chunks based on depth
            # SMART CONTEXT: Pass the message query for BALANCED mode to enable RAG (if implemented in retrieval)
            logger.info(f"🔍 [CHAT SERVICE] Getting context chunks with depth: {request.depth}")
            
            # For BALANCED mode, we can use the message as a query for better retrieval
            retrieval_query = request.message if request.depth == "balanced" else None
            
            context_chunks = await self.retrieval.get_context_chunks(
                source_ids=request.source_ids,
                depth=request.depth,
                query=retrieval_query
            )
            
            logger.info(f"🔍 [CHAT SERVICE] Retrieved {len(context_chunks)} context chunks")
            if not context_chunks:
                logger.error("❌ [CHAT SERVICE] No context found for selected sources")
                raise ValueError("No context found for selected sources")
            
            # Get experimental context stats
            logger.info("📊 [CHAT SERVICE] Getting experimental context stats...")
            experimental_stats = await self.retrieval.get_experimental_context_stats(request.source_ids)
            logger.info(f"📊 [CHAT SERVICE] Experimental stats length: {len(experimental_stats)}")
            
            # Build evidence section
            logger.info("📝 [CHAT SERVICE] Building evidence section...")
            evidence_section = "--- EVIDENCE ---\n"
            for i, chunk in enumerate(context_chunks, 1):
                evidence_section += f"[{i}] {chunk['title']} ({chunk['authors']}, {chunk['year']}):\n{chunk['chunk_text']}\n\n"
            
            logger.info(f"📝 [CHAT SERVICE] Evidence section built with {len(context_chunks)} chunks")
            logger.info(f"📝 [CHAT SERVICE] Evidence section length: {len(evidence_section)}")
            
            # Combine with experimental stats
            full_context = evidence_section
            if experimental_stats:
                full_context += f"\n{experimental_stats}\n"
                logger.info("📊 [CHAT SERVICE] Experimental stats added to context")
            else:
                logger.info("📊 [CHAT SERVICE] No experimental stats to add")
            
            logger.info(f"🏗️ [CHAT SERVICE] Final context length: {len(full_context)}")
            logger.info("🏗️ [CHAT SERVICE] ========================================")
            
            return {
                "context": full_context,
                "context_chunks": context_chunks,
                "experimental_stats": experimental_stats
            }
            
        except Exception as e:
            logger.error(f"❌ [CHAT SERVICE] Error building context: {e}")
            raise
    
    async def format_response(self, ai_response: str, context_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format AI response with research-specific citation handling and validation.
        Parses JSON from AI, extracts the answer text, and consolidates citations.
        """
        logger.info("🎨 [CHAT SERVICE] ========================================")
        logger.info("🎨 [CHAT SERVICE] FORMATTING RESPONSE WITH VALIDATION & CONSOLIDATION")
        logger.info(f"🎨 [CHAT SERVICE] Raw AI response length: {len(ai_response)}")
        logger.info(f"🎨 [CHAT SERVICE] Context chunks available: {len(context_data.get('context_chunks', []))}")
        logger.info("🎨 [CHAT SERVICE] ========================================")
        
        try:
            # 1. Parse JSON from AI response
            logger.info("🧩 [CHAT SERVICE] Parsing JSON from AI response...")
            parsed_data = JSONHelper.repair_and_parse(ai_response)
            
            answer_text = ""
            if parsed_data and isinstance(parsed_data, dict):
                answer_text = parsed_data.get("answer", "")
                logger.info(f"✅ [CHAT SERVICE] Extracted answer text (length: {len(answer_text)})")
                
                # Debug: Check if AI response has citation numbers
                print(f"🔥 [DEBUG] AI response answer text (first 200 chars): {answer_text[:200]}")
                logger.info(f"🔍 [DEBUG] AI response contains [1]: {'[1]' in answer_text}")
                logger.info(f"🔍 [DEBUG] AI response contains [2]: {'[2]' in answer_text}")
                
                # Count citation numbers
                import re
                citation_numbers = re.findall(r'\[(\d+)\]', answer_text)
                logger.info(f"🔍 [DEBUG] Citation numbers found: {citation_numbers}")
                print(f"🔥 [DEBUG] Citation numbers found: {citation_numbers}")
            else:
                # Fallback: if not JSON, treat the whole response as text
                logger.warning("⚠️ [CHAT SERVICE] AI response is not valid JSON, using raw text")
                answer_text = ai_response
                print(f"🔥 [DEBUG] Raw AI response (first 200 chars): {answer_text[:200]}")
            
            # 2. Filter hallucinated citations first (using original logic but keep original answer for consolidation)
            context_chunks = context_data.get('context_chunks', [])
            
            # 3. Consolidate and Re-index citations (Merging chunks from same paper)
            logger.info("� [CHAT SERVICE] Starting citation consolidation and re-indexing...")
            consolidation_result = self.citation_manager.consolidate_and_reindex_citations(
                answer_text, 
                context_chunks
            )
            
            consolidated_answer = consolidation_result['answer']
            enriched_citations = consolidation_result['enriched_citations']
            
            # 4. Append experimental stats if available (and not already in response)
            experimental_stats = context_data.get('experimental_stats', '')
            if experimental_stats and experimental_stats not in consolidated_answer:
                logger.info("📊 [CHAT SERVICE] Appending experimental stats to final answer")
                consolidated_answer += f"\n\n{experimental_stats}"
            
            logger.info(f"✅ [CHAT SERVICE] Formatting completed. Final citations: {len(enriched_citations)}")
            logger.info("🎨 [CHAT SERVICE] ========================================")
            
            return {
                "answer": consolidated_answer,
                "citations": enriched_citations,
                "validation_info": {
                    "original_text_length": len(answer_text),
                    "final_text_length": len(consolidated_answer),
                    "citation_count": len(enriched_citations)
                }
            }
            
        except Exception as e:
            logger.error(f"❌ [CHAT SERVICE] Error formatting response: {e}")
            import traceback
            logger.error(f"❌ [CHAT SERVICE] Traceback: {traceback.format_exc()}")
            return {
                "answer": ai_response,
                "citations": [],
                "validation_info": {
                    "error": str(e)
                }
            }
    
    def get_system_prompt(self, **kwargs) -> str:
        """
        Get research-specific system prompt based on depth and language.
        """
        depth = kwargs.get('depth', 'balanced')
        language = kwargs.get('language', 'th')
        return get_system_prompt(depth, language)
    
    async def validate_request(self, request: BaseChatRequest) -> bool:
        """
        Validate if request can be handled by this plugin.
        """
        # If thread_id is provided, source_ids are optional (will be loaded from thread)
        if request.thread_id:
            return True
            
        # If no thread_id, source_ids must be provided for a new chat
        if not request.source_ids:
            return False
        
        # Validate depth
        valid_depths = ['quick', 'balanced', 'deep']
        depth = getattr(request, 'depth', 'balanced')
        if depth not in valid_depths:
            return False
        
        return True
    
    async def get_additional_metadata(self, request: BaseChatRequest) -> Dict[str, Any]:
        """
        Get research-specific metadata.
        """
        if isinstance(request, ResearchChatRequest):
            return {
                "source_count": len(request.source_ids),
                "depth": request.depth,
                "has_experimental_context": True  # Will be determined during context building
            }
        return {}
