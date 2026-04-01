import os
import uvicorn
import logging
import hashlib
import secrets
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# --- Correct Relative Imports ---
# ใช้จุด (.) เพื่ออ้างอิงไฟล์ใน Package เดียวกัน ป้องกัน ModuleNotFoundError
# from backend.database import engine
# from backend.models import Base
from backend.api.auth import router as auth_router
from backend.api.sources import router as source_router
from backend.api.chat import router as chat_router
from backend.api.upload import router as upload_router
from backend.api.process import router as process_router
from backend.api.projects import router as projects_router
from backend.api.permissions import router as permissions_router
from backend.api.admin import router as admin_router
from backend.core.database.connection import DBConnection

# --- Configuration & Logging ---
load_dotenv()

# Configure root logger to capture all log messages
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),  # Console output
    ]
)

# Set specific logger levels
logging.getLogger("ResearchPlugin").setLevel(logging.INFO)
logging.getLogger("ResearchRepository").setLevel(logging.INFO)
logging.getLogger("ResearchExtractor").setLevel(logging.INFO)
logging.getLogger("SROEngine").setLevel(logging.INFO)
logging.getLogger("PluginManager").setLevel(logging.INFO)

logger = logging.getLogger("SRO_WebApp")

# --- Password Hashing with SHA-256 + Salt ---
def get_password_hash(password: str) -> str:
    """Generate SHA-256 hash with salt."""
    salt = secrets.token_hex(32)  # 64-character salt
    password_hash = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}${password_hash}"  # Store as salt$hash

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against SHA-256 hash with salt."""
    try:
        salt, stored_hash = hashed_password.split('$')
        computed_hash = hashlib.sha256((salt + plain_password).encode()).hexdigest()
        return computed_hash == stored_hash
    except (ValueError, AttributeError):
        return False

# --- Initialize FastAPI ---
app = FastAPI(
    title="SRO Super App API",
    description="Main API server for the SRO Intelligence Platform.",
    version="1.0.0"
)

# --- Middleware ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def create_admin_user_if_not_exists():
    """สร้าง User admin อัตโนมัติถ้ายังไม่มีในระบบ และ Migration password hash"""
    # --- Database Setup ---
    # Use master_vault.db for production with real extracted data
    db = DBConnection(base_data_dir="data")
    # Use the default master_vault.db (encrypted) with real data
    # db.master_path = os.path.join("data", "super_app.db")  # Commented out - use default
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # ตรวจสอบว่ามีตาราง core_users หรือยังก่อน Query
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='core_users'")
            if not cursor.fetchone():
                logger.warning("⚠️ Table 'core_users' does not exist yet. Skipping admin creation.")
                return

            # ตรวจสอบและเพิ่ม password_hash column ถ้ายังไม่มี
            cursor.execute("PRAGMA table_info(core_users)")
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'password_hash' not in columns:
                cursor.execute("ALTER TABLE core_users ADD COLUMN password_hash TEXT")
                logger.info("✅ Added password_hash column to core_users table")
            
            if 'updated_at' not in columns:
                cursor.execute("ALTER TABLE core_users ADD COLUMN updated_at DATETIME DEFAULT CURRENT_TIMESTAMP")
                logger.info("✅ Added updated_at column to core_users table")

            cursor.execute("SELECT id, password_hash FROM core_users WHERE username = 'admin'")
            admin_user = cursor.fetchone()

            if not admin_user:
                # สร้าง admin user ใหม่พร้อม password hash (SHA-256 + Salt)
                password = 'admin123'
                hashed_password = get_password_hash(password)
                cursor.execute(
                    "INSERT INTO core_users (username, full_name, role, status, password_hash) VALUES (?, ?, ?, ?, ?)",
                    ('admin', 'System Administrator', 'admin', 'active', hashed_password)
                )
                conn.commit()
                logger.info("✅ สร้าง User admin (admin) สำเร็จพร้อม password hash")
            else:
                # ตรวจสอบว่ามี password hash หรือไม่
                if not admin_user['password_hash']:
                    # อัพเดต password hash สำหรับ admin user ที่มีอยู่แล้ว (SHA-256 + Salt)
                    password = 'admin123'
                    hashed_password = get_password_hash(password)
                    cursor.execute(
                        "UPDATE core_users SET password_hash = ?, updated_at = CURRENT_TIMESTAMP WHERE username = ?",
                        (hashed_password, 'admin')
                    )
                    conn.commit()
                    logger.info("✅ อัพเดต password hash สำหรับ admin user")
                else:
                    logger.info("ℹ️ Admin user already has password hash")

            # สร้าง plugins ถ้ายังไม่มี
            plugins = [
                ('paper', 'Paper Research Plugin'),
                ('kru', 'Teacher Assistant Plugin'),
                ('generic', 'Document Management Plugin')
            ]
            
            for plugin_key, plugin_name in plugins:
                cursor.execute("SELECT id FROM core_plugins WHERE plugin_key = ?", (plugin_key,))
                if not cursor.fetchone():
                    cursor.execute(
                        "INSERT INTO core_plugins (plugin_key, plugin_name, is_active) VALUES (?, ?, ?)",
                        (plugin_key, plugin_name, 1)
                    )
            
            conn.commit()
            logger.info("✅ Plugins initialized successfully")
            
    except Exception as e:
        logger.error(f"❌ เกิดข้อผิดพลาดในการสร้าง User admin: {e}")

# --- Startup Event ---
@app.on_event("startup")
async def startup_event():
    logger.info("🚀 Starting SRO WebApp Services...")
    try:
        # Base.metadata.create_all(bind=engine)
        logger.info("✅ Database Migration: Schema verified (via DBConnection).")

        # 2. สร้าง Admin User และ Migration
        create_admin_user_if_not_exists()
        
        logger.info("🎉 SRO WebApp started successfully!")
    except Exception as e:
        logger.error(f"❌ Startup Error: {e}")
        raise e

# --- Register API Routers ---
app.include_router(auth_router, prefix="/api")
app.include_router(projects_router, prefix="/api")
app.include_router(source_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(upload_router, prefix="/api")
app.include_router(process_router, prefix="/api")
app.include_router(permissions_router, prefix="/api")
app.include_router(admin_router, prefix="/api")

# --- Research Chat Plugin Router ---
try:
    from backend.plugins.research.chat_api import router as research_chat_router
    app.include_router(research_chat_router)
    logger.info("✅ Research chat plugin router included at /api/research/chat")
    print("🔥🔥🔥 [DEBUG] Research chat router included successfully! 🔥🔥🔥")
except ImportError as e:
    logger.warning(f"⚠️ Could not import research chat router: {e}")
    print(f"🔥 [DEBUG] Failed to import research chat router: {e}")

# --- Research Insights Plugin Router ---
try:
    from backend.plugins.research.insights_api import router as research_insights_router
    app.include_router(research_insights_router)
    logger.info("✅ Research insights plugin router included at /api/research")
except ImportError as e:
    logger.warning(f"⚠️ Could not import research insights router: {e}")

# --- Legacy Dashboard Routes ---
try:
    from .dashboard_api import get_dashboard_metrics, get_mindmap_data, serve_mindmap
    app.add_api_route("/api/metrics", get_dashboard_metrics, methods=["GET"])
    app.add_api_route("/api/mindmap", get_mindmap_data, methods=["GET"])
    app.add_api_route("/mindmap", serve_mindmap, methods=["GET"])
    logger.info("✅ Legacy dashboard routes included.")
except ImportError:
    logger.warning("⚠️ Could not import legacy dashboard_api. Skipping.")

# --- Mount Static Files (LAST) ---
# ทำหน้าที่เป็น fallback สำหรับ frontend
if os.path.exists("frontend"):
    app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
    logger.info("📂 Frontend static file server mounted at '/'")
else:
    logger.error("❌ 'frontend' directory not found!")

if __name__ == "__main__":
    uvicorn.run("backend.api_server:app", host="0.0.0.0", port=8000, reload=True)
