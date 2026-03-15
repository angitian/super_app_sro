from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict
import logging
from backend.core.database.connection import db_manager
from backend.core.database.repository import GovernanceRepository

router = APIRouter(prefix="/api/projects", tags=["Projects"])
logger = logging.getLogger("ProjectsAPI")

@router.get("")
async def list_projects(user_id: int = 1):
    """Lists all projects for a user."""
    try:
        gov = GovernanceRepository(db_manager, user_id=user_id)
        projects = await gov.list_projects(user_id)
        return {"status": "success", "data": projects}
    except Exception as e:
        logger.error(f"Error listing projects: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tree")
async def get_project_tree(user_id: int = 1):
    """Lists all projects and their sources (Tree view) for a user."""
    try:
        gov = GovernanceRepository(db_manager, user_id=user_id)
        tree = await gov.get_project_tree(user_id)
        return {"status": "success", "data": tree}
    except Exception as e:
        logger.error(f"Error getting project tree: {e}")
        raise HTTPException(status_code=500, detail=str(e))
