"""
Task Orchestrator - Scalable Task Management System
Routes tasks to appropriate handlers based on task type
"""

import asyncio
import uuid
import logging
from datetime import datetime
from typing import Dict, Type, Optional, Any
from abc import ABC, abstractmethod

from backend.shared_models.models import (
    TaskType, TaskStatus, TaskRequest, TaskResponse, TaskListResponse
)
from backend.core.database.connection import db_manager
from backend.core.task_manager import task_manager_instance
from backend.core.monitoring import monitoring_system

logger = logging.getLogger("TaskOrchestrator")

class BaseTaskHandler(ABC):
    """Abstract base class for task handlers"""
    
    def __init__(self, db_manager, task_id: str):
        self.db_manager = db_manager
        self.task_id = task_id
        self._should_stop = False
        
    @abstractmethod
    async def execute(self, request: TaskRequest) -> Dict[str, Any]:
        """Execute the task and return results"""
        pass
    
    @abstractmethod
    def get_task_name(self) -> str:
        """Get human-readable task name"""
        pass
    
    async def update_progress(self, progress: int, message: str = ""):
        """Update task progress in database and Redis"""
        try:
            # Use the task manager for enhanced progress updates
            from backend.core.task_manager import task_manager_instance
            await task_manager_instance.update_task_progress(self.task_id, progress, message)
            
            # Log to monitoring system
            monitoring_system.log_task_event(self.task_id, 'progress', f"{progress}%", self.get_task_type())
            
        except Exception as e:
            logger.error(f"Failed to update progress: {e}")
    
    def get_task_type(self) -> str:
        """Get the task type for monitoring - override in subclasses"""
        return "unknown"
    
    def should_stop(self) -> bool:
        """Check if task should be stopped"""
        return self._should_stop
    
    def stop(self):
        """Signal task to stop"""
        self._should_stop = True

class TaskOrchestrator:
    """Main task orchestrator that routes tasks to appropriate handlers"""
    
    def __init__(self):
        self.handlers: Dict[TaskType, Type[BaseTaskHandler]] = {}
        self.running_tasks: Dict[str, asyncio.Task] = {}
        self.db_manager = db_manager
        self.task_manager = task_manager_instance
        
    async def start(self):
        """Start the task manager and orchestrator"""
        await self.task_manager.start()
        await monitoring_system.start_monitoring()
        logger.info("Task Orchestrator started with monitoring")
    
    async def stop(self):
        """Stop the task manager and orchestrator"""
        await self.task_manager.stop()
        logger.info("Task Orchestrator stopped")
        
    def register_handler(self, task_type: TaskType, handler_class: Type[BaseTaskHandler]):
        """Register a handler for a specific task type"""
        self.handlers[task_type] = handler_class
        logger.info(f"Registered handler for {task_type}: {handler_class.__name__}")
    
    async def submit_task(self, request: TaskRequest) -> TaskResponse:
        """Submit a new task for execution"""
        # Validate that we have a handler for this task type
        if request.task_type not in self.handlers:
            return TaskResponse(
                task_id=str(uuid.uuid4()),
                status=TaskStatus.FAILED,
                message=f"No handler registered for task type: {request.task_type}",
                created_at=datetime.now(),
                error=f"Unsupported task type: {request.task_type}"
            )
        
        # Submit to task manager for background processing
        return await self.task_manager.submit_task(request)
    
    async def get_task_status(self, task_id: str) -> Optional[TaskResponse]:
        """Get current status of a task"""
        return await self.task_manager.get_task_status(task_id)
    
    async def cancel_task(self, task_id: str) -> bool:
        """Cancel a running task"""
        # For now, just mark as cancelled in the task manager
        await self.task_manager.fail_task(task_id, "Task cancelled by user", "Task cancelled")
        return True
    
    async def list_user_tasks(self, user_id: int) -> TaskListResponse:
        """List all tasks for a user"""
        try:
            with self.db_manager.get_connection() as conn:
                rows = conn.execute(
                    """SELECT task_id, status, message, created_at, started_at, 
                              completed_at, progress, result, error
                       FROM task_queue 
                       WHERE user_id = ? 
                       ORDER BY created_at DESC""",
                    (user_id,)
                ).fetchall()
                
                tasks = []
                for row in rows:
                    tasks.append(TaskResponse(
                        task_id=row['task_id'],
                        status=TaskStatus(row['status']),
                        message=row['message'],
                        created_at=datetime.fromisoformat(row['created_at']),
                        started_at=datetime.fromisoformat(row['started_at']) if row['started_at'] else None,
                        completed_at=datetime.fromisoformat(row['completed_at']) if row['completed_at'] else None,
                        progress=row['progress'],
                        result=eval(row['result']) if row['result'] else None,
                        error=row['error']
                    ))
                
                return TaskListResponse(status="success", data=tasks)
        except Exception as e:
            logger.error(f"Failed to list user tasks: {e}")
            return TaskListResponse(status="error", data=[])

# Global orchestrator instance
orchestrator_instance = TaskOrchestrator()
