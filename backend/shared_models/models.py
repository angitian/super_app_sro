# Backend Shared Models for Type-Safe Bridge v.5.2
# Pydantic Models ที่ตรงกับตารางใน ResearchSchema 100%

from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

# --- Task Types for Scalable Architecture ---

class TaskType(str, Enum):
    """Supported task types for the orchestrator"""
    RESEARCH = "research"
    KRU_ANALYSIS = "kru_analysis"
    DEBATE_LOGIC = "debate_logic"
    EDU_ASSESSMENT = "edu_assessment"

class TaskStatus(str, Enum):
    """Task execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TaskPriority(str, Enum):
    """Task priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

# --- Task Request and Response Models ---

class TaskRequest(BaseModel):
    """Request model for task submission"""
    task_type: TaskType
    user_id: int
    project_id: int
    parameters: Dict[str, Any] = {}
    priority: TaskPriority = TaskPriority.MEDIUM
    metadata: Optional[Dict[str, Any]] = None

class TaskResponse(BaseModel):
    """Response model for task operations"""
    task_id: str
    status: TaskStatus
    message: str
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    progress: Optional[int] = 0  # 0-100
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class TaskListResponse(BaseModel):
    """Response model for task listing"""
    status: str = "success"
    data: List[TaskResponse]

# --- Core Models ตาม ResearchSchema v.5.2 ---

class PaperMetadata(BaseModel):
    """ตรงกับตาราง res_papers"""
    id: int
    source_id: int
    file_hash: str
    title: Optional[str] = None
    authors: Optional[str] = None          # ✅ ป้องกัน undefined
    publication_year: Optional[int] = None
    journal_name: Optional[str] = None
    doi: Optional[str] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None
    citation_count: Optional[int] = None
    journal_impact_factor: Optional[float] = None
    abstract: Optional[str] = None         # เพิ่ม: บทคัดย่อ
    keywords: Optional[str] = None         # เพิ่ม: คำค้นหา (JSON array)
    methodology: Optional[str] = None      # เพิ่ม: วิธีการทดลอง
    findings: Optional[str] = None         # เพิ่ม: ผลการวิจัย
    conclusions: Optional[str] = None      # เพิ่ม: สรุปผลการวิจัย
    status: str = "pending"
    processing_log: Optional[str] = None

class ExperimentalContext(BaseModel):
    """ตรงกับตาราง res_experimental_context"""
    id: int
    source_id: Optional[int] = None
    kg_id: Optional[int] = None
    treatment_entity_id: Optional[int] = None
    sample_size: Optional[int] = None
    p_value: Optional[float] = None        # ✅ ป้องกัน undefined
    statistical_method: Optional[str] = None
    reproducibility_score: Optional[float] = None
    control_condition: Optional[str] = None
    treatment_intensity: Optional[str] = None
    experimental_design: Optional[str] = None

class SroData(BaseModel):
    """ตรงกับตาราง knowledge_graph"""
    id: int
    project_id: int
    source_id: Optional[int] = None
    chunk_id: Optional[int] = None
    subject_entity_id: int
    object_entity_id: int
    relation: Optional[str] = None
    causal_direction: Optional[str] = None
    impact_intensity: Optional[str] = None
    confidence_score: Optional[float] = None
    raw_evidence: Optional[str] = None
    page_num: Optional[int] = None
    created_at: Optional[datetime] = None

class SourceData(BaseModel):
    """ตรงกับตาราง sources"""
    id: int
    user_id: int
    project_id: int
    plugin_id: int = 1
    file_hash: Optional[str] = None
    filename: Optional[str] = None
    file_path: Optional[str] = None
    category: Optional[str] = None
    metadata_json: Optional[str] = None
    total_chunks: int = 0
    processed_chunks: int = 0
    status: str = "pending"
    error_msg: Optional[str] = None
    last_processed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

class ProjectData(BaseModel):
    """ตรงกับตาราง core_projects"""
    id: int
    user_id: int
    org_id: Optional[int] = None
    project_name: str
    objective: Optional[str] = None
    settings_json: Optional[str] = None
    status: str = "active"
    created_at: Optional[datetime] = None
    document_count: Optional[int] = 0  # Add document count field

class UserData(BaseModel):
    """ตรงกับตาราง core_users"""
    id: int
    org_id: Optional[int] = None
    username: str
    full_name: Optional[str] = None
    email: Optional[str] = None
    role: str = "researcher"
    status: str = "active"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class ChatMessage(BaseModel):
    """ตรงกับตาราง chat_messages"""
    id: int
    thread_id: int
    role: str  # 'user' or 'assistant'
    content: str
    references_json: Optional[str] = None
    created_at: Optional[datetime] = None

class ChatThread(BaseModel):
    """ตรงกับตาราง chat_threads"""
    id: int
    project_id: int
    title: Optional[str] = None
    selected_source_ids: Optional[str] = None  # JSON list of source IDs
    created_at: Optional[datetime] = None

# --- Response Models สำหรับ API ---

class PaperListResponse(BaseModel):
    status: str = "success"
    data: List[PaperMetadata]

class SourceListResponse(BaseModel):
    status: str = "success"
    data: List[SourceData]

class ProjectListResponse(BaseModel):
    status: str = "success"
    data: List[ProjectData]

class UserResponse(BaseModel):
    status: str = "success"
    data: UserData

class ChatThreadResponse(BaseModel):
    status: str = "success"
    data: List[ChatThread]

class ChatMessageResponse(BaseModel):
    status: str = "success"
    data: List[ChatMessage]

# --- Extended Models with Relations ---

class SourceWithPaper(BaseModel):
    """Source data พร้อม Paper metadata"""
    id: int
    user_id: int
    project_id: int
    plugin_id: int = 1
    file_hash: Optional[str] = None
    filename: Optional[str] = None
    file_path: Optional[str] = None
    category: Optional[str] = None
    metadata_json: Optional[str] = None
    total_chunks: int = 0
    processed_chunks: int = 0
    status: str = "pending"
    error_msg: Optional[str] = None
    last_processed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    # Relations
    project_name: Optional[str] = None
    ai_title: Optional[str] = None          # จาก res_papers.title
    ai_authors: Optional[str] = None        # จาก res_papers.authors
    ai_year: Optional[int] = None           # จาก res_papers.publication_year
    ai_summary: Optional[str] = None        # จาก res_papers.abstract

class SourceWithPaperResponse(BaseModel):
    status: str = "success"
    data: List[SourceWithPaper]

class ProjectTree(BaseModel):
    """Project พร้อม Sources ทั้งหมด"""
    id: int
    user_id: int
    org_id: Optional[int] = None
    project_name: str
    objective: Optional[str] = None
    settings_json: Optional[str] = None
    status: str = "active"
    created_at: Optional[datetime] = None
    sources: List[SourceWithPaper] = []

class ProjectTreeResponse(BaseModel):
    status: str = "success"
    data: List[ProjectTree]
