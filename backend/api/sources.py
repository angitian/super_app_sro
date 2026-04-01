import json
import logging
import os
from typing import List
from fastapi import APIRouter, HTTPException, Query
from backend.core.database.connection import db_manager
from backend.shared_models.models import SourceWithPaperResponse, SourceWithPaper

router = APIRouter(prefix="/sources", tags=["Sources"])
logger = logging.getLogger("SourceAPI")

@router.get("")
async def list_sources(project_id: List[int] = Query(default=[]), user_id: int = 1) -> SourceWithPaperResponse:
    """Lists all papers across multiple projects with their status."""
    try:
        if not project_id:
            return SourceWithPaperResponse(status="success", data=[])

        with db_manager.get_connection(user_id=user_id) as conn:
            placeholders = ",".join("?" * len(project_id))
            query = f"""
            SELECT 
                s.id, s.user_id, s.project_id, s.plugin_id, s.file_hash, s.filename, s.file_path, s.category,
                s.metadata_json, s.total_chunks, s.processed_chunks, s.status, s.error_msg, 
                s.last_processed_at, s.created_at,
                p.project_name,
                rp.title as ai_title,          -- Get title from res_papers
                rp.authors as ai_authors, -- Get authors from res_papers
                rp.publication_year as ai_year,
                rp.abstract as ai_summary      -- Get abstract from res_papers
            FROM 
                sources s
            LEFT JOIN 
                core_projects p ON s.project_id = p.id
            LEFT JOIN 
                res_papers rp ON s.id = rp.source_id   -- The crucial join
            WHERE 
                s.project_id IN ({placeholders})
            ORDER BY 
                s.id DESC
            """
            sources = conn.execute(query, tuple(project_id)).fetchall()
            
            # Parse metadata_json for each source and create Pydantic models
            source_data = []
            for row in sources:
                item = dict(row)
                if item.get('metadata_json'):
                    try:
                        item['metadata'] = json.loads(item['metadata_json'])
                    except json.JSONDecodeError:
                        item['metadata'] = {}
                
                # Create SourceWithPaper Pydantic model
                source_with_paper = SourceWithPaper(
                    id=item['id'],
                    user_id=item.get('user_id') or user_id,  # Use fallback user_id if None
                    project_id=item['project_id'],
                    plugin_id=item['plugin_id'],
                    file_hash=item.get('file_hash'),
                    filename=item.get('filename'),
                    file_path=item.get('file_path'),
                    category=item.get('category'),
                    metadata_json=item.get('metadata_json'),
                    total_chunks=item.get('total_chunks', 0),
                    processed_chunks=item.get('processed_chunks', 0),
                    status=item.get('status', 'pending'),
                    error_msg=item.get('error_msg'),
                    last_processed_at=item.get('last_processed_at'),
                    created_at=item.get('created_at'),
                    project_name=item.get('project_name'),
                    ai_title=item.get('ai_title'),
                    ai_authors=item.get('ai_authors'),
                    ai_year=item.get('ai_year'),
                    ai_summary=item.get('ai_summary')
                )
                source_data.append(source_with_paper)
            
            return SourceWithPaperResponse(status="success", data=source_data)
            
    except Exception as e:
        logger.error(f"Error listing sources: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{source_id}")
async def get_source_details(source_id: int, user_id: int = 1):
    """Gets detailed info about a specific paper."""
    try:
        with db_manager.get_connection(user_id=user_id) as conn:
            source = conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()
            if not source:
                raise HTTPException(status_code=404, detail="Source not found")
            
            # Fetch summary SRO count
            sro_count = conn.execute(
                "SELECT COUNT(*) as count FROM knowledge_graph WHERE source_id = ?", (source_id,)
            ).fetchone()['count']
            
            return {
                "status": "success", 
                "data": {**source, "sro_count": sro_count}
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{source_id}/paper-details")
async def get_paper_details(source_id: int, user_id: int = 1):
    """Get detailed paper information including metadata, abstract, content, and bibliography."""
    try:
        # Use encrypted DBConnection for master_vault.db
        from backend.core.database.connection import DBConnection
        db = DBConnection(base_data_dir="data")
        
        with db.get_connection(user_id=user_id) as conn:
            # Get source information
            source = conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()
            if not source:
                raise HTTPException(status_code=404, detail="Source not found")
            
            # Get paper details from res_papers (real extracted data)
            paper = conn.execute("""
                SELECT * FROM res_papers WHERE source_id = ?
            """, (source_id,)).fetchone()
            
            # Get experimental context if available
            experimental = conn.execute("""
                SELECT * FROM res_experimental_context WHERE source_id = ?
            """, (source_id,)).fetchone()
            
            # Get chunks for content
            chunks = conn.execute("""
                SELECT chunk_text FROM res_chunks WHERE source_id = ? ORDER BY id
            """, (source_id,)).fetchall()
            
            # Get bibliography entries
            bibliography = []
            try:
                bib_entries = conn.execute("""
                    SELECT id, raw_reference_text, parsed_metadata_json
                    FROM res_bibliography 
                    WHERE source_id = ?
                    ORDER BY id
                """, (source_id,)).fetchall()
                
                for bib in bib_entries:
                    bibliography.append({
                        'id': bib['id'],
                        'raw_text': bib['raw_reference_text'],
                        'parsed_metadata': json.loads(bib['parsed_metadata_json']) if bib['parsed_metadata_json'] else {}
                    })
            except Exception:
                # If bibliography table doesn't exist or query fails, return empty list
                bibliography = []
            try:
                # Try to get entities from knowledge graph for this source
                entities = conn.execute("""
                    SELECT DISTINCT ce.standard_name as entity_name, ce.category as entity_type 
                    FROM core_entities ce
                    JOIN knowledge_graph kg ON ce.id = kg.subject_entity_id
                    WHERE kg.source_id = ? 
                    LIMIT 20
                """, (source_id,)).fetchall()
                
                # If no entities found in knowledge graph, try project-based entities
                if not entities:
                    source_info = conn.execute("SELECT project_id FROM sources WHERE id = ?", (source_id,)).fetchone()
                    if source_info:
                        entities = conn.execute("""
                            SELECT DISTINCT standard_name as entity_name, category as entity_type 
                            FROM core_entities 
                            WHERE project_id = ? 
                            LIMIT 20
                        """, (source_info['project_id'],)).fetchall()
            except Exception:
                # If all queries fail, return empty list
                entities = []
            
            # Parse JSON fields from res_papers schema
            paper_data = dict(paper) if paper else {}
            if paper_data.get('authors'):
                try:
                    paper_data['authors'] = json.loads(paper_data['authors'])
                except json.JSONDecodeError:
                    paper_data['authors'] = []
            
            # Map journal_name to journal for frontend compatibility
            if paper_data.get('journal_name'):
                paper_data['journal'] = paper_data['journal_name']
            
            # Add keywords field (empty for now, will be extracted later)
            if not paper_data.get('keywords'):
                paper_data['keywords'] = []
            
            experimental_data = dict(experimental) if experimental else {}
            if experimental_data.get('instruments'):
                try:
                    experimental_data['instruments'] = json.loads(experimental_data['instruments'])
                except json.JSONDecodeError:
                    experimental_data['instruments'] = []
            
            # Combine content from chunks
            content_text = "\n\n".join([chunk['chunk_text'] for chunk in chunks])
            
            return {
                "status": "success",
                "data": {
                    "source": dict(source),
                    "metadata": paper_data,
                    "experimental": experimental_data,
                    "content": {
                        "full_text": content_text,
                        "chunks_count": len(chunks)
                    },
                    "references": {
                        "entities": [dict(entity) for entity in entities],
                        "entities_count": len(entities),
                        "bibliography": bibliography,
                        "bibliography_count": len(bibliography)
                    }
                }
            }
    except Exception as e:
        logger.error(f"Error getting paper details: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{source_id}")
async def delete_source(source_id: int, user_id: int = 1):
    """Deletes a source and all its related AI data (SRO, Chunks)."""
    try:
        with db_manager.get_connection(user_id=user_id) as conn:
            # 1. Check existence
            source = conn.execute("SELECT id FROM sources WHERE id = ?", (source_id,)).fetchone()
            if not source:
                raise HTTPException(status_code=404, detail="Source not found")
            
            # 2. Sequential deletion
            conn.execute("DELETE FROM knowledge_graph WHERE source_id = ?", (source_id,))
            conn.execute("DELETE FROM res_chunks WHERE source_id = ?", (source_id,))
            conn.execute("DELETE FROM sources WHERE id = ?", (source_id,))
            conn.commit()
            
            return {"status": "success", "message": f"Source {source_id} deleted."}
    except Exception as e:
        logger.error(f"Error deleting source {source_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
