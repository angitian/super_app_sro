"""
Enhanced Background Task Manager
Handles task queuing, scheduling, and real-time status updates
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, Any
from dataclasses import dataclass

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logging.warning("Redis not available. Using in-memory task storage.")

from backend.shared_models.models import TaskStatus, TaskPriority, TaskRequest, TaskResponse
from backend.core.database.connection import db_manager

logger = logging.getLogger("TaskManager")

@dataclass
class TaskQueueItem:
    """Task item in queue"""
    task_id: str
    request: TaskRequest
    priority: TaskPriority
    created_at: datetime
    status: TaskStatus
    progress: int = 0
    message: str = ""
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class TaskPriorityQueue:
    """Priority queue for tasks"""
    
    def __init__(self):
        self._queues = {
            TaskPriority.URGENT: asyncio.Queue(),
            TaskPriority.HIGH: asyncio.Queue(),
            TaskPriority.MEDIUM: asyncio.Queue(),
            TaskPriority.LOW: asyncio.Queue()
        }
        self._priority_order = [
            TaskPriority.URGENT,
            TaskPriority.HIGH,
            TaskPriority.MEDIUM,
            TaskPriority.LOW
        ]
    
    async def put(self, item: TaskQueueItem):
        """Add task to appropriate priority queue"""
        await self._queues[item.priority].put(item)
        logger.debug(f"Task {item.task_id} queued with priority {item.priority}")
    
    async def get(self) -> Optional[TaskQueueItem]:
        """Get next task by priority"""
        for priority in self._priority_order:
            try:
                return self._queues[priority].get_nowait()
            except asyncio.QueueEmpty:
                continue
        return None
    
    def size(self) -> int:
        """Get total queue size"""
        return sum(queue.qsize() for queue in self._queues.values())

class TaskManager:
    """Enhanced task manager with background processing and Redis support"""
    
    def __init__(self, max_concurrent_tasks: int = 3):
        self.max_concurrent_tasks = max_concurrent_tasks
        self.task_queue = TaskPriorityQueue()
        self.running_tasks: Dict[str, asyncio.Task] = {}
        self.task_cache: Dict[str, TaskQueueItem] = {}
        
        # Redis setup for distributed task management
        self.redis_client = None
        if REDIS_AVAILABLE:
            try:
                self.redis_client = redis.Redis(
                    host='localhost', 
                    port=6379, 
                    db=0, 
                    decode_responses=True
                )
                self.redis_client.ping()
                logger.info("Redis connected for distributed task management")
            except Exception as e:
                logger.warning(f"Redis connection failed: {e}. Using local storage.")
        
        self._worker_task = None
        self._cleanup_task = None
        self._running = False
    
    async def start(self):
        """Start the task manager background workers"""
        if self._running:
            return
        
        self._running = True
        self._worker_task = asyncio.create_task(self._worker_loop())
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        logger.info("Task Manager started")
    
    async def stop(self):
        """Stop the task manager and all running tasks"""
        self._running = False
        
        # Cancel worker tasks
        if self._worker_task:
            self._worker_task.cancel()
        if self._cleanup_task:
            self._cleanup_task.cancel()
        
        # Cancel all running tasks
        for task_id, task in self.running_tasks.items():
            task.cancel()
            logger.info(f"Cancelled task {task_id}")
        
        # Wait for tasks to complete
        if self.running_tasks:
            await asyncio.gather(*self.running_tasks.values(), return_exceptions=True)
        
        logger.info("Task Manager stopped")
    
    async def submit_task(self, request: TaskRequest) -> TaskResponse:
        """Submit a new task to the queue"""
        task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(str(request))}"
        
        # Create queue item
        queue_item = TaskQueueItem(
            task_id=task_id,
            request=request,
            priority=request.priority,
            created_at=datetime.now(),
            status=TaskStatus.PENDING,
            message="Task queued for execution"
        )
        
        # Add to cache
        self.task_cache[task_id] = queue_item
        
        # Save to database
        await self._save_task_to_db(queue_item)
        
        # Publish to Redis if available
        if self.redis_client:
            await self._publish_task_update(queue_item)
        
        # Add to priority queue
        await self.task_queue.put(queue_item)
        
        logger.info(f"Task {task_id} submitted with priority {request.priority}")
        
        return TaskResponse(
            task_id=task_id,
            status=TaskStatus.PENDING,
            message="Task submitted successfully",
            created_at=queue_item.created_at,
            progress=0
        )
    
    async def get_task_status(self, task_id: str) -> Optional[TaskResponse]:
        """Get current status of a task"""
        # Check cache first
        if task_id in self.task_cache:
            item = self.task_cache[task_id]
            return self._item_to_response(item)
        
        # Check database
        try:
            with db_manager.get_connection() as conn:
                row = conn.execute(
                    """SELECT task_id, status, message, created_at, started_at, 
                              completed_at, progress, result, error
                       FROM task_queue WHERE task_id = ?""",
                    (task_id,)
                ).fetchone()
                
                if row:
                    return TaskResponse(
                        task_id=row['task_id'],
                        status=TaskStatus(row['status']),
                        message=row['message'],
                        created_at=datetime.fromisoformat(row['created_at']),
                        started_at=datetime.fromisoformat(row['started_at']) if row['started_at'] else None,
                        completed_at=datetime.fromisoformat(row['completed_at']) if row['completed_at'] else None,
                        progress=row['progress'],
                        result=eval(row['result']) if row['result'] else None,
                        error=row['error']
                    )
        except Exception as e:
            logger.error(f"Failed to get task status from DB: {e}")
        
        return None
    
    async def update_task_progress(self, task_id: str, progress: int, message: str = ""):
        """Update task progress"""
        if task_id in self.task_cache:
            item = self.task_cache[task_id]
            item.progress = progress
            item.message = message
            
            # Update database
            await self._update_task_in_db(item)
            
            # Publish to Redis
            if self.redis_client:
                await self._publish_task_update(item)
    
    async def complete_task(self, task_id: str, result: Dict[str, Any], message: str = "Task completed"):
        """Mark task as completed"""
        if task_id in self.task_cache:
            item = self.task_cache[task_id]
            item.status = TaskStatus.COMPLETED
            item.progress = 100
            item.message = message
            item.result = result
            
            await self._update_task_in_db(item)
            
            if self.redis_client:
                await self._publish_task_update(item)
            
            # Remove from running tasks
            if task_id in self.running_tasks:
                del self.running_tasks[task_id]
    
    async def fail_task(self, task_id: str, error: str, message: str = "Task failed"):
        """Mark task as failed"""
        if task_id in self.task_cache:
            item = self.task_cache[task_id]
            item.status = TaskStatus.FAILED
            item.message = message
            item.error = error
            
            await self._update_task_in_db(item)
            
            if self.redis_client:
                await self._publish_task_update(item)
            
            # Remove from running tasks
            if task_id in self.running_tasks:
                del self.running_tasks[task_id]
    
    async def _worker_loop(self):
        """Main worker loop for processing tasks"""
        logger.info("Task worker loop started")
        
        while self._running:
            try:
                # Check if we can start new tasks
                if len(self.running_tasks) < self.max_concurrent_tasks:
                    # Get next task from queue
                    queue_item = await asyncio.wait_for(
                        self.task_queue.get(), 
                        timeout=1.0
                    )
                    
                    # Start task execution
                    task = asyncio.create_task(self._execute_task(queue_item))
                    self.running_tasks[queue_item.task_id] = task
                    
                else:
                    # Wait a bit before checking again
                    await asyncio.sleep(0.1)
                    
            except asyncio.TimeoutError:
                # No tasks in queue, continue
                continue
            except Exception as e:
                logger.error(f"Error in worker loop: {e}")
                await asyncio.sleep(1.0)
    
    async def _execute_task(self, queue_item: TaskQueueItem):
        """Execute a single task"""
        task_id = queue_item.task_id
        
        try:
            # Update status to running
            queue_item.status = TaskStatus.RUNNING
            queue_item.message = f"Starting {queue_item.request.task_type.value} task"
            await self._update_task_in_db(queue_item)
            
            if self.redis_client:
                await self._publish_task_update(queue_item)
            
            # Get task handler from orchestrator
            from backend.core.task_orchestrator import orchestrator_instance
            handler_class = orchestrator_instance.handlers.get(queue_item.request.task_type)
            
            if not handler_class:
                raise Exception(f"No handler for task type: {queue_item.request.task_type}")
            
            # Create handler and execute
            handler = handler_class(db_manager, task_id)
            result = await handler.execute(queue_item.request)
            
            # Mark as completed
            await self.complete_task(task_id, result, f"{queue_item.request.task_type.value} task completed successfully")
            
        except Exception as e:
            logger.error(f"Task {task_id} failed: {e}")
            await self.fail_task(task_id, str(e))
    
    async def _cleanup_loop(self):
        """Cleanup completed tasks from cache"""
        while self._running:
            try:
                # Clean up tasks older than 1 hour
                cutoff_time = datetime.now() - timedelta(hours=1)
                
                tasks_to_remove = []
                for task_id, item in self.task_cache.items():
                    if (item.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED] 
                        and item.created_at < cutoff_time):
                        tasks_to_remove.append(task_id)
                
                for task_id in tasks_to_remove:
                    del self.task_cache[task_id]
                    logger.debug(f"Cleaned up task {task_id} from cache")
                
                # Sleep for 5 minutes before next cleanup
                await asyncio.sleep(300)
                
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
                await asyncio.sleep(60)
    
    async def _save_task_to_db(self, item: TaskQueueItem):
        """Save task to database"""
        try:
            with db_manager.get_connection() as conn:
                conn.execute(
                    """INSERT OR REPLACE INTO task_queue 
                       (task_id, task_type, user_id, project_id, parameters, 
                        priority, status, message, created_at, progress)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        item.task_id, item.request.task_type.value, 
                        item.request.user_id, item.request.project_id,
                        str(item.request.parameters), item.priority.value,
                        item.status.value, item.message, 
                        item.created_at.isoformat(), item.progress
                    )
                )
        except Exception as e:
            logger.error(f"Failed to save task to DB: {e}")
    
    async def _update_task_in_db(self, item: TaskQueueItem):
        """Update task in database"""
        try:
            with db_manager.get_connection() as conn:
                update_fields = ["status = ?", "message = ?", "progress = ?"]
                params = [item.status.value, item.message, item.progress]
                
                if item.status == TaskStatus.RUNNING:
                    update_fields.append("started_at = ?")
                    params.append(datetime.now().isoformat())
                elif item.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                    update_fields.append("completed_at = ?")
                    params.append(datetime.now().isoformat())
                
                if item.result is not None:
                    update_fields.append("result = ?")
                    params.append(str(item.result))
                
                if item.error is not None:
                    update_fields.append("error = ?")
                    params.append(item.error)
                
                params.append(item.task_id)
                
                conn.execute(
                    f"UPDATE task_queue SET {', '.join(update_fields)} WHERE task_id = ?",
                    params
                )
        except Exception as e:
            logger.error(f"Failed to update task in DB: {e}")
    
    async def _publish_task_update(self, item: TaskQueueItem):
        """Publish task update to Redis"""
        try:
            message = {
                "task_id": item.task_id,
                "status": item.status.value,
                "progress": item.progress,
                "message": item.message,
                "timestamp": datetime.now().isoformat()
            }
            
            self.redis_client.publish(
                f"task_updates:{item.task_id}", 
                json.dumps(message)
            )
            
            # Also publish to general channel
            self.redis_client.publish(
                "task_updates", 
                json.dumps(message)
            )
            
        except Exception as e:
            logger.error(f"Failed to publish task update to Redis: {e}")
    
    def _item_to_response(self, item: TaskQueueItem) -> TaskResponse:
        """Convert queue item to response"""
        return TaskResponse(
            task_id=item.task_id,
            status=item.status,
            message=item.message,
            created_at=item.created_at,
            progress=item.progress,
            result=item.result,
            error=item.error
        )

# Global task manager instance
task_manager_instance = TaskManager()
