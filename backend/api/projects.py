from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field
import logging
from backend.core.database.connection import db_manager
from backend.core.database.repository import GovernanceRepository

router = APIRouter(prefix="/projects", tags=["Projects"])
logger = logging.getLogger("ProjectsAPI")


class CreateProjectBody(BaseModel):
    """JSON body from frontend (flat keys, same as previous Body(embed=True))."""

    project_name: str = Field(..., min_length=1)
    objective: str = ""
    user_id: int

@router.get("")
async def list_projects(user_id: int = Query(..., description="The user ID to fetch projects for")):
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
                    conn.execute("UPDATE res_entities SET user_id = 1 WHERE user_id = 0")
                    conn.execute("UPDATE res_chunks SET user_id = 1 WHERE user_id = 0")
                    conn.commit()
                logger.info("✅ Successfully migrated data from user_id 0 to user_id 1")
                projects = await gov.list_projects(user_id)  # Re-fetch projects
            except Exception as e:
                logger.error(f"❌ Error migrating data from user_id 0 to user_id 1: {e}")

        # 2. ป้องกันกรณี projects เป็น None ให้กลายเป็น []
        if projects is None:
            projects = []

        logger.info(f"🚀 [API] Fetched {len(projects)} projects for user {user_id}")

        # 3. ส่งข้อมูลกลับในรูปแบบที่ core/projects.js ต้องการ
        return {
            "status": "success",
            "data": projects
        }

    except Exception as e:
        logger.error(f"❌ [API] Error listing projects: {e}")
        # กรณี Error ควรส่ง 500 กลับไปเพื่อให้ Frontend ทราบ
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tree")
async def get_project_tree(user_id: int = Query(..., description="The user ID for the project tree")):
    """Lists all projects and their sources (Tree view) for a user."""
    try:
        gov = GovernanceRepository(db_manager, user_id=user_id)
        tree = await gov.get_project_tree(user_id)
        return {"status": "success", "data": tree}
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
        gov = GovernanceRepository(db_manager, user_id=user_id)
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
