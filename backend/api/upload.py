import os
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from typing import List
import logging
from backend.core.database.connection import db_manager
from uuid import uuid4

router = APIRouter(prefix="/api/upload", tags=["Upload"])
logger = logging.getLogger("UploadAPI")

# Ensure upload directory exists
UPLOAD_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "sources"))
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("")
async def upload_files(
    files: List[UploadFile] = File(...), 
    project_id: int = Form(...), 
    user_id: int = Form(1)
):
    """
    Handles PDF uploads:
    1. Saves file to disk.
    2. Registers in the 'sources' table as 'pending'.
    """
    saved_sources = []
    try:
        for file in files:
            if not file.filename.lower().endswith('.pdf'):
                continue
            
            # 1. Unique filename to prevent collision
            file_ext = os.path.splitext(file.filename)[1]
            internal_name = f"{uuid4()}{file_ext}"
            file_path = os.path.join(UPLOAD_DIR, internal_name)
            
            # 2. Save to disk
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            # 3. Insert into Database
            with db_manager.get_connection(user_id=user_id) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO sources (project_id, filename, file_path, status, category, plugin_id)
                    VALUES (?, ?, ?, 'pending', 'research_paper', 1)
                """, (project_id, file.filename, file_path))
                source_id = cursor.lastrowid
                conn.commit()
                
                saved_sources.append({
                    "id": source_id,
                    "filename": file.filename,
                    "status": "pending"
                })
        
        return {
            "status": "success",
            "message": f"Successfully uploaded {len(saved_sources)} files.",
            "data": saved_sources
        }
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
