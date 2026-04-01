"""
Task Management API Endpoints
REST API for submitting, monitoring, and managing tasks
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Optional

from backend.shared_models.models import (
    TaskType, TaskRequest, TaskResponse, TaskListResponse
)
from backend.core.task_orchestrator import orchestrator_instance

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

@router.post("/submit", response_model=TaskResponse)
async def submit_task(
    request: TaskRequest,
    background_tasks: BackgroundTasks
):
    """
    Submit a new task for execution
    
    Args:
        request: Task request with type, user_id, project_id, etc.
        background_tasks: FastAPI background tasks
    
    Returns:
        TaskResponse with task_id and initial status
    """
    try:
        # Validate task request
        if not request.task_type:
            raise HTTPException(status_code=400, detail="Task type is required")
        
        if not request.user_id or not request.project_id:
            raise HTTPException(status_code=400, detail="User ID and Project ID are required")
        
        # Submit task to orchestrator
        task_response = await orchestrator_instance.submit_task(request)
        
        if task_response.status.value == "failed":
            raise HTTPException(
                status_code=400, 
                detail=f"Task submission failed: {task_response.error}"
            )
        
        return task_response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.get("/status/{task_id}", response_model=TaskResponse)
async def get_task_status(task_id: str):
    """
    Get current status of a specific task
    
    Args:
        task_id: Unique task identifier
    
    Returns:
        TaskResponse with current status and progress
    """
    try:
        task_status = await orchestrator_instance.get_task_status(task_id)
        
        if not task_status:
            raise HTTPException(status_code=404, detail="Task not found")
        
        return task_status
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.post("/cancel/{task_id}")
async def cancel_task(task_id: str):
    """
    Cancel a running task
    
    Args:
        task_id: Unique task identifier
    
    Returns:
        Success/failure message
    """
    try:
        success = await orchestrator_instance.cancel_task(task_id)
        
        if not success:
            raise HTTPException(
                status_code=404, 
                detail="Task not found or cannot be cancelled"
            )
        
        return {"message": "Task cancelled successfully", "task_id": task_id}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.get("/list/{user_id}", response_model=TaskListResponse)
async def list_user_tasks(
    user_id: int,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
):
    """
    List all tasks for a specific user
    
    Args:
        user_id: User identifier
        status: Optional status filter (pending, running, completed, failed, cancelled)
        limit: Maximum number of tasks to return
        offset: Number of tasks to skip
    
    Returns:
        TaskListResponse with list of tasks
    """
    try:
        tasks_response = await orchestrator_instance.list_user_tasks(user_id)
        
        if tasks_response.status == "error":
            raise HTTPException(status_code=500, detail="Failed to retrieve tasks")
        
        # Apply status filter if provided
        if status:
            filtered_tasks = [
                task for task in tasks_response.data 
                if task.status.value == status
            ]
            tasks_response.data = filtered_tasks
        
        # Apply pagination
        paginated_tasks = tasks_response.data[offset:offset + limit]
        
        return TaskListResponse(
            status="success",
            data=paginated_tasks
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.get("/types")
async def get_task_types():
    """
    Get all available task types
    
    Returns:
        List of available task types with descriptions
    """
    return {
        "task_types": [
            {
                "type": "research",
                "name": "Research Analysis",
                "description": "Analyze research papers and extract insights",
                "status": "available"
            },
            {
                "type": "kru_analysis", 
                "name": "KRU Exam Analysis",
                "description": "Analyze KRU examination questions and answers",
                "status": "coming_soon"
            },
            {
                "type": "debate_logic",
                "name": "Debate Logic Analysis", 
                "description": "Analyze argument structure and logical fallacies",
                "status": "coming_soon"
            },
            {
                "type": "edu_assessment",
                "name": "Educational Assessment",
                "description": "Assess educational content and learning outcomes", 
                "status": "coming_soon"
            }
        ]
    }

@router.get("/stats/{user_id}")
async def get_user_task_stats(user_id: int):
    """
    Get task statistics for a user
    
    Args:
        user_id: User identifier
    
    Returns:
        Task statistics by status and type
    """
    try:
        tasks_response = await orchestrator_instance.list_user_tasks(user_id)
        
        if tasks_response.status == "error":
            raise HTTPException(status_code=500, detail="Failed to retrieve tasks")
        
        tasks = tasks_response.data
        
        # Calculate statistics
        stats = {
            "total_tasks": len(tasks),
            "by_status": {},
            "by_type": {},
            "recent_tasks": []
        }
        
        # Count by status
        for status in ["pending", "running", "completed", "failed", "cancelled"]:
            stats["by_status"][status] = len([
                task for task in tasks if task.status.value == status
            ])
        
        # Count by type
        for task_type in ["research", "kru_analysis", "debate_logic", "edu_assessment"]:
            stats["by_type"][task_type] = len([
                task for task in tasks if task.task_type.value == task_type
            ])
        
        # Get recent tasks (last 5)
        stats["recent_tasks"] = tasks[:5]
        
        return stats
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.get("/queue/status")
async def get_queue_status():
    """
    Get overall task queue status (admin endpoint)
    
    Returns:
        Queue statistics and system health
    """
    try:
        # This would typically require admin authentication
        # For now, return basic queue info
        
        # Get running tasks count
        running_tasks = len(orchestrator_instance.running_tasks)
        
        return {
            "queue_status": "healthy",
            "running_tasks": running_tasks,
            "supported_task_types": [t.value for t in TaskType],
            "system_uptime": "System is running",  # Would implement actual uptime tracking
            "last_updated": "2024-03-25T20:00:00Z"  # Would implement actual timestamp
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# WebSocket endpoint for real-time updates (future enhancement)
@router.websocket("/ws/{task_id}")
async def websocket_task_updates(websocket, task_id: str):
    """
    WebSocket endpoint for real-time task updates
    TODO: Implement WebSocket support for real-time progress updates
    """
    await websocket.accept()
    try:
        # Send initial status
        task_status = await orchestrator_instance.get_task_status(task_id)
        if task_status:
            await websocket.send_json(task_status.dict())
        
        # Keep connection alive and send updates
        # TODO: Implement real-time update mechanism
        
    except Exception as e:
        await websocket.close(code=1000, reason=str(e))
