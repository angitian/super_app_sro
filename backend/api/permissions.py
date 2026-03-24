from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
import logging

from backend.core.database.connection import db_manager

router = APIRouter(prefix="/permissions", tags=["Permissions"])
logger = logging.getLogger("PermissionsAPI")

class PluginPermission(BaseModel):
    plugin_key: str
    plugin_name: str
    is_active: bool = True

class UserPermissionRequest(BaseModel):
    user_id: int
    plugin_permissions: List[PluginPermission]

class UserPermissionResponse(BaseModel):
    user_id: int
    permissions: List[PluginPermission]

class PluginInfo(BaseModel):
    id: int
    plugin_key: str
    plugin_name: str
    is_active: bool

@router.get("/plugins", response_model=List[PluginInfo])
async def get_available_plugins():
    """Get all available plugins in the system."""
    try:
        with db_manager.get_connection() as conn:
            plugins = conn.execute(
                "SELECT id, plugin_key, plugin_name, is_active FROM core_plugins WHERE is_active = 1"
            ).fetchall()
            
            return [PluginInfo(**dict(plugin)) for plugin in plugins]
    except Exception as e:
        logger.error(f"Error fetching plugins: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch plugins")

@router.get("/user/{user_id}", response_model=List[PluginPermission])
async def get_user_permissions(user_id: int):
    """Get plugin permissions for a specific user."""
    try:
        with db_manager.get_connection() as conn:
            # Get user's permissions
            permissions = conn.execute("""
                SELECT p.plugin_key, p.plugin_name, p.is_active
                FROM core_plugins p
                INNER JOIN core_permissions perm ON p.id = perm.plugin_id
                WHERE perm.user_id = ? AND p.is_active = 1
            """, (user_id,)).fetchall()
            
            return [PluginPermission(**dict(perm)) for perm in permissions]
    except Exception as e:
        logger.error(f"Error fetching user permissions: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch user permissions")

@router.post("/user/{user_id}", response_model=UserPermissionResponse)
async def set_user_permissions(user_id: int, request: UserPermissionRequest):
    """Set plugin permissions for a specific user."""
    try:
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Delete existing permissions for this user
            cursor.execute("DELETE FROM core_permissions WHERE user_id = ?", (user_id,))
            
            # Insert new permissions
            for plugin_perm in request.plugin_permissions:
                # Get plugin ID
                plugin = cursor.execute(
                    "SELECT id FROM core_plugins WHERE plugin_key = ?",
                    (plugin_perm.plugin_key,)
                ).fetchone()
                
                if not plugin:
                    logger.warning(f"Plugin {plugin_perm.plugin_key} not found, skipping")
                    continue
                
                # Insert permission
                cursor.execute("""
                    INSERT INTO core_permissions (user_id, plugin_id, access_level)
                    VALUES (?, ?, 'allowed')
                """, (user_id, plugin['id']))
            
            conn.commit()
            
            # Return updated permissions
            updated_permissions = await get_user_permissions(user_id)
            
            return UserPermissionResponse(
                user_id=user_id,
                permissions=updated_permissions
            )
    except Exception as e:
        logger.error(f"Error setting user permissions: {e}")
        raise HTTPException(status_code=500, detail="Failed to set user permissions")

@router.delete("/user/{user_id}/plugin/{plugin_key}")
async def remove_user_plugin_permission(user_id: int, plugin_key: str):
    """Remove specific plugin permission from user."""
    try:
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get plugin ID
            plugin = cursor.execute(
                "SELECT id FROM core_plugins WHERE plugin_key = ?",
                (plugin_key,)
            ).fetchone()
            
            if not plugin:
                raise HTTPException(status_code=404, detail="Plugin not found")
            
            # Delete permission
            cursor.execute("""
                DELETE FROM core_permissions 
                WHERE user_id = ? AND plugin_id = ?
            """, (user_id, plugin['id']))
            
            conn.commit()
            
            return {"message": f"Permission for {plugin_key} removed from user {user_id}"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error removing user permission: {e}")
        raise HTTPException(status_code=500, detail="Failed to remove user permission")

def has_plugin_permission(user_id: int, plugin_key: str) -> bool:
    """Check if user has permission to access a specific plugin."""
    try:
        with db_manager.get_connection() as conn:
            permission = conn.execute("""
                SELECT COUNT(*) as count
                FROM core_permissions perm
                INNER JOIN core_plugins p ON perm.plugin_id = p.id
                WHERE perm.user_id = ? AND p.plugin_key = ? AND p.is_active = 1
            """, (user_id, plugin_key)).fetchone()
            
            return permission['count'] > 0
    except Exception as e:
        logger.error(f"Error checking plugin permission: {e}")
        return False
