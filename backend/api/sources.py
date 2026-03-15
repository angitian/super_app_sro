import json
from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional, Dict
import logging
from backend.core.database.connection import db_manager

router = APIRouter(prefix="/api/sources", tags=["Sources"])
logger = logging.getLogger("SourceAPI")

@router.get("")
async def list_sources(project_id: List[int] = Query(default=[]), user_id: int = 1):
    """Lists all papers across multiple projects with their status."""
    try:
        if not project_id:
            return {"status": "success", "data": []}

        with db_manager.get_connection(user_id=user_id) as conn:
            placeholders = ",".join("?" * len(project_id))
            query = f"""
                SELECT 
                    s.id, s.project_id, s.filename, s.status, s.total_chunks, 
                    CASE WHEN s.processed_chunks > s.total_chunks THEN s.total_chunks ELSE s.processed_chunks END as processed_chunks,
                    s.created_at, s.metadata_json,
                    (SELECT COUNT(*) FROM knowledge_graph kg WHERE kg.source_id = s.id) as sro_count,
                    p.project_name
                FROM sources s
                LEFT JOIN core_projects p ON s.project_id = p.id
                WHERE s.project_id IN ({placeholders})
                ORDER BY s.id DESC
            """
            sources = conn.execute(query, tuple(project_id)).fetchall()
            # Parse metadata_json for each source
            data = []
            for row in sources:
                item = dict(row)
                if item.get('metadata_json'):
                    try:
                        item['metadata'] = json.loads(item['metadata_json'])
                    except:
                        item['metadata'] = {}
                data.append(item)
            return {"status": "success", "data": data}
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
