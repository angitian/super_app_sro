from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
import logging
from backend.core.database.connection import db_manager

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
logger = logging.getLogger("AuthAPI")

class LoginRequest(BaseModel):
    username: str
    password: str  # In this app, this might correspond to the Master Key or a user password

class UserProfile(BaseModel):
    username: str
    role: str
    org_id: Optional[int] = None

@router.post("/login")
async def login(req: LoginRequest):
    """
    Simple login mockup for Beta. 
    In production, this would verify against core_users and handle JWT.
    """
    try:
        # Check if user exists in master_vault
        with db_manager.get_connection() as conn:
            user = conn.execute(
                "SELECT id, username, role, org_id FROM core_users WHERE username = ?", 
                (req.username,)
            ).fetchone()
            
            if not user:
                # For Beta, auto-create user if not exists (Optional)
                # For now, we'll assume the user exists or return 401
                raise HTTPException(status_code=401, detail="Invalid username or password")
            
            return {
                "status": "success",
                "user": user,
                "token": "mock_token_for_beta"
            }
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/profile")
async def get_profile(user_id: int):
    with db_manager.get_connection() as conn:
        profile = conn.execute(
            "SELECT * FROM core_user_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        return {"status": "success", "data": profile}
