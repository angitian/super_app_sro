import os
import zipfile
import datetime
import logging

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger("SnapshotBackup")

def create_snapshot():
    project_root = os.path.abspath(".")
    backup_dir = os.path.join(project_root, "backup", "snapshots")
    os.makedirs(backup_dir, exist_ok=True)
    
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_filename = f"SRO_Code_Backup_{timestamp}.zip"
    zip_path = os.path.join(backup_dir, zip_filename)
    
    # Files/Folders to include
    include_dirs = ['backend', 'frontend', 'doc', 'tools']
    include_files = [
        'MASTER_CONTEXT.md', 'requirements.txt', '.env', 
        'main.py', 'dashboard_api.py', 'snapshot_backup.py',
        'job_ticket.json'
    ]
    
    # Exclusion patterns (to keep the zip small)
    exclude_patterns = ['__pycache__', 'venv', '.git', 'node_modules', '.gemini']
    
    logger.info(f"📦 Starting snapshot: {zip_filename}")
    
    try:
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # 1. Add specific directories
            for d in include_dirs:
                abs_d = os.path.join(project_root, d)
                if os.path.exists(abs_d):
                    for root, dirs, files in os.walk(abs_d):
                        # Filter out excluded directories
                        dirs[:] = [d for d in dirs if d not in exclude_patterns]
                        for file in files:
                            file_path = os.path.join(root, file)
                            arcname = os.path.relpath(file_path, project_root)
                            zipf.write(file_path, arcname)
            
            # 2. Add individual root files
            for f in include_files:
                file_path = os.path.join(project_root, f)
                if os.path.exists(file_path):
                    zipf.write(file_path, f)
                    
        logger.info(f"✅ Snapshot saved successfully: {zip_path}")
        return zip_path
    except Exception as e:
        logger.error(f"❌ Backup failed: {e}")
        return None

if __name__ == "__main__":
    create_snapshot()
