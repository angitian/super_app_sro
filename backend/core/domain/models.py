from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime

# --- 🔑 0. Authentication Models ---

class UserModel(BaseModel):
    id: Optional[int] = None
    username: str
    hashed_password: str
    full_name: Optional[str] = None
    role: str = "defaultuser"
    status: str = "active"

# --- 🏢 1. Infrastructure Models ---

# --- 🏢 1. Infrastructure Models ---

class TierModel(BaseModel):
    id: Optional[int] = None
    tier_name: str # 'Free', 'Pro', 'Enterprise'
    max_projects: int
    daily_token_limit: int
    features_json: Optional[str] = "{}"

class OrganizationModel(BaseModel):
    id: Optional[int] = None
    org_name: str
    tier_id: int
    org_api_key: Optional[str] = None

class UserModel(BaseModel):
    id: Optional[int] = None
    org_id: Optional[int] = None
    tier_id: Optional[int] = None
    username: str
    role: str = "researcher"
    status: str = "active"

# --- 🛡️ 2. Context & Security Models ---

class ProjectModel(BaseModel):
    id: Optional[int] = None
    user_id: Optional[int] = None # ForeignKey ชี้ไปที่ User.id (nullable=True)
    project_name: str
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    status: str = "active"

class ProjectContext(BaseModel):
    """
    Triplet Key Context: ใช้ประทับตราข้อมูลทุกชุดในระบบ
    """
    user_id: int
    project_id: int
    plugin_id: int
    org_id: Optional[int] = None

    def to_dict(items):
        return items

# --- 🧬 3. Knowledge & Research Models (v.5 Core) ---

class SROModel(BaseModel):
    """
    โครงสร้างความรู้ที่มีมิติเหตุและผล (Causal Logic)
    """
    subject: str = Field(..., description="Entity ต้นทาง")
    relation: str = Field(..., description="ความสัมพันธ์")
    object: str = Field(..., description="Entity ปลายทาง")
    
    # Research Intelligence v.5
    causal_direction: str = Field(pattern=r"^[+\-0]|(\+/-)$") # บังคับค่าเฉพาะ +, -, 0
    domain_layer: str = Field(..., description="upstream, mechanism, outcome, economic")
    confidence_score: float = Field(default=1.0, ge=0.0, le=1.0)
    
    # Traceability
    raw_evidence: str = Field(..., description="ข้อความต้นฉบับจาก PDF")
    page_num: Optional[int] = None
    
    # IDs ที่ได้จาก Repository (จะถูกเติมภายหลัง)
    subject_id: Optional[int] = None
    object_id: Optional[int] = None
    source_id: Optional[int] = None

class SynthesisResultModel(BaseModel):
    """
    ผลการวิเคราะห์ระดับสูงข้ามโปรเจกต์
    """
    topic: str
    note: str
    meta_confidence: float
    conflict_type: str # 'direct', 'contextual', 'methodological'
    evidence_kg_ids: List[int] # รายชื่อ ID ของ SRO ที่ใช้เป็นหลักฐาน

# --- 📊 4. Usage & Tracking ---

class UsageLogModel(BaseModel):
    user_id: int
    project_id: int
    plugin_id: int
    action_type: str # 'extraction', 'synthesis', 'llm_call'
    units_used: int
    unit_type: str = "tokens"
    timestamp: datetime = Field(default_factory=datetime.now)
