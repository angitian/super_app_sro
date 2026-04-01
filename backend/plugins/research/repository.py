import json
import logging
from typing import Dict, Any

logger = logging.getLogger("ResearchRepository")
# เพิ่ม console handler เพื่อให้ log แสดงใน terminal
if not logger.handlers:
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    logger.addHandler(console_handler)
    logger.setLevel(logging.INFO)

class ResearchRepository:
    """
    [Plugin-Specific Data Access Layer for 'research']
    Handles all database operations for tables like 'res_papers', 
    'kg_evidence', and 'res_bibliography'.
    """

    def __init__(self, db_manager: Any, user_id: int):
        """
        Args:
            db_manager: The central database manager.
            user_id: The ID of the user whose database should be accessed.
        """
        self.db = db_manager
        self.user_id = user_id

    def _get_conn(self):
        """Gets a connection to the specific user's database."""
        return self.db.get_connection(user_id=self.user_id)

    async def save_paper_metadata(self, source_id: int, file_hash: str, metadata: Dict[str, Any]):
        """
        Saves the primary metadata for a research paper.
        Performs an "upsert" based on the unique file_hash.
        """
        logger.info(f"[Repository] save_paper_metadata called for source_id={source_id}, file_hash={file_hash}")
        logger.info(f"[Repository] Metadata keys: {list(metadata.keys())}")
        
        query = """
        INSERT INTO res_papers (
            source_id, file_hash, title, authors, publication_year, journal_name, 
            doi, volume, issue, pages, journal_impact_factor, citation_count, 
            abstract, keywords, methodology, findings, conclusions, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'metadata_extracted')
        ON CONFLICT(file_hash) DO UPDATE SET
            title = excluded.title,
            authors = excluded.authors,
            publication_year = excluded.publication_year,
            journal_name = excluded.journal_name,
            abstract = excluded.abstract,
            keywords = excluded.keywords,
            methodology = excluded.methodology,
            findings = excluded.findings,
            conclusions = excluded.conclusions,
            status = 'metadata_extracted';
        """
        try:
            logger.info("[Repository] Executing SQL query...")
            with self._get_conn() as conn:
                params = (
                    source_id,
                    file_hash,
                    metadata.get('title'),
                    json.dumps(metadata.get('authors')),
                    metadata.get('publication_year'),
                    metadata.get('journal_name'),
                    metadata.get('doi'),
                    metadata.get('volume'),
                    metadata.get('issue'),
                    metadata.get('pages'),
                    metadata.get('journal_impact_factor'),
                    metadata.get('citation_count'),
                    metadata.get('abstract'),
                    json.dumps(metadata.get('keywords')),
                    metadata.get('methodology'),
                    metadata.get('findings'),
                    metadata.get('conclusions')
                )
                logger.info(f"[Repository] SQL params prepared: title={params[2]}, year={params[4]}, journal={params[5]}")
                conn.execute(query, params)
                conn.commit()
                logger.info(f"[Repository] Successfully saved/updated paper metadata for source_id: {source_id}")
        except Exception as e:
            logger.error(f"[Repository] Error saving paper metadata for source_id {source_id}: {e}", exc_info=True)
            raise

    async def save_evidence_link(self, kg_id: int, chunk_id: int, evidence_data: Dict[str, Any]):
        """
        Links a Core Knowledge Graph entry (kg_id) to its evidence in a chunk.
        Saves data to the 'kg_evidence' table.
        """
        query = """
        INSERT INTO kg_evidence (
            kg_id, chunk_id, raw_evidence_text, page_number, confidence_score
        ) VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(kg_id) DO NOTHING;
        """
        try:
            with self._get_conn() as conn:
                params = (
                    kg_id,
                    chunk_id,
                    evidence_data.get('raw_evidence'),
                    evidence_data.get('page_num'),
                    evidence_data.get('confidence_score')
                )
                conn.execute(query, params)
                conn.commit()
        except Exception as e:
            logger.error(f"Error saving KG evidence link for kg_id {kg_id}: {e}", exc_info=True)

    async def update_source_metadata(self, source_id: int, metadata: Dict[str, Any]):
        """
        Updates the metadata_json field in the sources table with AI-extracted paper information.
        This enables frontend to display paper title, authors, year, and abstract.
        """
        query = """
        UPDATE sources 
        SET metadata_json = ?, 
            status = 'processed',
            last_processed_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """
        
        try:
            with self._get_conn() as conn:
                # Structure metadata for frontend consumption
                structured_metadata = {
                    "ai_metadata": {
                        "title": metadata.get("title", ""),
                        "authors": metadata.get("authors", []),
                        "publication_year": metadata.get("year", None),
                        "abstract": metadata.get("abstract", ""),
                        "summary": metadata.get("summary", ""),
                        "keywords": metadata.get("keywords", []),
                        "doi": metadata.get("doi", ""),
                        "journal": metadata.get("journal", ""),
                        "extracted_at": metadata.get("extracted_at", "")
                    },
                    "extraction_info": {
                        "source_id": source_id,
                        "extraction_method": "ai_metadata_extractor",
                        "confidence_score": metadata.get("confidence_score", 0.0)
                    }
                }
                
                params = (
                    json.dumps(structured_metadata, ensure_ascii=False),
                    source_id
                )
                
                conn.execute(query, params)
                conn.commit()
                
                logger.info(f"✅ Successfully updated metadata for source_id: {source_id}")
                logger.info(f"📄 Paper Title: {metadata.get('title', 'N/A')}")
                logger.info(f"👥 Authors: {len(metadata.get('authors', []))} found")
                logger.info(f"📅 Year: {metadata.get('year', 'N/A')}")
                
        except Exception as e:
            logger.error(f"❌ Error updating metadata for source_id {source_id}: {e}", exc_info=True)
            raise

    async def save_bibliography(self, source_id: int, reference_data: Dict[str, Any]):
        """
        Saves a single bibliography reference to the res_bibliography table.
        """
        query = """
        INSERT INTO res_bibliography (
            source_id, raw_reference_text, parsed_metadata_json
        ) VALUES (?, ?, ?)
        """
        
        try:
            with self._get_conn() as conn:
                params = (
                    source_id,
                    reference_data.get('raw_reference_text', ''),
                    reference_data.get('parsed_metadata_json', '{}')
                )
                conn.execute(query, params)
                conn.commit()
                
        except Exception as e:
            logger.error(f"❌ Error saving bibliography for source_id {source_id}: {e}", exc_info=True)
            raise

    # You can continue to add other methods here as needed, for example:
    # async def save_experimental_context(...)