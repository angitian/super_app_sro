# backend/main.py - Refactored for Task Orchestrator

# Load .env variables at the absolute beginning to ensure all modules have access
from dotenv import load_dotenv
load_dotenv()

import asyncio
import logging
import argparse
import sys

# Import Task Orchestrator and models
from backend.core.task_orchestrator import orchestrator_instance
from backend.shared_models.models import TaskType, TaskPriority, TaskRequest
from backend.tasks.research_service import ResearchTaskHandler
from backend.tasks.kru_analysis_service import KRUAnalysisTaskHandler
from backend.tasks.debate_logic_service import DebateLogicTaskHandler

# Setup basic logging configuration
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("MainRunner")

async def main():
    """
    Main entry point for running tasks via Task Orchestrator.
    Supports multiple task types and provides better scalability.
    """
    # Set up argument parser
    parser = argparse.ArgumentParser(description="Run SRO Intelligence Tasks via Task Orchestrator.")
    parser.add_argument("--task-type", type=str, default="research", 
                       choices=["research", "kru_analysis", "debate_logic", "edu_assessment"],
                       help="Type of task to execute.")
    parser.add_argument("--user-id", type=int, default=1, help="ID of the user to process for.")
    parser.add_argument("--project-id", type=int, default=1, help="ID of the project to process.")
    parser.add_argument("--priority", type=str, default="medium",
                       choices=["low", "medium", "high", "urgent"],
                       help="Task priority level.")
    parser.add_argument("--wait", action="store_true", 
                       help="Wait for task completion before exiting.")
    parser.add_argument("--status", type=str, 
                       help="Check status of a specific task by task_id.")
    parser.add_argument("--list-tasks", type=int, metavar="USER_ID",
                       help="List all tasks for a specific user.")
    
    args = parser.parse_args()

    # Initialize task handlers
    await initialize_task_handlers()

    # Handle different command modes
    if args.status:
        await check_task_status(args.status)
    elif args.list_tasks:
        await list_user_tasks(args.list_tasks)
    else:
        await submit_and_execute_task(args)

async def initialize_task_handlers():
    """Register all available task handlers"""
    logger.info("🔧 Initializing task handlers...")
    
    # Start the orchestrator
    await orchestrator_instance.start()
    
    # Register Research handler
    orchestrator_instance.register_handler(TaskType.RESEARCH, ResearchTaskHandler)
    
    # Register KRU Analysis handler
    orchestrator_instance.register_handler(TaskType.KRU_ANALYSIS, KRUAnalysisTaskHandler)
    
    # Register Debate Logic handler
    orchestrator_instance.register_handler(TaskType.DEBATE_LOGIC, DebateLogicTaskHandler)
    
    # TODO: Add EDU_ASSESSMENT handler when implemented
    # orchestrator_instance.register_handler(TaskType.EDU_ASSESSMENT, EduAssessmentTaskHandler)
    
    logger.info("✅ Task handlers initialized")

async def submit_and_execute_task(args):
    """Submit a new task and optionally wait for completion"""
    logger.info("--- SRO Task Orchestrator ---")
    logger.info(f"Task Type: {args.task_type}")
    logger.info(f"User ID: {args.user_id}")
    logger.info(f"Project ID: {args.project_id}")
    logger.info(f"Priority: {args.priority}")

    try:
        # Create task request
        task_request = TaskRequest(
            task_type=TaskType(args.task_type),
            user_id=args.user_id,
            project_id=args.project_id,
            priority=TaskPriority(args.priority),
            parameters={
                "command_line": True,
                "original_args": vars(args)
            }
        )

        # Submit task
        logger.info("📤 Submitting task to orchestrator...")
        task_response = await orchestrator_instance.submit_task(task_request)
        
        if task_response.status.value == "failed":
            logger.error(f"❌ Task submission failed: {task_response.error}")
            sys.exit(1)

        logger.info("✅ Task submitted successfully!")
        logger.info(f"   Task ID: {task_response.task_id}")
        logger.info(f"   Status: {task_response.status.value}")
        logger.info(f"   Message: {task_response.message}")

        if args.wait:
            logger.info("⏳ Waiting for task completion...")
            await wait_for_completion(task_response.task_id)
        else:
            logger.info("🚀 Task is running in background.")
            logger.info(f"💡 Check status with: python main.py --status {task_response.task_id}")

    except Exception as e:
        logger.critical(f"A critical error occurred: {e}", exc_info=True)
        sys.exit(1)

async def wait_for_completion(task_id: str):
    """Wait for task completion and show progress"""
    last_progress = -1
    while True:
        task_status = await orchestrator_instance.get_task_status(task_id)
        
        if not task_status:
            logger.error("❌ Task not found!")
            break
            
        # Show progress if changed
        if task_status.progress != last_progress:
            logger.info(f"📊 Progress: {task_status.progress}% - {task_status.message}")
            last_progress = task_status.progress
        
        # Check if completed
        if task_status.status.value in ["completed", "failed", "cancelled"]:
            if task_status.status.value == "completed":
                logger.info("🎉 Task completed successfully!")
                if task_status.result:
                    logger.info(f"📋 Results: {task_status.result}")
            elif task_status.status.value == "failed":
                logger.error(f"❌ Task failed: {task_status.error}")
            else:
                logger.info("⏹️ Task was cancelled")
            break
            
        await asyncio.sleep(2)  # Check every 2 seconds

async def check_task_status(task_id: str):
    """Check and display status of a specific task"""
    task_status = await orchestrator_instance.get_task_status(task_id)
    
    if not task_status:
        logger.error(f"❌ Task {task_id} not found!")
        return
    
    logger.info(f"📋 Task Status for {task_id}:")
    logger.info(f"   Status: {task_status.status.value}")
    logger.info(f"   Message: {task_status.message}")
    logger.info(f"   Progress: {task_status.progress}%")
    logger.info(f"   Created: {task_status.created_at}")
    
    if task_status.started_at:
        logger.info(f"   Started: {task_status.started_at}")
    if task_status.completed_at:
        logger.info(f"   Completed: {task_status.completed_at}")
    if task_status.error:
        logger.error(f"   Error: {task_status.error}")
    if task_status.result:
        logger.info(f"   Result: {task_status.result}")

async def list_user_tasks(user_id: int):
    """List all tasks for a user"""
    tasks_response = await orchestrator_instance.list_user_tasks(user_id)
    
    if tasks_response.status == "error":
        logger.error("❌ Failed to retrieve tasks")
        return
    
    logger.info(f"📋 Tasks for User {user_id}:")
    
    if not tasks_response.data:
        logger.info("   No tasks found")
        return
    
    for task in tasks_response.data:
        status_emoji = {
            "pending": "⏳",
            "running": "🔄", 
            "completed": "✅",
            "failed": "❌",
            "cancelled": "⏹️"
        }.get(task.status.value, "❓")
        
        logger.info(f"   {status_emoji} {task.task_id[:8]}... - {task.status.value} - {task.message}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Process stopped by user.")
    except Exception as e:
        logger.critical(f"Unexpected error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        # Cleanup orchestrator
        try:
            asyncio.run(orchestrator_instance.stop())
        except Exception as e:
            logger.warning(f"Failed to stop orchestrator: {e}")
