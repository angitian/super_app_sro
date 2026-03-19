import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import logging

from backend.core.database.connection import db_manager

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
logger = logging.getLogger("AuthAPI")

class LoginRequest(BaseModel):
    username: str
    password: str # This corresponds to the SRO_MASTER_KEY

class UserInfo(BaseModel):
    id: int
    username: str
    role: str
    org_id: Optional[int] = None

class LoginResponse(BaseModel):
    status: str
    user: UserInfo
    token: str

@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest):
    """
    Handles user login by verifying username and matching the provided password
    against the system's SRO_MASTER_KEY.
    """
    logger.info(f"Login attempt for user: {req.username}")
    
    # 1. Get the correct Master Key from environment variables
    correct_master_key = os.getenv("SRO_MASTER_KEY")
    if not correct_master_key:
        logger.error("SRO_MASTER_KEY is not set in the environment.")
        raise HTTPException(status_code=500, detail="Server configuration error.")

    # 2. Check if the provided password matches the Master Key
    if req.password != correct_master_key:
        logger.warning(f"Login failed for user '{req.username}': Invalid password (Master Key).")
        raise HTTPException(status_code=401, detail="Invalid username or password")

    # 3. If password is correct, find the user in the database
    try:
        with db_manager.get_connection() as conn:
            try:
                user_row = conn.execute(
                    "SELECT id, username, role, org_id FROM core_users WHERE username = ?",
                    (req.username,)
                ).fetchone()
            except Exception as db_error:
                logger.error(f"Database access error during login for user '{req.username}': {db_error}", exc_info=True)
                raise HTTPException(status_code=500, detail="Database access error. Please check server configuration.") from db_error

        if not user_row:
            logger.warning(f"Login failed: User '{req.username}' not found after successful password auth.")
            raise HTTPException(status_code=401, detail="Invalid username or password.")

        # Convert sqlite3.Row to a dictionary
        user_dict = dict(user_row)

        logger.info(f"Login successful for user: {user_dict['username']}")
        
        return LoginResponse(
            status="success",
            user=UserInfo(**user_dict),
            token="mock_token_for_beta"
        )
        
    except Exception as e:
        logger.error(f"An unexpected error occurred during login for user '{req.username}': {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="An internal server error occurred.")

# Note: The /profile endpoint can be added back here if needed.
