import os
import hashlib
import json
import logging
from datetime import datetime

# --- 1. IMPORT CLASSIFIER ---
from backend.core.logic.utils.document_classifier import DocumentClassifier

logger = logging.getLogger("FolderScanner")

class FolderScanner:
    def __init__(self, folder_path: str):
        self.folder_path = os.path.abspath(folder_path)
        self.allowed_extensions = {'.pdf'}
        # --- 2. CREATE CLASSIFIER INSTANCE ---
        self.classifier = DocumentClassifier()

    def scan(self, project_id=1, user_id=1):
        """
        Scans files, classifies them, and creates/updates job_ticket.json.
        """
        if not os.path.exists(self.folder_path):
            logger.error(f"❌ Folder not found: {self.folder_path}")
            return []

        tasks = []
        logger.info(f"🔍 Scanning files in: {self.folder_path}")

        for filename in os.listdir(self.folder_path):
            ext = os.path.splitext(filename)[1].lower()
            if ext in self.allowed_extensions:
                file_path = os.path.join(self.folder_path, filename)
                
                # --- 3. CLASSIFY AND GET CATEGORY ---
                logger.info(f"  - Classifying '{filename}'...")
                category = self.classifier.classify(file_path)
                logger.info(f"  - Result: Classified as '{category}'")

                try:
                    with open(file_path, "rb") as f:
                        f_hash = hashlib.md5(f.read()).hexdigest()
                except Exception as e:
                    logger.warning(f"⚠️ Could not create hash for {filename}: {e}")
                    f_hash = "unknown"
                
                # --- 4. UPDATE TASK STRUCTURE ---
                tasks.append({
                    "filename": filename,
                    "full_path": file_path,
                    "file_hash": f_hash,
                    "category": category,  # Add the new category field
                    "status": "pending_registration" # A more descriptive initial status
                })

        # --- Job Ticket Generation (remains the same) ---
        job_ticket = {
            "metadata": {
                "project_id": project_id,
                "user_id": user_id,
                "scan_time": datetime.now().isoformat(),
                "total_files": len(tasks)
            },
            "tasks": tasks
        }
        
        output_path = "job_ticket.json"
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(job_ticket, f, indent=4, ensure_ascii=False)
            logger.info(f"✅ Updated {output_path} successfully ({len(tasks)} files found).")
        except Exception as e:
            logger.error(f"❌ Could not write to job_ticket.json: {e}")

        return tasks