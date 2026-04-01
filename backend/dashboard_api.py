import os
import logging
import uvicorn
from typing import List
from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# ใช้ db_manager จาก connection ของเราเพื่ออ่านค่าจริง
from backend.core.database.connection import db_manager

logger = logging.getLogger("DashboardAPI")
app = FastAPI(title="SRO Dashboard API")

# Mount static files (Frontend UI)
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "public"))
os.makedirs(frontend_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

@app.get("/")
def serve_dashboard():
    dashboard_path = os.path.join(frontend_dir, "index.html")
    if os.path.exists(dashboard_path):
        return FileResponse(dashboard_path)
    return {"message": "index.html not found in frontend/public"}

@app.get("/api/metrics")
def get_dashboard_metrics(project_id: List[int] = Query(default=[]), user_id: int = 1):
    """ส่งคืนข้อมูลสถิติภาพรวมจากฐานข้อมูล (แยกตามโปรเจกต์ที่เลือก)"""
    try:
        if not project_id:
            return {
                "status": "success",
                "data": {
                    "sources_by_status": [],
                    "entities_by_category": [],
                    "top_relations": [],
                    "chunks_progress": {"total": 0, "processed": 0},
                    "pipeline_sources": []
                }
            }

        with db_manager.get_connection(user_id=user_id) as conn:
            cursor = conn.cursor()
            placeholders = ",".join("?" * len(project_id))
            params = tuple(project_id)
            
            # 1. ข้อมูล Sources
            cursor.execute(f"SELECT COUNT(*) as count, status FROM sources WHERE project_id IN ({placeholders}) GROUP BY status", params)
            sources_data = [{"count": row[0], "status": row[1]} for row in cursor.fetchall()]
            
            # 2. ข้อมูล Entities
            # Entities linked to selected projects. This assumes standard knowledge graph join or entity project_id mapping.
            # However, if core_entities doesn't have project_id, we join with knowledge_graph.
            cursor.execute(f"""
                SELECT COUNT(DISTINCT e.id) as count, e.category 
                FROM core_entities e
                JOIN knowledge_graph kg ON (kg.subject_entity_id = e.id OR kg.object_entity_id = e.id)
                WHERE kg.project_id IN ({placeholders})
                GROUP BY e.category
            """, params)
            entities_data = [{"count": row[0], "category": row[1]} for row in cursor.fetchall()]
            
            # 3. ข้อมูล Knowledge Graph (Relations)
            cursor.execute(f"""
                SELECT COUNT(*) as count, relation 
                FROM knowledge_graph 
                WHERE project_id IN ({placeholders})
                GROUP BY relation 
                ORDER BY count DESC LIMIT 10
            """, params)
            relations_data = [{"count": row[0], "relation": row[1]} for row in cursor.fetchall()]
            
            # 4. Total Chunks Processed
            cursor.execute(f"""
                SELECT 
                    SUM(total_chunks) as total, 
                    SUM(CASE WHEN processed_chunks > total_chunks THEN total_chunks ELSE processed_chunks END) as processed 
                FROM sources
                WHERE project_id IN ({placeholders})
            """, params)
            chunks_data = cursor.fetchone()
            chunks_progress = {
                "total": chunks_data[0] or 0,
                "processed": chunks_data[1] or 0
            }
            
            # 5. Pipeline Sources Details
            cursor.execute(f"""
                SELECT 
                    id, filename, status, total_chunks, 
                    CASE WHEN processed_chunks > total_chunks THEN total_chunks ELSE processed_chunks END as processed_chunks,
                    metadata_json
                FROM sources 
                WHERE project_id IN ({placeholders})
                ORDER BY 
                    CASE status
                        WHEN 'processing' THEN 1
                        WHEN 'pending' THEN 2
                        WHEN 'completed' THEN 3
                        ELSE 4
                    END,
                    id DESC
                LIMIT 10
            """, params)
            pipeline_sources = [
                {
                    "id": row[0],
                    "filename": row[1],
                    "status": row[2],
                    "total_chunks": row[3],
                    "processed_chunks": row[4],
                    "metadata_json": row[5]
                }
                for row in cursor.fetchall()
            ]

        return {
            "status": "success",
            "data": {
                "sources_by_status": sources_data,
                "entities_by_category": entities_data,
                "top_relations": relations_data,
                "chunks_progress": chunks_progress,
                "pipeline_sources": pipeline_sources
            }
        }
    except Exception as e:
        logger.error(f"Error fetching metrics: {e}")
        return {"status": "error", "message": str(e), "data": {}}

@app.get("/mindmap")
def serve_mindmap():
    mindmap_path = os.path.join(frontend_dir, "mindmap.html")
    if os.path.exists(mindmap_path):
        return FileResponse(mindmap_path)
    return {"message": "mindmap.html not found in frontend/public"}

@app.get("/api/mindmap")
def get_mindmap_data(project_id: int = 1, user_id: int = 1):
    """ส่งคืนข้อมูล SRO ในรูปแบบ Nodes และ Edges สำหรับวาด Mindmap"""
    try:
        with db_manager.get_connection(user_id=user_id) as conn:
            cursor = conn.cursor()
            
            # Check if sources table exists (prevent error if DB is new)
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sources'")
            if not cursor.fetchone():
                return {
                    "status": "success",
                    "data": {
                        "sources_by_status": [],
                        "entities_by_category": [],
                        "top_relations": [],
                        "chunks_progress": {"total": 0, "processed": 0},
                        "pipeline_sources": []
                    }
                }
            
            # ดึงข้อมูล SRO จาก Knowledge Graph
            query = """
                SELECT 
                    kg.id as edge_id,
                    kg.relation,
                    kg.confidence_score,
                    s.id as source_id, s.standard_name as source_name, s.category as source_category,
                    o.id as target_id, o.standard_name as target_name, o.category as target_category
                FROM knowledge_graph kg
                JOIN core_entities s ON kg.subject_entity_id = s.id
                JOIN core_entities o ON kg.object_entity_id = o.id
                WHERE kg.project_id = ?
            """
            cursor.execute(query, (project_id,))
            rows = cursor.fetchall()
            
            nodes_dict = {}
            edges = []
            
            for row in rows:
                # Add Source Node
                if row['source_id'] not in nodes_dict:
                    nodes_dict[row['source_id']] = {
                        "id": row['source_id'], 
                        "label": row['source_name'], 
                        "group": row['source_category'] or 'unknown'
                    }
                # Add Target Node
                if row['target_id'] not in nodes_dict:
                    nodes_dict[row['target_id']] = {
                        "id": row['target_id'], 
                        "label": row['target_name'], 
                        "group": row['target_category'] or 'unknown'
                    }
                
                # Add Edge
                edges.append({
                    "id": row['edge_id'],
                    "from": row['source_id'],
                    "to": row['target_id'],
                    "label": row['relation'],
                    "value": row['confidence_score'] or 0.5
                })

            return {
                "status": "success",
                "data": {
                    "nodes": list(nodes_dict.values()),
                    "edges": edges
                }
            }
    except Exception as e:
        logger.error(f"Error fetching mindmap: {e}")
        return {"status": "error", "message": str(e), "data": {}}

if __name__ == "__main__":
    logger.info("Starting Dashboard Server at http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
