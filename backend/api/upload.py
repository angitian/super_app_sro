import os
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from typing import List, Optional
import logging
from backend.core.database.connection import db_manager
from uuid import uuid4

router = APIRouter(prefix="/upload", tags=["Upload"])
logger = logging.getLogger("UploadAPI")

# Ensure upload directory exists
UPLOAD_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "sources"))
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("")
async def upload_files(
    files: List[UploadFile] = File(...), 
    project_id: int = Form(...), 
    user_id: Optional[int] = Form(None)
):
    """
    Handles PDF uploads:
    1. Saves file to disk.
    2. Registers in the 'sources' table as 'pending'.
    """
    saved_sources = []
    failed_sources = []
    try:
        # Resolve owner from project when user_id is not provided/invalid.
        resolved_user_id = user_id if isinstance(user_id, int) and user_id > 0 else None
        if resolved_user_id is None:
            with db_manager.get_connection() as conn:
                row = conn.execute(
                    "SELECT user_id FROM core_projects WHERE id = ?",
                    (project_id,)
                ).fetchone()
                if not row:
                    raise HTTPException(status_code=404, detail="Project not found")
                resolved_user_id = int(row["user_id"])

        for file in files:
            if not file.filename.lower().endswith('.pdf'):
                failed_sources.append({
                    "filename": file.filename,
                    "error": "Only PDF files are supported."
                })
                continue
            
            file_path = None
            try:
                # 1. Unique filename to prevent collision
                file_ext = os.path.splitext(file.filename)[1]
                internal_name = f"{uuid4()}{file_ext}"
                file_path = os.path.join(UPLOAD_DIR, internal_name)
                
                # 2. Save to disk
                with open(file_path, "wb") as buffer:
                    shutil.copyfileobj(file.file, buffer)
                
                # 3. Insert into Database
                with db_manager.get_connection(user_id=resolved_user_id) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO sources (user_id, project_id, filename, file_path, status, category, plugin_id)
                        VALUES (?, ?, ?, ?, 'pending', 'research_paper', 1)
                    """, (resolved_user_id, project_id, file.filename, file_path))
                    source_id = cursor.lastrowid
                    conn.commit()
                    
                    saved_sources.append({
                        "id": source_id,
                        "filename": file.filename,
                        "status": "pending"
                    })
            except Exception as file_error:
                # If DB insert fails, delete the copied file to avoid orphan files.
                if file_path and os.path.exists(file_path):
                    try:
                        os.remove(file_path)
                    except Exception as cleanup_error:
                        logger.warning(f"Failed to remove orphan file '{file_path}': {cleanup_error}")
                failed_sources.append({
                    "filename": file.filename,
                    "error": str(file_error)
                })
                logger.error(f"Upload failed for '{file.filename}': {file_error}")

        if not saved_sources:
            detail = "Upload failed for all files."
            if failed_sources:
                detail = f"{detail} First error: {failed_sources[0]['error']}"
            raise HTTPException(status_code=500, detail=detail)

        return {
            "status": "success" if not failed_sources else "partial_success",
            "message": f"Uploaded {len(saved_sources)} file(s)." + (f" Failed: {len(failed_sources)}." if failed_sources else ""),
            "data": {
                "uploaded": saved_sources,
                "failed": failed_sources
            }
        }
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
