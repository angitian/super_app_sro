import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import uvicorn
import logging

# Configure root logger first
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger("SRO_WebApp")

load_dotenv()

# Import Routers
from backend.api.auth import router as auth_router
from backend.api.sources import router as source_router
from backend.api.chat import router as chat_router
from backend.api.upload import router as upload_router
from backend.api.process import router as process_router
from backend.api.projects import router as projects_router

logger = logging.getLogger("SRO_WebApp")
app = FastAPI(title="SRO Super App API")

# CORS and Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Static Files ---
# Static files: serve JS source files and assets for modular frontend
frontend_src_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "src"))
os.makedirs(frontend_src_dir, exist_ok=True)
app.mount("/src", StaticFiles(directory=frontend_src_dir), name="static_src")

# Mount public assets (images, fonts, mindmap.html, etc.)
frontend_public_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "public"))
app.mount("/static", StaticFiles(directory=frontend_public_dir), name="public_assets")

# Main Vite index.html
frontend_root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))

# Include Routers
app.include_router(auth_router)
app.include_router(source_router)
app.include_router(chat_router)
app.include_router(upload_router)
app.include_router(process_router)
app.include_router(projects_router)

# Legacy Dashboard logic (re-imported or kept for now)
from backend.dashboard_api import get_dashboard_metrics, get_mindmap_data, serve_dashboard, serve_mindmap

app.add_api_route("/api/metrics", get_dashboard_metrics, methods=["GET"])
app.add_api_route("/api/mindmap", get_mindmap_data, methods=["GET"])
app.add_api_route("/mindmap", serve_mindmap, methods=["GET"])

# Root route: serve new Vite index.html
from fastapi.responses import FileResponse
@app.get("/")
async def serve_vite_app():
    vite_index = os.path.join(frontend_root_dir, "index.html")
    if os.path.exists(vite_index):
        return FileResponse(vite_index)
    return {"status": "error", "message": "index.html not found"}

if __name__ == "__main__":
    logger.info("🚀 SRO WebApp Server starting at http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
