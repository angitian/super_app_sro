from fastapi import APIRouter, BackgroundTasks, HTTPException
from backend.core.engine import engine_instance
import logging

# สร้าง "Router" สำหรับจัดการ API ที่เกี่ยวกับ "/api/process" โดยเฉพาะ
router = APIRouter(prefix="/process", tags=["Processing"])
logger = logging.getLogger("ProcessAPI")

# 1. API สำหรับ "เริ่ม" การประมวลผล
@router.post("/start")
async def start_processing(project_id: int, background_tasks: BackgroundTasks, user_id: int = 1):
    """Starts the SRO extraction pipeline in the background."""

    # ตรวจสอบก่อนว่ามีกระบวนการอื่นทำงานอยู่หรือไม่
    # เพื่อป้องกันการรันซ้ำซ้อน
    if engine_instance.is_running:
        logger.warning(f"Attempted to start pipeline for project {project_id} while it was already running.")
        return {"status": "warning", "message": "Engine is already running."}
    
    # --- จุดสำคัญอยู่ตรงนี้ ---
    # สั่งให้ FastAPI รัน 'engine_instance.run_full_pipeline' เป็น Background Task
    # หมายความว่า API จะตอบกลับไปทันทีว่า "เริ่มงานแล้ว" โดยไม่ต้องรอให้งานเสร็จ
    logger.info(f"Adding background task: run_full_pipeline for user {user_id}, project {project_id}")
    background_tasks.add_task(engine_instance.run_full_pipeline, user_id, project_id)
    
    # ตอบกลับไปยังหน้าเว็บทันที
    return {"status": "success", "message": "Extraction pipeline started in background."}


# 2. API สำหรับ "ตรวจสอบสถานะ"
@router.get("/status")
async def get_status():
    """Returns the current engine status."""

    # ส่งสถานะล่าสุดของ engine กลับไป (ทำงานอยู่ 'busy' หรือว่าง 'idle')
    # หน้าเว็บจะเรียก API นี้เป็นระยะๆ เพื่อดูว่ากระบวนการเสร็จแล้วหรือยัง
    return {
        "is_running": engine_instance.is_running,
        "status": "busy" if engine_instance.is_running else "idle"
    }