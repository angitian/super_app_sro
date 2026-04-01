# backend/plugins/research/retrieval.py

from typing import List, Dict, Any
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class ChatDepth(str, Enum):
    QUICK = "quick"
    BALANCED = "balanced"
    DEEP = "deep"

class ResearchRetrieval:
    """
    Multi-depth retrieval system for research chatbot
    Supports Quick, Balanced, and Deep modes with different data retrieval strategies
    """
    
    def __init__(self, db_manager: Any):
        self.db = db_manager
        
    async def _query(self, sql: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """Execute SQL query and return results as list of dictionaries"""
        try:
            with self.db.get_connection() as conn:
                # Don't set row_factory for sqlcipher3, handle manually
                cursor = conn.execute(sql, params)
                rows = cursor.fetchall()
                # Get column names from cursor description
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                # Convert rows to dictionaries
                return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            logger.error(f"Database query error: {e}")
            return []
    
    async def get_context_chunks(self, source_ids: List[int], depth: ChatDepth, query: str = None) -> List[Dict[str, Any]]:
        """
        Retrieve context chunks based on depth mode with detailed logging
        """
        logger.info("🔍 [RETRIEVAL] ========================================")
        logger.info("🔍 [RETRIEVAL] GETTING CONTEXT CHUNKS")
        logger.info(f"🔍 [RETRIEVAL] Source IDs: {source_ids}")
        logger.info(f"🔍 [RETRIEVAL] Source IDs Count: {len(source_ids)}")
        logger.info(f"🔍 [RETRIEVAL] Depth mode: {depth}")
        if query:
            logger.info(f"🔍 [RETRIEVAL] Query: {query[:50]}...")
        
        # Debug: Show source IDs details
        if source_ids:
            logger.info("🔍 [RETRIEVAL] Source IDs Details:")
            for i, sid in enumerate(source_ids):
                logger.info(f"🔍 [RETRIEVAL]   - Source {i+1}: ID {sid}")
        else:
            logger.warning("⚠️ [RETRIEVAL] No source IDs provided!")
        logger.info("🔍 [RETRIEVAL] ========================================")
        
        try:
            if depth == ChatDepth.QUICK:
                logger.info("📚 [RETRIEVAL] Using QUICK mode - retrieving paper summaries")
                return await self._get_quick_mode_chunks(source_ids)
            elif depth == ChatDepth.BALANCED:
                logger.info("⚖️ [RETRIEVAL] Using BALANCED mode - retrieving keyword-weighted chunks")
                return await self._get_balanced_mode_chunks(source_ids, query=query)
            elif depth == ChatDepth.DEEP:
                logger.info("🌊 [RETRIEVAL] Using DEEP mode - retrieving ALL chunks")
                return await self._get_deep_mode_chunks(source_ids)
            else:
                logger.error(f"❌ [RETRIEVAL] Unknown depth mode: {depth}")
                return []
                
        except Exception as e:
            logger.error(f"❌ [RETRIEVAL] Error getting context chunks: {e}")
            return []
    
    async def _get_quick_mode_chunks(self, source_ids: List[int]) -> List[Dict[str, Any]]:
        """
        Quick Mode: Retrieve abstract, methodology, findings from res_papers
        """
        logger.info("📚 [RETRIEVAL] QUICK MODE - Retrieving paper metadata")
        
        placeholders = ','.join(['?' for _ in source_ids])
        
        # Get paper metadata
        papers_query = f"""
        SELECT id as chunk_id, source_id, 
               title, authors, publication_year as year,
               abstract as chunk_text, methodology, findings,
               'paper_summary' as chunk_type
        FROM res_papers 
        WHERE source_id IN ({placeholders})
        ORDER BY publication_year DESC
        """
        
        papers = await self._query(papers_query, tuple(source_ids))
        logger.info(f"📚 [RETRIEVAL] Found {len(papers)} papers in quick mode")
        
        # Debug: Show what papers were found
        for i, paper in enumerate(papers):
            logger.info(f"📚 [RETRIEVAL]   - Paper {i+1}: source_id={paper['source_id']}, abstract_length={len(paper.get('chunk_text', ''))}")
        
        # Convert to chunk format
        chunks = []
        for i, paper in enumerate(papers):
            abstract_text = paper.get('chunk_text', '').strip()  # Use chunk_text instead of abstract
            logger.info(f"📚 [RETRIEVAL] Processing paper {i+1}: abstract_length={len(abstract_text)}")
            
            if abstract_text:  # Only add if abstract has content
                chunks.append({
                    'id': paper['chunk_id'],
                    'source_id': paper['source_id'],
                    'chunk_index': i,
                    'chunk_text': abstract_text,
                    'title': paper['title'],
                    'authors': paper['authors'],
                    'year': paper['year'],  # Use 'year' instead of 'publication_year'
                    'type': 'paper_summary'
                })
                logger.info(f"📚 [RETRIEVAL]   ✓ Added chunk for paper {paper['source_id']}")
            else:
                logger.warning(f"📚 [RETRIEVAL]   ✗ Skipping paper {paper['source_id']} - empty abstract")
        
        logger.info(f"📚 [RETRIEVAL] Quick mode returning {len(chunks)} chunks")
        return chunks
    
    async def _get_balanced_mode_chunks(self, source_ids: List[int], query: str = None) -> List[Dict[str, Any]]:
        """
        Balanced Mode: Semantic search for 30 most relevant chunks if query is provided,
        otherwise fall back to top chunks by index.
        """
        if not source_ids:
            return []

        placeholders = ','.join(['?' for _ in source_ids])
        
        if not query:
            # Original indexed retrieval
            chunks_query = f"""
            SELECT c.id, c.source_id, c.chunk_index, c.page_number,
                   substr(c.chunk_text, 1, 2000) as chunk_text,
                   p.title, p.authors, p.publication_year
            FROM res_chunks c
            JOIN res_papers p ON c.source_id = p.source_id
            WHERE c.source_id IN ({placeholders})
            AND length(c.chunk_text) > 100
            ORDER BY c.chunk_index
            LIMIT 30
            """
            chunks = await self._query(chunks_query, tuple(source_ids))
            logger.info("🔍 [RETRIEVAL] Balanced mode query executed")
            logger.info(f"🔍 [RETRIEVAL] Found {len(chunks)} chunks from {len(source_ids)} sources")
            
            # Debug: Show what chunks were found
            for i, chunk in enumerate(chunks):
                logger.info(f"🔍 [RETRIEVAL]   - Chunk {i+1}: source_id={chunk['source_id']}, title={chunk.get('title', 'N/A')[:50]}")
        else:
            # Simple keyword-based RAG if no vector extension available yet
            # It ranks chunks that contain query terms higher
            logger.info(f"🔍 [RETRIEVAL] Performing keyword-optimized retrieval for: {query[:50]}...")
            
            # Extract keywords (simple split and filter short words)
            keywords = [k.strip() for k in query.split() if len(k.strip()) > 2]
            
            logger.info(f"🔍 [RETRIEVAL] Extracted keywords: {keywords}")
            print(f"🔥 [DEBUG] Keywords: {keywords}")
            
            if not keywords:
                # Fallback to indexed if no good keywords
                chunks_query = f"""
                SELECT c.id, c.source_id, c.chunk_index, c.page_number,
                       substr(c.chunk_text, 1, 2000) as chunk_text,
                       p.title, p.authors, p.publication_year
                FROM res_chunks c
                JOIN res_papers p ON c.source_id = p.source_id
                WHERE c.source_id IN ({placeholders})
                AND length(c.chunk_text) > 100
                ORDER BY c.chunk_index
                LIMIT 30
                """
                chunks = await self._query(chunks_query, tuple(source_ids))
            else:
                # Build simple LIKE based weight
                weight_clause = " + ".join([f"(CASE WHEN c.chunk_text LIKE '%{k}%' THEN 1 ELSE 0 END)" for k in keywords[:5]])
                
                chunks_query = f"""
                SELECT c.id, c.source_id, c.chunk_index, c.page_number,
                       substr(c.chunk_text, 1, 2000) as chunk_text,
                       p.title, p.authors, p.publication_year,
                       ({weight_clause}) as relevance_weight
                FROM res_chunks c
                JOIN res_papers p ON c.source_id = p.source_id
                WHERE c.source_id IN ({placeholders})
                AND length(c.chunk_text) > 100
                ORDER BY relevance_weight DESC, c.chunk_index ASC
                LIMIT 30
                """
                chunks = await self._query(chunks_query, tuple(source_ids))
                
                logger.info("🔍 [RETRIEVAL] Keyword query executed")
                logger.info(f"🔍 [RETRIEVAL] Found {len(chunks)} chunks with keywords")
                print(f"🔥 [DEBUG] Keyword query results: {len(chunks)} chunks")
                
                # Debug: Show keyword chunks
                for i, chunk in enumerate(chunks):
                    logger.info(f"🔍 [RETRIEVAL]   - Keyword Chunk {i+1}: source_id={chunk['source_id']}, title={chunk.get('title', 'N/A')[:50]}")

        # Convert to expected format
        formatted_chunks = []
        for chunk in chunks:
            formatted_chunks.append({
                'id': chunk['id'],
                'source_id': chunk['source_id'],
                'chunk_index': chunk['chunk_index'],
                'page_number': chunk.get('page_number'),
                'chunk_text': chunk['chunk_text'],
                'title': chunk['title'],
                'authors': chunk['authors'],
                'year': chunk['publication_year'],
                'type': 'content_chunk'
            })
        
        return formatted_chunks
    
    async def _get_deep_mode_chunks(self, source_ids: List[int]) -> List[Dict[str, Any]]:
        """
        Deep Mode: Retrieve ALL chunks from selected sources, ordered by chunk_index
        Leverages Gemini 2.0 Flash's 1M context window
        """
        placeholders = ','.join(['?' for _ in source_ids])
        
        # Get all chunks for deep analysis
        chunks_query = f"""
        SELECT c.id, c.source_id, c.chunk_index, c.chunk_text, c.page_number,
               p.title, p.authors, p.publication_year
        FROM res_chunks c
        JOIN res_papers p ON c.source_id = p.source_id
        WHERE c.source_id IN ({placeholders})
        ORDER BY c.source_id, c.chunk_index
        """
        
        chunks = await self._query(chunks_query, tuple(source_ids))
        
        # Convert to expected format
        formatted_chunks = []
        for chunk in chunks:
            formatted_chunks.append({
                'id': chunk['id'],
                'source_id': chunk['source_id'],
                'chunk_index': chunk['chunk_index'],
                'page_number': chunk.get('page_number'),
                'chunk_text': chunk['chunk_text'],
                'title': chunk['title'],
                'authors': chunk['authors'],
                'year': chunk['publication_year'],
                'type': 'content_chunk'
            })
        
        return formatted_chunks
    
    async def get_experimental_context_stats(self, source_ids: List[int]) -> str:
        """
        Generate markdown table of experimental context statistics.
        Deduplicated to ensure one row per unique experimental setup.
        Shortens paper titles and handles missing values as 'ไม่ระบุ'.
        """
        if not source_ids:
            return ""
            
        placeholders = ','.join(['?' for _ in source_ids])
        
        stats_query = f"""
        SELECT p.title, p.authors, p.publication_year,
               ec.sample_size, ec.p_value, ec.statistical_method,
               ec.experimental_design, ec.treatment_intensity
        FROM res_experimental_context ec
        JOIN res_papers p ON ec.source_id = p.source_id
        WHERE ec.source_id IN ({placeholders})
        AND (ec.sample_size IS NOT NULL OR ec.p_value IS NOT NULL)
        """
        
        stats = await self._query(stats_query, tuple(source_ids))
        
        if not stats:
            return ""
        
        # Deduplicate stats based on content
        seen_stats = set()
        unique_stats = []
        for stat in stats:
            # Create a unique key for the stat entry
            stat_key = (
                stat['title'],
                stat['sample_size'],
                stat['p_value'],
                stat['statistical_method'],
                stat['experimental_design']
            )
            if stat_key not in seen_stats:
                seen_stats.add(stat_key)
                unique_stats.append(stat)

        # Generate markdown table
        markdown = "### ข้อมูลสถิติและบริบทการทดลอง (Experimental Context)\n\n"
        markdown += "| แหล่งอ้างอิง | N | P-value | วิธีทางสถิติ | รูปแบบการวิจัย |\n"
        markdown += "|:---|:---:|:---:|:---|:---|\n"
        
        for stat in unique_stats:
            # Format Title: Author (Year)
            authors = stat['authors'] or ""
            year = stat['publication_year'] or ""
            
            # Extract first author
            first_author = "ไม่ระบุ"
            if authors:
                try:
                    # Handle JSON-like author strings or plain text
                    import json
                    author_list = json.loads(authors) if authors.startswith('[') else [a.strip() for a in authors.split(',')]
                    if author_list:
                        name = author_list[0]
                        first_author = name.split(',')[0].strip() if ',' in name else name.split(' ')[-1].strip()
                except (json.JSONDecodeError, Exception):
                    first_author = authors.split(',')[0].strip()

            short_ref = f"{first_author} ({year})" if year else first_author
            if len(short_ref) > 30:
                short_ref = short_ref[:27] + "..."
                
            sample_size = stat['sample_size'] or "ไม่ระบุ"
            p_value = stat['p_value'] or "ไม่ระบุ"
            method = (stat['statistical_method'] or "ไม่ระบุ")[:25]
            design = (stat['experimental_design'] or "ไม่ระบุ")[:20]
            
            markdown += f"| {short_ref} | {sample_size} | {p_value} | {method} | {design} |\n"
        
        return markdown + "\n"
