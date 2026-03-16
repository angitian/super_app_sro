import os
import uvicorn
import logging
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# --- Basic Configuration ---
# Set up logging to provide clear information
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("SRO_WebApp")
# Load environment variables from a .env file
load_dotenv()

# --- Import all API routers from the api directory ---
# This structure keeps the API endpoints organized and modular.
from backend.api.auth import router as auth_router
from backend.api.sources import router as source_router
from backend.api.chat import router as chat_router
from backend.api.upload import router as upload_router
from backend.api.process import router as process_router
from backend.api.projects import router as projects_router

# --- Initialize the FastAPI Application ---
# This is the core application object.
app = FastAPI(
    title="SRO Super App API",
    description="Main API server for the SRO Intelligence Platform.",
    version="1.0.0"
)

# --- Add Middleware ---
# CORS middleware allows the frontend (on a different origin) to communicate with this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this to your frontend's domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- IMPORTANT: Register API Routers FIRST ---
# FastAPI will check these routes in order. API routes must come before the general static file catch-all.
print("Including API routers...")
app.include_router(auth_router)
app.include_router(source_router)
app.include_router(chat_router)
app.include_router(upload_router)
app.include_router(process_router)
app.include_router(projects_router)
print("All API routers included successfully.")


# --- Legacy Dashboard Logic ---
# Keep these if they are still in use.
try:
    from backend.dashboard_api import get_dashboard_metrics, get_mindmap_data, serve_dashboard, serve_mindmap
    app.add_api_route("/api/metrics", get_dashboard_metrics, methods=["GET"])
    app.add_api_route("/api/mindmap", get_mindmap_data, methods=["GET"])
    app.add_api_route("/mindmap", serve_mindmap, methods=["GET"])
    print("Legacy dashboard routes included.")
except ImportError:
    logger.warning("Could not import legacy dashboard_api. Skipping these routes.")


# --- Mount Static Files LAST ---
# This acts as a fallback. If a request does not match any API route,
# FastAPI will try to find a file in the 'frontend' directory.
# 'html=True' automatically serves 'index.html' for the root path ('/').
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
print("Frontend static file server mounted.")


# --- Main entry point for running the server directly ---
if __name__ == "__main__":
    logger.info("🚀 SRO WebApp Server starting... Access at http://localhost:8000")
    # Use reload=True for development to automatically apply code changes.
    uvicorn.run("backend.api_server:app", host="0.0.0.0", port=8000, reload=True, access_log=False)