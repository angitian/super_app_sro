import os
import uvicorn
import logging
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from passlib.context import CryptContext

# --- Correct Relative Imports ---
# ใช้จุด (.) เพื่ออ้างอิงไฟล์ใน Package เดียวกัน ป้องกัน ModuleNotFoundError
from backend.database import engine
from backend.models import Base
from backend.api.auth import router as auth_router
from backend.api.sources import router as source_router
from backend.api.chat import router as chat_router
from backend.api.upload import router as upload_router
from backend.api.process import router as process_router
from backend.api.projects import router as projects_router
from backend.core.database.connection import DBConnection

# --- Configuration & Logging ---
load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("SRO_WebApp")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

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
    """สร้าง User admin อัตโนมัติถ้ายังไม่มีในระบบ (ต้องเรียกหลังจากสร้างตารางแล้ว)"""
    db = DBConnection()
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            # ตรวจสอบว่ามีตาราง users หรือยังก่อน Query
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
            if not cursor.fetchone():
                logger.warning("⚠️ Table 'users' does not exist yet. Skipping admin creation.")
                return

            cursor.execute("SELECT id FROM users WHERE username = 'admin'")
            admin_user = cursor.fetchone()

            if not admin_user:
                hashed_password = pwd_context.hash("admin123")
                cursor.execute(
                    "INSERT INTO users (username, hashed_password, full_name, role, status) VALUES (?, ?, ?, ?, ?)",
                    ('admin', hashed_password, 'Administrator', 'admin', 'active')
                )
                conn.commit()
                logger.info("✅ สร้าง User admin (admin/admin123) สำเร็จ")
            else:
                logger.info("ℹ️ User admin มีอยู่แล้วในระบบ")
    except Exception as e:
        logger.error(f"❌ เกิดข้อผิดพลาดในการสร้าง User admin: {e}")

# --- Startup Event ---
@app.on_event("startup")
async def startup_event():
    logger.info("🚀 Starting SRO WebApp Services...")
    try:
        # 1. สร้างตารางทั้งหมดที่ประกาศไว้ใน models.py (รวมถึงตาราง users)
        Base.metadata.create_all(bind=engine)
        logger.info("✅ Database Migration: Tables initialized.")

        # 2. สร้าง Admin User
        create_admin_user_if_not_exists()
    except Exception as e:
        logger.error(f"❌ Startup Error: {e}")

# --- Register API Routers ---
app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(projects_router, prefix="/api", tags=["Projects"])
app.include_router(source_router, prefix="/api", tags=["Sources"])
app.include_router(chat_router, prefix="/api", tags=["Chat"])
app.include_router(upload_router, prefix="/api", tags=["Upload"])
app.include_router(process_router, prefix="/api", tags=["Process"])

# --- Legacy Dashboard Routes ---
try:
    from .dashboard_api import get_dashboard_metrics, get_mindmap_data, serve_dashboard, serve_mindmap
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
