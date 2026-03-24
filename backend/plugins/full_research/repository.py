import json
import logging
from typing import Dict, Any, List

logger = logging.getLogger("FullResearchRepository")

class FullResearchRepository:
    """
    [Plugin-Specific Data Access Layer]
    Handles all database operations for the tables defined in FullResearchSchema.
    This keeps the plugin's data logic completely separate from the Core.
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

    async def save_thesis_metadata(self, source_id: int, extracted_data: Dict[str, Any]):
        """
        Saves the main extracted metadata for a full research document.
        This performs an "upsert" (update or insert).
        """
        query = """
        INSERT INTO fr_thesis_metadata (
            source_id, title, authors_json, publication_year, university_institution, 
            degree_level, research_problem, objectives_json, hypotheses_json, 
            population_sample, research_tools, statistics_used, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'metadata_extracted')
        ON CONFLICT(source_id) DO UPDATE SET
            title = excluded.title,
            authors_json = excluded.authors_json,
            publication_year = excluded.publication_year,
            university_institution = excluded.university_institution,
            degree_level = excluded.degree_level,
            research_problem = excluded.research_problem,
            objectives_json = excluded.objectives_json,
            hypotheses_json = excluded.hypotheses_json,
            population_sample = excluded.population_sample,
            research_tools = excluded.research_tools,
            statistics_used = excluded.statistics_used,
            status = 'metadata_extracted';
        """
        try:
            with self._get_conn() as conn:
                metadata = extracted_data.get('metadata', {})
                core = extracted_data.get('core', {})
                methodology = extracted_data.get('methodology', {})

                params = (
                    source_id,
                    metadata.get('title'),
                    json.dumps(metadata.get('authors')),
                    metadata.get('year'),
                    metadata.get('institution'),
                    metadata.get('degree'),
                    core.get('problem'),
                    json.dumps(core.get('objectives')),
                    json.dumps(core.get('hypotheses')),
                    methodology.get('sample'),
                    json.dumps(methodology.get('tools')),
                    json.dumps(methodology.get('statistics'))
                )
                conn.execute(query, params)
                conn.commit()
                logger.info(f"Successfully saved/updated metadata for source_id: {source_id}")
        except Exception as e:
            logger.error(f"Error saving thesis metadata for source_id {source_id}: {e}", exc_info=True)

    async def save_kg_context(self, kg_id: int, source_id: int, context_data: Dict[str, Any]):
        """Saves the contextual information for a single SRO triplet."""
        query = """
        INSERT INTO fr_kg_context (
            kg_id, source_id, chapter_num, section_name, linked_objective_index,
            is_new_discovery, raw_evidence_snippet, page_num
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(kg_id) DO NOTHING;
        """
        try:
            with self._get_conn() as conn:
                params = (
                    kg_id,
                    source_id,
                    context_data.get('chapter_num'),
                    context_data.get('section_name'),
                    context_data.get('linked_objective_index'),
                    context_data.get('is_new_discovery'),
                    context_data.get('raw_evidence'),
                    context_data.get('page_num')
                )
                conn.execute(query, params)
                conn.commit()
        except Exception as e:
            logger.error(f"Error saving KG context for kg_id {kg_id}: {e}", exc_info=True)

    async def save_bibliography(self, source_id: int, bib_entries: List[Dict[str, Any]]):
        """Saves a list of extracted bibliography entries."""
        query = """
        INSERT INTO fr_bibliography (
            source_id, raw_citation_text, title, authors_json, pub_year, 
            source_name, citation_type, doi
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """
        try:
            with self._get_conn() as conn:
                params_list = []
                for entry in bib_entries:
                    parsed = entry.get('parsed', {})
                    params_list.append((
                        source_id,
                        entry.get('raw_text'),
                        parsed.get('title'),
                        json.dumps(parsed.get('authors')),
                        parsed.get('year'),
                        parsed.get('publisher'), # Assuming 'publisher' key from AI
                        parsed.get('type'),      # Assuming 'type' key from AI
                        parsed.get('doi')
                    ))
                
                conn.executemany(query, params_list)
                conn.commit()
                logger.info(f"Saved {len(params_list)} bibliography entries for source_id: {source_id}")
        except Exception as e:
            logger.error(f"Error saving bibliography for source_id {source_id}: {e}", exc_info=True)