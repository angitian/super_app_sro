from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import logging
import hashlib
import secrets

from backend.core.database.connection import db_manager

router = APIRouter(prefix="/auth", tags=["Authentication"])
logger = logging.getLogger("AuthAPI")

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

class LoginRequest(BaseModel):
    username: str
    password: str # Regular user password (not master key)

class UserInfo(BaseModel):
    id: int
    username: str
    full_name: Optional[str] = None
    role: str
    status: str
    org_id: Optional[int] = None

class SignupRequest(BaseModel):
    username: str
    password: str  # Regular user password (will be hashed)
    full_name: str
    email: Optional[str] = None
    role: Optional[str] = "researcher"

class LoginResponse(BaseModel):
    status: str
    user: UserInfo
    token: str

@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest):
    """
    Handles user login by verifying username and password against hashed password.
    """
    logger.info(f"Login attempt for user: {req.username}")
    
    # 1. Find the user in the database
    try:
        with db_manager.get_connection() as conn:
            try:
                user_row = conn.execute(
                    "SELECT id, username, full_name, role, status, org_id, password_hash FROM core_users WHERE username = ?",
                    (req.username,)
                ).fetchone()
            except Exception as db_error:
                logger.error(f"Database access error during login for user '{req.username}': {db_error}", exc_info=True)
                raise HTTPException(status_code=500, detail="Database access error. Please check server configuration.") from db_error

        if not user_row:
            logger.warning(f"Login failed: User '{req.username}' not found.")
            raise HTTPException(status_code=401, detail="Invalid username or password")

        # Convert sqlite3.Row to a dictionary
        user_dict = dict(user_row)
        stored_hash = user_dict.get('password_hash')
        
        if not stored_hash:
            logger.warning(f"Login failed: User '{req.username}' has no password hash set.")
            raise HTTPException(status_code=401, detail="Invalid username or password")

        # 2. Verify the password
        if not verify_password(req.password, stored_hash):
            logger.warning(f"Login failed for user '{req.username}': Invalid password.")
            raise HTTPException(status_code=401, detail="Invalid username or password")

        # 3. Remove password hash from response
        del user_dict['password_hash']
        
        return LoginResponse(
            status="success",
            user=UserInfo(**user_dict),
            token="mock_token_for_beta"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"An unexpected error occurred during login for user '{req.username}': {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="An internal server error occurred.")
@router.post("/signup", response_model=LoginResponse)
async def signup(req: SignupRequest):
    """
    Handles user signup with proper password hashing.
    """
    logger.info(f"Signup attempt for user: {req.username}")

    # 1. Hash the password
    password_hash = get_password_hash(req.password)

    # 2. Add user to DB
    try:
        with db_manager.get_connection() as conn:
            # Check if user exists
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM core_users WHERE username = ?", (req.username,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail="Username already exists.")

            existing_email = cursor.execute("SELECT id FROM core_users WHERE email = ?", (req.email,)).fetchone()
            if existing_email and req.email:
                raise HTTPException(status_code=400, detail="Email already exists.")

            # Insert new user with hashed password
            cursor.execute(
                "INSERT INTO core_users (username, full_name, email, role, status, password_hash) VALUES (?, ?, ?, ?, ?, ?)",
                (req.username, req.full_name, req.email, req.role or 'researcher', 'active', password_hash)
            )
            user_id = cursor.lastrowid
            conn.commit()

            user_row = cursor.execute(
                "SELECT id, username, full_name, role, status, org_id FROM core_users WHERE id = ?",
                (user_id,)
            ).fetchone()
            
            user_dict = dict(user_row)
            
            return LoginResponse(
                status="success",
                user=UserInfo(**user_dict),
                token="mock_token_for_beta"
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Signup error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error during signup.")

# Note: The /profile endpoint can be added back here if needed.
