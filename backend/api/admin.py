from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import logging

from backend.core.database.connection import db_manager
from backend.api.auth import get_password_hash

router = APIRouter(prefix="/admin", tags=["Admin"])
logger = logging.getLogger("AdminAPI")

class UserCreateRequest(BaseModel):
    username: str
    password: str
    full_name: str
    email: Optional[str] = None
    role: str = "researcher"
    plugin_permissions: List[str] = []  # List of plugin_keys

class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    status: Optional[str] = None
    plugin_permissions: Optional[List[str]] = None

class UserInfo(BaseModel):
    id: int
    username: str
    full_name: Optional[str] = None
    email: Optional[str] = None
    role: str
    status: str
    created_at: str
    updated_at: str
    permissions: List[str] = []

class UserListResponse(BaseModel):
    users: List[UserInfo]
    total: int

def verify_admin_permission(user_id: int) -> bool:
    """Check if user has admin permissions."""
    try:
        with db_manager.get_connection() as conn:
            user = conn.execute(
                "SELECT role FROM core_users WHERE id = ?",
                (user_id,)
            ).fetchone()
            
            return user and user['role'] == 'admin'
    except Exception as e:
        logger.error(f"Error checking admin permission: {e}")
        return False

@router.get("/users", response_model=UserListResponse)
async def get_all_users(user_id: int):
    """Get all users (admin only)."""
    if not verify_admin_permission(user_id):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        with db_manager.get_connection() as conn:
            users = conn.execute("""
                SELECT u.id, u.username, u.full_name, u.email, u.role, u.status,
                       u.created_at, u.updated_at,
                       GROUP_CONCAT(p.plugin_key) as permissions
                FROM core_users u
                LEFT JOIN core_permissions perm ON u.id = perm.user_id
                LEFT JOIN core_plugins p ON perm.plugin_id = p.id
                GROUP BY u.id
                ORDER BY u.created_at DESC
            """).fetchall()
            
            user_list = []
            for user in users:
                user_dict = dict(user)
                permissions = user_dict['permissions'].split(',') if user_dict['permissions'] else []
                user_dict['permissions'] = [p for p in permissions if p]
                
                # Convert datetime to string
                if user_dict['created_at']:
                    user_dict['created_at'] = str(user_dict['created_at'])
                if user_dict['updated_at']:
                    user_dict['updated_at'] = str(user_dict['updated_at'])
                
                user_list.append(UserInfo(**user_dict))
            
            return UserListResponse(users=user_list, total=len(user_list))
    except Exception as e:
        logger.error(f"Error fetching users: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch users")

@router.post("/users", response_model=UserInfo)
async def create_user(user_id: int, request: UserCreateRequest):
    """Create a new user (admin only)."""
    if not verify_admin_permission(user_id):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if username exists
            existing = cursor.execute("SELECT id FROM core_users WHERE username = ?", (request.username,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail="Username already exists")
            
            # Check if email exists
            if request.email:
                existing_email = cursor.execute("SELECT id FROM core_users WHERE email = ?", (request.email,)).fetchone()
                if existing_email:
                    raise HTTPException(status_code=400, detail="Email already exists")
            
            # Hash password
            password_hash = get_password_hash(request.password)
            
            # Create user
            cursor.execute("""
                INSERT INTO core_users (username, full_name, email, role, status, password_hash)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (request.username, request.full_name, request.email, request.role, 'active', password_hash))
            
            new_user_id = cursor.lastrowid
            
            # Add plugin permissions
            for plugin_key in request.plugin_permissions:
                plugin = cursor.execute("SELECT id FROM core_plugins WHERE plugin_key = ?", (plugin_key,)).fetchone()
                if plugin:
                    cursor.execute("""
                        INSERT INTO core_permissions (user_id, plugin_id, access_level)
                        VALUES (?, ?, 'allowed')
                    """, (new_user_id, plugin['id']))
            
            conn.commit()
            
            # Return created user
            created_user = await get_user_by_id(new_user_id)
            return created_user
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        raise HTTPException(status_code=500, detail="Failed to create user")

@router.put("/users/{target_user_id}", response_model=UserInfo)
async def update_user(user_id: int, target_user_id: int, request: UserUpdateRequest):
    """Update a user (admin only)."""
    if not verify_admin_permission(user_id):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if user exists
            user = cursor.execute("SELECT id FROM core_users WHERE id = ?", (target_user_id,)).fetchone()
            if not user:
                raise HTTPException(status_code=404, detail="User not found")
            
            # Update user fields
            update_fields = []
            update_values = []
            
            if request.full_name is not None:
                update_fields.append("full_name = ?")
                update_values.append(request.full_name)
            
            if request.email is not None:
                # Check if email already exists for another user
                existing_email = cursor.execute(
                    "SELECT id FROM core_users WHERE email = ? AND id != ?",
                    (request.email, target_user_id)
                ).fetchone()
                if existing_email:
                    raise HTTPException(status_code=400, detail="Email already exists")
                update_fields.append("email = ?")
                update_values.append(request.email)
            
            if request.role is not None:
                update_fields.append("role = ?")
                update_values.append(request.role)
            
            if request.status is not None:
                update_fields.append("status = ?")
                update_values.append(request.status)
            
            if update_fields:
                update_fields.append("updated_at = CURRENT_TIMESTAMP")
                update_values.append(target_user_id)
                
                cursor.execute(f"""
                    UPDATE core_users 
                    SET {', '.join(update_fields)}
                    WHERE id = ?
                """, update_values)
            
            # Update permissions if provided
            if request.plugin_permissions is not None:
                # Delete existing permissions
                cursor.execute("DELETE FROM core_permissions WHERE user_id = ?", (target_user_id,))
                
                # Add new permissions
                for plugin_key in request.plugin_permissions:
                    plugin = cursor.execute("SELECT id FROM core_plugins WHERE plugin_key = ?", (plugin_key,)).fetchone()
                    if plugin:
                        cursor.execute("""
                            INSERT INTO core_permissions (user_id, plugin_id, access_level)
                            VALUES (?, ?, 'allowed')
                        """, (target_user_id, plugin['id']))
            
            conn.commit()
            
            # Return updated user
            updated_user = await get_user_by_id(target_user_id)
            return updated_user
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user: {e}")
        raise HTTPException(status_code=500, detail="Failed to update user")

@router.delete("/users/{target_user_id}")
async def delete_user(user_id: int, target_user_id: int):
    """Delete a user (admin only)."""
    if not verify_admin_permission(user_id):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if user_id == target_user_id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    
    try:
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if user exists
            user = cursor.execute("SELECT id FROM core_users WHERE id = ?", (target_user_id,)).fetchone()
            if not user:
                raise HTTPException(status_code=404, detail="User not found")
            
            # Delete user permissions
            cursor.execute("DELETE FROM core_permissions WHERE user_id = ?", (target_user_id,))
            
            # Delete user projects (cascade)
            cursor.execute("DELETE FROM core_projects WHERE user_id = ?", (target_user_id,))
            
            # Delete user
            cursor.execute("DELETE FROM core_users WHERE id = ?", (target_user_id,))
            
            conn.commit()
            
            return {"message": f"User {target_user_id} deleted successfully"}
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting user: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete user")

async def get_user_by_id(user_id: int) -> UserInfo:
    """Helper function to get user by ID."""
    try:
        with db_manager.get_connection() as conn:
            user = conn.execute("""
                SELECT u.id, u.username, u.full_name, u.email, u.role, u.status,
                       u.created_at, u.updated_at,
                       GROUP_CONCAT(p.plugin_key) as permissions
                FROM core_users u
                LEFT JOIN core_permissions perm ON u.id = perm.user_id
                LEFT JOIN core_plugins p ON perm.plugin_id = p.id
                WHERE u.id = ?
                GROUP BY u.id
            """, (user_id,)).fetchone()
            
            if not user:
                raise HTTPException(status_code=404, detail="User not found")
            
            user_dict = dict(user)
            permissions = user_dict['permissions'].split(',') if user_dict['permissions'] else []
            user_dict['permissions'] = [p for p in permissions if p]
            
            # Convert datetime to string
            if user_dict['created_at']:
                user_dict['created_at'] = str(user_dict['created_at'])
            if user_dict['updated_at']:
                user_dict['updated_at'] = str(user_dict['updated_at'])
            
            return UserInfo(**user_dict)
    except Exception as e:
        logger.error(f"Error fetching user by ID: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch user")
