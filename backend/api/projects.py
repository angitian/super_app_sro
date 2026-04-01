from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field
import logging
from backend.core.database.connection import db_manager
from backend.core.database.repository import GovernanceRepository
from backend.shared_models.models import ProjectListResponse, ProjectTreeResponse, ProjectTree, ProjectData, SourceWithPaper

router = APIRouter(prefix="/projects", tags=["Projects"])
logger = logging.getLogger("ProjectsAPI")


class CreateProjectBody(BaseModel):
    """JSON body from frontend (flat keys, same as previous Body(embed=True))."""

    project_name: str = Field(..., min_length=1)
    objective: str = ""
    user_id: int

@router.get("")
async def list_projects(user_id: int = Query(..., description="The user ID to fetch projects for")) -> ProjectListResponse:
    try:
        # 1. สร้าง Repository และดึงข้อมูล
        gov = GovernanceRepository(db_manager, user_id=user_id)
        projects = await gov.list_projects(user_id)

        # Migrate data from user_id 0 to user_id 1 (temporary)
        if user_id == 1 and not projects:
            logger.warning("⚠️ No projects found for user_id 1, migrating from user_id 0...")
            try:
                with db_manager.get_connection() as conn:
                    conn.execute("UPDATE core_projects SET user_id = 1 WHERE user_id = 0")
                    conn.execute("UPDATE sources SET user_id = 1 WHERE user_id = 0")
                    # Note: res_chunks and res_entities don't have user_id column
                    conn.commit()
                logger.info("✅ Successfully migrated data from user_id 0 to user_id 1")
                projects = await gov.list_projects(user_id)  # Re-fetch projects
            except Exception as e:
                logger.error(f"❌ Error migrating data from user_id 0 to user_id 1: {e}")

        # 2. ป้องกันกรณี projects เป็น None ให้กลายเป็น []
        if projects is None:
            projects = []

        logger.info(f"🚀 [API] Fetched {len(projects)} projects for user {user_id}")

        # 3. Convert to Pydantic models for type safety
        project_data = []
        for project in projects:
            # Calculate document count for this project
            try:
                with db_manager.get_connection(user_id=user_id) as conn:
                    doc_count = conn.execute(
                        "SELECT COUNT(*) as count FROM sources WHERE project_id = ?", 
                        (project.get('id'),)
                    ).fetchone()['count']
            except Exception as e:
                logger.warning(f"Failed to get document count for project {project.get('id')}: {e}")
                doc_count = 0
            
            project_data.append(ProjectData(
                id=project.get('id'),
                user_id=project.get('user_id') or user_id,  # Use fallback user_id if None
                org_id=project.get('org_id'),
                project_name=project.get('project_name'),
                objective=project.get('objective'),
                settings_json=project.get('settings_json'),
                status=project.get('status', 'active'),
                created_at=project.get('created_at'),
                document_count=doc_count  # Add calculated document count
            ))

        # 4. ส่งข้อมูลกลับในรูปแบบ Pydantic response model
        return ProjectListResponse(status="success", data=project_data)

    except Exception as e:
        logger.error(f"❌ [API] Error listing projects: {e}")
        # กรณี Error ควรส่ง 500 กลับไปเพื่อให้ Frontend ทราบ
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tree")
async def get_project_tree(user_id: int = Query(..., description="The user ID for the project tree")) -> ProjectTreeResponse:
    """Lists all projects and their sources (Tree view) for a user."""
    try:
        tree = await GovernanceRepository(db_manager, user_id=user_id).get_project_tree(user_id)
        
        # Convert to Pydantic models for type safety
        project_tree_data = []
        for project in tree:
            # Convert sources to SourceWithPaper models
            sources_data = []
            logger.info(f"Processing sources for project {project.get('id')}: {project.get('sources', [])}")
            for source in project.get('sources', []):
                # Skip sources with missing required fields
                if not source.get('source_id'):
                    logger.warning(f"Skipping source with missing source_id in project {project.get('id')}. Source data: {source}")
                    continue
                if not source.get('project_id'):
                    logger.warning(f"Skipping source {source.get('source_id')} with missing project_id. Source data: {source}")
                    continue

                # Extract paper metadata from metadata_json if available
                ai_title = None
                ai_authors = None
                ai_year = None
                ai_summary = None
                
                if source.get('metadata_json'):
                    try:
                        import json
                        metadata = json.loads(source.get('metadata_json'))
                        ai_metadata = metadata.get('ai_metadata', {})
                        ai_title = ai_metadata.get('title')
                        ai_authors = ', '.join(ai_metadata.get('authors', [])) if ai_metadata.get('authors') else None
                        ai_year = ai_metadata.get('publication_year')
                        ai_summary = ai_metadata.get('abstract')
                    except (json.JSONDecodeError, AttributeError):
                        pass
                    
                sources_data.append(SourceWithPaper(
                    id=source.get('source_id'),  # Use source_id as the id field
                    user_id=source.get('user_id') or user_id,  # Use fallback user_id if None
                    project_id=source.get('project_id'),
                    plugin_id=source.get('plugin_id', 1),
                    file_hash=source.get('file_hash'),
                    filename=source.get('filename'),
                    file_path=source.get('file_path'),
                    category=source.get('category'),
                    metadata_json=source.get('metadata_json'),
                    total_chunks=source.get('total_chunks', 0),
                    processed_chunks=source.get('processed_chunks', 0),
                    status=source.get('status', 'pending'),
                    error_msg=source.get('error_msg'),
                    last_processed_at=source.get('last_processed_at'),
                    created_at=source.get('created_at'),
                    project_name=source.get('project_name'),
                    ai_title=ai_title,  # Use extracted metadata
                    ai_authors=ai_authors,  # Use extracted metadata
                    ai_year=ai_year,  # Use extracted metadata
                    ai_summary=ai_summary  # Use extracted metadata
                ))
            
            # Create ProjectTree model
            project_tree_data.append(ProjectTree(
                id=project.get('id'),
                user_id=project.get('user_id') or user_id,  # Use fallback user_id if None
                org_id=project.get('org_id'),
                project_name=project.get('project_name'),
                objective=project.get('objective'),
                settings_json=project.get('settings_json'),
                status=project.get('status', 'active'),
                created_at=project.get('created_at'),
                sources=sources_data
            ))
        
        return ProjectTreeResponse(status="success", data=project_tree_data)
        
    except Exception as e:
        logger.error(f"Error getting project tree: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("")
@router.post("/", include_in_schema=False)
async def create_project(payload: CreateProjectBody):
    """Creates a new project for a user.

    Both ``POST /api/projects`` and ``POST /api/projects/`` are registered so
    requests never fall through to ``StaticFiles`` (which returns 405 for POST).
    """
    try:
        gov = GovernanceRepository(db_manager, user_id=payload.user_id)
        project_id = await gov.create_project(
            payload.user_id, payload.project_name, payload.objective
        )
        if project_id is None:
            raise HTTPException(status_code=500, detail="Failed to create project due to database error.")
        return {"status": "success", "data": {"id": project_id}}
    except Exception as e:
        logger.error(f"Error creating project: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{project_id}")
async def update_project(project_id: int, user_id: int = Query(..., description="The user ID performing the update"), payload: dict = Body(...)):
    """Updates an existing project's details."""
    try:
        project_name = payload.get("project_name")
        objective = payload.get("objective", "")
        if not project_name:
            raise HTTPException(status_code=400, detail="project_name is required")

        gov = GovernanceRepository(db_manager, user_id=user_id)
        success = await gov.update_project(user_id, project_id, project_name, objective)
        
        if not success:
            raise HTTPException(status_code=404, detail="Project not found or update failed")
            
        return {"status": "success", "message": "Project updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating project: {e}")
        raise HTTPException(status_code=500, detail=str(e))
@router.delete("/{project_id}")
async def delete_project(project_id: int, user_id: int = Query(...)):
    """Deletes a project and its associated data."""
    try:
        # We need to implement delete_project in GovernanceRepository or do it here
        with db_manager.get_connection(user_id=user_id) as conn:
            # Check if project exists and belongs to user
            project = conn.execute("SELECT id FROM core_projects WHERE id = ? AND user_id = ?", (project_id, user_id)).fetchone()
            if not project:
                raise HTTPException(status_code=404, detail="Project not found or unauthorized")
            
            # Delete related data (cascading manually if no FK cascade)
            conn.execute("DELETE FROM core_permissions WHERE project_id = ?", (project_id,))
            conn.execute("DELETE FROM sources WHERE project_id = ?", (project_id,))
            conn.execute("DELETE FROM core_projects WHERE id = ?", (project_id,))
            conn.commit()
            
            return {"status": "success", "message": "Project deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting project: {e}")
        raise HTTPException(status_code=500, detail=str(e))
