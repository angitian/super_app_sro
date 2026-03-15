from fastapi import APIRouter, BackgroundTasks, HTTPException
from backend.core.engine import engine_instance
import logging

router = APIRouter(prefix="/api/process", tags=["Processing"])
logger = logging.getLogger("ProcessAPI")

@router.post("/start")
async def start_processing(project_id: int, background_tasks: BackgroundTasks, user_id: int = 1):
    """Starts the SRO extraction pipeline in the background."""
    if engine_instance.is_running:
        return {"status": "warning", "message": "Engine is already running."}
    
    background_tasks.add_task(engine_instance.run_pipeline, user_id, project_id)
    return {"status": "success", "message": "Extraction pipeline started in background."}

@router.get("/status")
async def get_status():
    """Returns the current engine status."""
    return {
        "is_running": engine_instance.is_running,
        "status": "busy" if engine_instance.is_running else "idle"
    }
