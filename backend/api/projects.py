from fastapi import APIRouter, HTTPException, Query, Body
import logging
from backend.core.database.connection import db_manager
from backend.core.database.repository import GovernanceRepository

router = APIRouter(prefix="/api/projects", tags=["Projects"])
logger = logging.getLogger("ProjectsAPI")

@router.get("")
async def list_projects(user_id: int = Query(..., description="The ID of the user whose projects are to be listed")):
    """Lists all projects for a user."""
    try:
        gov = GovernanceRepository(db_manager, user_id=user_id)
        projects = await gov.list_projects(user_id)
        return {"status": "success", "data": projects}
    except Exception as e:
        logger.error(f"Error listing projects: {e}")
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

@router.post("/")
async def create_project(project_name: str = Body(..., embed=True), objective: str = Body("", embed=True), user_id: int = Body(..., embed=True)):
    """Creates a new project for a user."""
    try:
        gov = GovernanceRepository(db_manager, user_id=user_id)
        project_id = await gov.create_project(user_id, project_name, objective)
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
