from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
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


# ============================================================
# Admin Dashboard - SRO Analytics
# ============================================================

class OverviewStats(BaseModel):
    total_sros: int
    total_papers: int
    total_experiments: int
    avg_confidence: float
    avg_p_value: float
    avg_sample_size: float

class SROItem(BaseModel):
    id: int
    relation: str
    causal_direction: Optional[str] = None
    impact_intensity: Optional[str] = None
    confidence_score: Optional[float] = None
    project_id: Optional[int] = None
    page_num: Optional[int] = None
    subject: Optional[str] = None
    object: Optional[str] = None
    created_at: str

class SROListResponse(BaseModel):
    sros: List[SROItem]
    total: int
    page: int
    page_size: int

class ExperimentItem(BaseModel):
    id: int
    p_value: Optional[float] = None
    sample_size: Optional[int] = None
    statistical_method: Optional[str] = None
    reproducibility_score: Optional[float] = None
    treatment_intensity: Optional[str] = None
    source_id: Optional[int] = None
    kg_id: Optional[int] = None

class ExperimentListResponse(BaseModel):
    experiments: List[ExperimentItem]
    total: int
    page: int
    page_size: int

class PaperItem(BaseModel):
    id: int
    title: Optional[str] = None
    authors: Optional[str] = None
    journal_name: Optional[str] = None
    publication_year: Optional[int] = None
    citation_count: Optional[int] = None
    status: str
    source_id: int
    created_at: str

class PaperListResponse(BaseModel):
    papers: List[PaperItem]
    total: int
    page: int
    page_size: int

class DistributionBin(BaseModel):
    label: str
    count: int
    percentage: float

class DistributionResponse(BaseModel):
    distribution: List[DistributionBin]
    total: int

@router.get("/stats/overview", response_model=OverviewStats)
async def get_overview_stats(user_id: int):
    """Get overview statistics for admin dashboard."""
    if not verify_admin_permission(user_id):
        raise HTTPException(status_code=403, detail="Admin access required")

    try:
        with db_manager.get_connection() as conn:
            # Total SROs
            total_sros = conn.execute("SELECT COUNT(*) as count FROM knowledge_graph").fetchone()['count']

            # Total papers (use sources table as fallback if res_papers is empty)
            total_papers_res = conn.execute("SELECT COUNT(*) as count FROM res_papers").fetchone()['count']
            total_papers_sources = conn.execute("SELECT COUNT(*) as count FROM sources").fetchone()['count']
            total_papers = total_papers_res if total_papers_res > 0 else total_papers_sources

            # Total experiments
            total_experiments = conn.execute("SELECT COUNT(*) as count FROM res_experimental_context").fetchone()['count']

            # Average confidence
            avg_confidence_result = conn.execute("SELECT AVG(confidence_score) as avg FROM knowledge_graph WHERE confidence_score IS NOT NULL").fetchone()
            avg_confidence = avg_confidence_result['avg'] if avg_confidence_result['avg'] else 0.0

            # Average p-value
            avg_p_value_result = conn.execute("SELECT AVG(p_value) as avg FROM res_experimental_context WHERE p_value IS NOT NULL").fetchone()
            avg_p_value = avg_p_value_result['avg'] if avg_p_value_result['avg'] else 0.0

            # Average sample size
            avg_sample_size_result = conn.execute("SELECT AVG(sample_size) as avg FROM res_experimental_context WHERE sample_size IS NOT NULL").fetchone()
            avg_sample_size = avg_sample_size_result['avg'] if avg_sample_size_result['avg'] else 0.0

            return OverviewStats(
                total_sros=total_sros,
                total_papers=total_papers,
                total_experiments=total_experiments,
                avg_confidence=round(avg_confidence, 3),
                avg_p_value=round(avg_p_value, 4),
                avg_sample_size=round(avg_sample_size, 1)
            )
    except Exception as e:
        logger.error(f"Error fetching overview stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch overview stats")

@router.get("/stats/sros", response_model=SROListResponse)
async def get_sros(
    user_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    min_confidence: Optional[float] = Query(None, ge=0, le=1),
    sort_by: str = Query("created_at", pattern="^(created_at|confidence_score)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$")
):
    """Get paginated SRO data with filters."""
    if not verify_admin_permission(user_id):
        raise HTTPException(status_code=403, detail="Admin access required")

    try:
        with db_manager.get_connection() as conn:
            # Check if knowledge_graph table exists
            table_check = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='knowledge_graph'").fetchone()
            if not table_check:
                logger.warning("knowledge_graph table does not exist")
                return SROListResponse(sros=[], total=0, page=page, page_size=page_size)

            # Build WHERE clause
            where_conditions = []
            params = []

            if min_confidence is not None:
                where_conditions.append("confidence_score >= ?")
                params.append(min_confidence)

            where_clause = " WHERE " + " AND ".join(where_conditions) if where_conditions else ""

            # Get total count
            count_query = f"SELECT COUNT(*) as count FROM knowledge_graph{where_clause}"
            total = conn.execute(count_query, params).fetchone()['count']
            logger.info(f"SRO total count: {total}")

            # Get paginated data
            offset = (page - 1) * page_size
            order_clause = f" ORDER BY {sort_by} {sort_order.upper()}"
            limit_clause = f" LIMIT {page_size} OFFSET {offset}"

            query = f"""
                SELECT kg.id, kg.relation, kg.causal_direction, kg.impact_intensity, kg.confidence_score,
                       kg.project_id, kg.page_num, se.standard_name as subject, oe.standard_name as object, kg.created_at as created_at
                FROM knowledge_graph kg
                LEFT JOIN core_entities se ON kg.subject_entity_id = se.id
                LEFT JOIN core_entities oe ON kg.object_entity_id = oe.id
                {where_clause}
                {order_clause}
                {limit_clause}
            """
            rows = conn.execute(query, params).fetchall()
            logger.info(f"Fetched {len(rows)} SRO rows")

            sros = []
            for row in rows:
                sro_dict = dict(row)
                if sro_dict['created_at']:
                    sro_dict['created_at'] = str(sro_dict['created_at'])
                sros.append(SROItem(**sro_dict))

            return SROListResponse(sros=sros, total=total, page=page, page_size=page_size)
    except Exception as e:
        logger.error(f"Error fetching SROs: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch SROs")

@router.get("/stats/experiments", response_model=ExperimentListResponse)
async def get_experiments(
    user_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    max_p_value: Optional[float] = Query(None, ge=0, le=1)
):
    """Get experimental data with filters."""
    if not verify_admin_permission(user_id):
        raise HTTPException(status_code=403, detail="Admin access required")

    try:
        with db_manager.get_connection() as conn:
            # Build WHERE clause
            where_conditions = []
            params = []

            if max_p_value is not None:
                where_conditions.append("p_value <= ?")
                params.append(max_p_value)

            where_clause = " WHERE " + " AND ".join(where_conditions) if where_conditions else ""

            # Get total count
            count_query = f"SELECT COUNT(*) as count FROM res_experimental_context{where_clause}"
            total = conn.execute(count_query, params).fetchone()['count']

            # Get paginated data
            offset = (page - 1) * page_size
            query = f"""
                SELECT id, p_value, sample_size, statistical_method, reproducibility_score,
                       treatment_intensity, source_id, kg_id
                FROM res_experimental_context
                {where_clause}
                ORDER BY id DESC
                LIMIT {page_size} OFFSET {offset}
            """
            rows = conn.execute(query, params).fetchall()

            experiments = [ExperimentItem(**dict(row)) for row in rows]

            return ExperimentListResponse(experiments=experiments, total=total, page=page, page_size=page_size)
    except Exception as e:
        logger.error(f"Error fetching experiments: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch experiments")

@router.get("/stats/papers", response_model=PaperListResponse)
async def get_papers(
    user_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    status_filter: Optional[str] = Query(None)
):
    """Get paper metadata with filters."""
    if not verify_admin_permission(user_id):
        raise HTTPException(status_code=403, detail="Admin access required")

    try:
        with db_manager.get_connection() as conn:
            # Check if res_papers has data, otherwise use sources
            res_papers_count = conn.execute("SELECT COUNT(*) as count FROM res_papers").fetchone()['count']

            if res_papers_count > 0:
                # Use res_papers table
                where_conditions = []
                params = []

                if status_filter:
                    where_conditions.append("status = ?")
                    params.append(status_filter)

                where_clause = " WHERE " + " AND ".join(where_conditions) if where_conditions else ""

                count_query = f"SELECT COUNT(*) as count FROM res_papers{where_clause}"
                total = conn.execute(count_query, params).fetchone()['count']

                offset = (page - 1) * page_size
                query = f"""
                    SELECT id, title, authors, journal_name, publication_year, citation_count,
                           status, source_id, created_at
                    FROM res_papers
                    {where_clause}
                    ORDER BY created_at DESC
                    LIMIT {page_size} OFFSET {offset}
                """
                rows = conn.execute(query, params).fetchall()

                papers = []
                for row in rows:
                    paper_dict = dict(row)
                    if paper_dict['created_at']:
                        paper_dict['created_at'] = str(paper_dict['created_at'])
                    papers.append(PaperItem(**paper_dict))
            else:
                # Use sources table as fallback
                where_conditions = []
                params = []

                if status_filter:
                    where_conditions.append("status = ?")
                    params.append(status_filter)

                where_clause = " WHERE " + " AND ".join(where_conditions) if where_conditions else ""

                count_query = f"SELECT COUNT(*) as count FROM sources{where_clause}"
                total = conn.execute(count_query, params).fetchone()['count']

                offset = (page - 1) * page_size
                query = f"""
                    SELECT id, filename as title, NULL as authors, NULL as journal_name,
                           NULL as publication_year, NULL as citation_count,
                           status, id as source_id, created_at
                    FROM sources
                    {where_clause}
                    ORDER BY created_at DESC
                    LIMIT {page_size} OFFSET {offset}
                """
                rows = conn.execute(query, params).fetchall()

                papers = []
                for row in rows:
                    paper_dict = dict(row)
                    if paper_dict['created_at']:
                        paper_dict['created_at'] = str(paper_dict['created_at'])
                    # Set default status if null
                    if not paper_dict['status']:
                        paper_dict['status'] = 'uploaded'
                    papers.append(PaperItem(**paper_dict))

            return PaperListResponse(papers=papers, total=total, page=page, page_size=page_size)
    except Exception as e:
        logger.error(f"Error fetching papers: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch papers")

@router.get("/stats/confidence-distribution", response_model=DistributionResponse)
async def get_confidence_distribution(user_id: int):
    """Get confidence score distribution histogram."""
    if not verify_admin_permission(user_id):
        raise HTTPException(status_code=403, detail="Admin access required")

    try:
        with db_manager.get_connection() as conn:
            # Define bins: 0-0.2, 0.2-0.4, 0.4-0.6, 0.6-0.8, 0.8-1.0
            bins = [
                (0, 0.2, "0.0-0.2"),
                (0.2, 0.4, "0.2-0.4"),
                (0.4, 0.6, "0.4-0.6"),
                (0.6, 0.8, "0.6-0.8"),
                (0.8, 1.0, "0.8-1.0")
            ]

            total = conn.execute("SELECT COUNT(*) as count FROM knowledge_graph WHERE confidence_score IS NOT NULL").fetchone()['count']
            distribution = []

            for min_val, max_val, label in bins:
                count = conn.execute(
                    "SELECT COUNT(*) as count FROM knowledge_graph WHERE confidence_score >= ? AND confidence_score < ?",
                    (min_val, max_val)
                ).fetchone()['count']
                percentage = (count / total * 100) if total > 0 else 0
                distribution.append(DistributionBin(label=label, count=count, percentage=round(percentage, 1)))

            return DistributionResponse(distribution=distribution, total=total)
    except Exception as e:
        logger.error(f"Error fetching confidence distribution: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch confidence distribution")

@router.get("/stats/p-value-distribution", response_model=DistributionResponse)
async def get_p_value_distribution(user_id: int):
    """Get p-value distribution histogram."""
    if not verify_admin_permission(user_id):
        raise HTTPException(status_code=403, detail="Admin access required")

    try:
        with db_manager.get_connection() as conn:
            # Define bins: <0.01, 0.01-0.05, 0.05-0.1, >0.1
            bins = [
                (0, 0.01, "<0.01"),
                (0.01, 0.05, "0.01-0.05"),
                (0.05, 0.1, "0.05-0.1"),
                (0.1, 999, ">0.1")
            ]

            total = conn.execute("SELECT COUNT(*) as count FROM res_experimental_context WHERE p_value IS NOT NULL").fetchone()['count']
            distribution = []

            for min_val, max_val, label in bins:
                if label == ">0.1":
                    count = conn.execute(
                        "SELECT COUNT(*) as count FROM res_experimental_context WHERE p_value >= ?",
                        (min_val,)
                    ).fetchone()['count']
                else:
                    count = conn.execute(
                        "SELECT COUNT(*) as count FROM res_experimental_context WHERE p_value >= ? AND p_value < ?",
                        (min_val, max_val)
                    ).fetchone()['count']
                percentage = (count / total * 100) if total > 0 else 0
                distribution.append(DistributionBin(label=label, count=count, percentage=round(percentage, 1)))

            return DistributionResponse(distribution=distribution, total=total)
    except Exception as e:
        logger.error(f"Error fetching p-value distribution: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch p-value distribution")
