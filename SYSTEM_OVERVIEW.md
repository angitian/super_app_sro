# SRO Task Orchestrator - System Overview

## Table of Contents
1. [Data Architecture (Schema v.5.2)](#data-architecture-schema-v52)
2. [Layer Responsibilities](#layer-responsibilities)
3. [Type-Safe Bridge](#type-safe-bridge)
4. [Workflow Orchestration](#workflow-orchestration)
5. [User Guide for Developers](#user-guide-for-developers)

---

## Data Architecture (Schema v.5.2)

### Enhanced Database Schema Overview

The SRO system has evolved to support multiple task types with specialized data storage. The architecture maintains backward compatibility while adding new research-specific tables.

#### Core Table Relationships

```
core_users
    ↓ (1:N)
core_projects
    ↓ (1:N)
┌─────────────────────────────────────────────────────────────┐
│                    sources                                  │
│  id | user_id | project_id | file_path | status | metadata │
└─────────────────────────────────────────────────────────────┘
    ↓ (1:N)
┌─────────────────────────────────────────────────────────────┐
│                  res_chunks                                 │
│  id | source_id | chunk_text | status | worker_id          │
└─────────────────────────────────────────────────────────────┘
    ↓ (1:N)
┌─────────────────────────────────────────────────────────────┐
│              Task-Specific Tables                           │
│  ┌─────────────┬──────────────────┬──────────────────────┐ │
│  │ res_papers  │ kru_examinations │ debate_arguments     │ │
│  └─────────────┴──────────────────┴──────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

#### New Research Tables

##### 1. `res_papers` - Research Paper Metadata
```sql
CREATE TABLE res_papers (
    id INTEGER PRIMARY KEY,
    task_id TEXT NOT NULL,
    source_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    title TEXT,
    authors TEXT,              -- JSON array
    abstract TEXT,
    keywords TEXT,             -- JSON array
    methodology TEXT,
    findings TEXT,
    conclusions TEXT,
    publication_year INTEGER,
    journal TEXT,
    doi TEXT,
    paper_type TEXT,           -- 'research_paper', 'review', 'conference', 'thesis'
    quality_score REAL,
    extraction_metadata TEXT,   -- JSON with confidence scores
    created_at DATETIME,
    FOREIGN KEY (source_id) REFERENCES sources(id),
    FOREIGN KEY (project_id) REFERENCES core_projects(id)
);
```

##### 2. `res_experimental_context` - Experimental Research Data
```sql
CREATE TABLE res_experimental_context (
    id INTEGER PRIMARY KEY,
    task_id TEXT NOT NULL,
    source_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    experiment_type TEXT,       -- 'laboratory', 'field_study', 'survey', 'simulation'
    sample_size INTEGER,
    population TEXT,
    methodology TEXT,
    instruments TEXT,           -- JSON array
    variables TEXT,             -- JSON with independent/dependent variables
    hypotheses TEXT,            -- JSON array
    results_summary TEXT,
    statistical_methods TEXT,    -- JSON array
    limitations TEXT,
    ethical_considerations TEXT,
    confidence_level REAL,
    created_at DATETIME,
    FOREIGN KEY (source_id) REFERENCES sources(id),
    FOREIGN KEY (project_id) REFERENCES core_projects(id)
);
```

#### KRU Analysis Tables

##### 3. `kru_examinations` - Examination Metadata
```sql
CREATE TABLE kru_examinations (
    id INTEGER PRIMARY KEY,
    task_id TEXT NOT NULL,
    source_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    exam_title TEXT,
    exam_year INTEGER,
    subject TEXT,
    grade_level TEXT,
    exam_type TEXT,            -- 'midterm', 'final', 'quiz', 'assignment'
    total_questions INTEGER,
    total_points INTEGER,
    duration_minutes INTEGER,
    difficulty_distribution TEXT, -- JSON with easy/medium/hard counts
    created_at DATETIME,
    FOREIGN KEY (source_id) REFERENCES sources(id),
    FOREIGN KEY (project_id) REFERENCES core_projects(id)
);
```

##### 4. `kru_questions` - Individual Questions
```sql
CREATE TABLE kru_questions (
    id INTEGER PRIMARY KEY,
    examination_id INTEGER NOT NULL,
    task_id TEXT NOT NULL,
    source_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    question_number TEXT,
    question_text TEXT,
    question_type TEXT,        -- 'multiple_choice', 'essay', 'short_answer'
    difficulty_level TEXT,      -- 'easy', 'medium', 'hard'
    topic TEXT,
    points INTEGER,
    correct_answer TEXT,
    explanation TEXT,
    learning_objective TEXT,
    cognitive_level TEXT,       -- Bloom's taxonomy levels
    created_at DATETIME,
    FOREIGN KEY (examination_id) REFERENCES kru_examinations(id),
    FOREIGN KEY (source_id) REFERENCES sources(id),
    FOREIGN KEY (project_id) REFERENCES core_projects(id)
);
```

#### Debate Logic Tables

##### 5. `debate_arguments` - Argument Analysis
```sql
CREATE TABLE debate_arguments (
    id INTEGER PRIMARY KEY,
    task_id TEXT NOT NULL,
    source_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    argument_text TEXT,
    claim TEXT,
    evidence TEXT,
    reasoning_type TEXT,       -- 'inductive', 'deductive', 'abductive'
    strength TEXT,             -- 'weak', 'moderate', 'strong'
    position TEXT,             -- 'pro', 'con', 'neutral'
    confidence_score REAL,
    created_at DATETIME,
    FOREIGN KEY (source_id) REFERENCES sources(id),
    FOREIGN KEY (project_id) REFERENCES core_projects(id)
);
```

### Data Flow Architecture

```
File Upload → sources → res_chunks → Task Processing → Specialized Tables
     ↓              ↓           ↓              ↓                    ↓
  PDF Storage   Metadata   Text Chunks   AI Analysis    Structured Results
```

---

## Layer Responsibilities

### 1. Source Layer (`sources` table)
**Purpose**: Raw file management and basic metadata
- **Responsibilities**:
  - Store file paths and basic file information
  - Track processing status (pending, processing, completed, failed)
  - Maintain user-project-source relationships
  - Handle file uploads and storage

**Key Fields**:
```python
{
    "id": int,
    "user_id": int,
    "project_id": int,
    "file_path": str,
    "filename": str,
    "status": str,  # 'pending_extraction', 'completed_extraction', 'failed'
    "total_chunks": int,
    "processed_chunks": int
}
```

### 2. Paper Metadata Layer (`res_papers` table)
**Purpose**: Extracted research paper information
- **Responsibilities**:
  - Store structured paper metadata (title, authors, abstract)
  - Maintain publication information (journal, year, DOI)
  - Track paper quality scores and extraction confidence
  - Link papers to original sources and tasks

**Key Fields**:
```python
{
    "task_id": str,
    "source_id": int,
    "title": str,
    "authors": List[str],
    "abstract": str,
    "keywords": List[str],
    "methodology": str,
    "findings": str,
    "quality_score": float
}
```

### 3. Evidence Layer (`res_chunks` + `knowledge_graph`)
**Purpose**: Atomic evidence units and relationships
- **Responsibilities**:
  - Store text chunks for processing
  - Maintain knowledge graph relationships
  - Track chunk processing status
  - Enable fine-grained evidence retrieval

**Key Fields**:
```python
# res_chunks
{
    "source_id": int,
    "chunk_text": str,
    "status": str,
    "worker_id": str
}

# knowledge_graph
{
    "project_id": int,
    "subject_entity_id": int,
    "object_entity_id": int,
    "relation": str,
    "confidence_score": float
}
```

### 4. Synthesis Layer (`synthesis_results` + Task-specific tables)
**Purpose**: Processed insights and analysis results
- **Responsibilities**:
  - Store synthesis results and insights
  - Maintain task-specific analysis data
  - Track AI-generated recommendations
  - Enable result retrieval and reporting

**Key Fields**:
```python
# synthesis_results
{
    "project_id": int,
    "insight_topic": str,
    "synthesis_note": str,
    "key_findings": Dict,
    "meta_confidence": float
}

# Task-specific (e.g., kru_examinations)
{
    "task_id": str,
    "exam_title": str,
    "subject": str,
    "total_questions": int,
    "difficulty_distribution": Dict
}
```

---

## Type-Safe Bridge

### Pydantic Models (Backend) ↔ TypeScript Interfaces (Frontend)

The system uses a type-safe bridge to ensure data consistency between backend and frontend.

#### Shared Models Location
**Single Source of Truth**: `backend/shared_models/models.py`

#### Key Model Definitions

##### 1. Task Management Models
```python
# backend/shared_models/models.py
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from enum import Enum

class TaskType(str, Enum):
    RESEARCH = "research"
    KRU_ANALYSIS = "kru_analysis"
    DEBATE_LOGIC = "debate_logic"
    EDU_ASSESSMENT = "edu_assessment"

class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TaskRequest(BaseModel):
    task_type: TaskType
    user_id: int
    project_id: int
    priority: TaskPriority = TaskPriority.MEDIUM
    parameters: Optional[Dict[str, Any]] = None

class TaskResponse(BaseModel):
    task_id: str
    task_type: TaskType
    status: TaskStatus
    progress: int
    message: str
    created_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
```

##### 2. Research-Specific Models
```python
class PaperMetadata(BaseModel):
    title: str
    authors: List[str]
    abstract: Optional[str] = None
    keywords: List[str] = []
    methodology: Optional[str] = None
    findings: Optional[str] = None
    publication_year: Optional[int] = None
    journal: Optional[str] = None
    doi: Optional[str] = None
    paper_type: str = "research_paper"
    quality_score: Optional[float] = None

class ExperimentalContext(BaseModel):
    experiment_type: str
    sample_size: Optional[int] = None
    population: Optional[str] = None
    methodology: Optional[str] = None
    instruments: List[str] = []
    variables: Dict[str, List[str]] = {}
    hypotheses: List[str] = []
    confidence_level: Optional[float] = None
```

#### TypeScript Interface Generation

**Generated File**: `frontend/src/types/shared.ts`

```typescript
// Auto-generated from backend/shared_models/models.py
export enum TaskType {
  RESEARCH = "research",
  KRU_ANALYSIS = "kru_analysis",
  DEBATE_LOGIC = "debate_logic",
  EDU_ASSESSMENT = "edu_assessment"
}

export enum TaskPriority {
  LOW = "low",
  MEDIUM = "medium",
  HIGH = "high",
  URGENT = "urgent"
}

export enum TaskStatus {
  PENDING = "pending",
  RUNNING = "running",
  COMPLETED = "completed",
  FAILED = "failed",
  CANCELLED = "cancelled"
}

export interface TaskRequest {
  task_type: TaskType;
  user_id: number;
  project_id: number;
  priority?: TaskPriority;
  parameters?: Record<string, any>;
}

export interface TaskResponse {
  task_id: string;
  task_type: TaskType;
  status: TaskStatus;
  progress: number;
  message: string;
  created_at: string;
  started_at?: string;
  completed_at?: string;
  result?: Record<string, any>;
  error?: string;
}
```

#### Type Generation Process

1. **Backend Definition**: Models defined in `backend/shared_models/models.py`
2. **Generation Script**: `backend/shared_models/generate_types.py` converts Pydantic to TypeScript
3. **Frontend Import**: TypeScript interfaces imported in frontend components
4. **API Validation**: FastAPI automatically validates requests/responses against Pydantic models

#### Usage Example

**Backend API Endpoint**:
```python
@router.post("/submit", response_model=TaskResponse)
async def submit_task(request: TaskRequest):
    # FastAPI validates request against TaskRequest model
    result = await orchestrator.submit_task(request)
    # Response automatically validated against TaskResponse model
    return result
```

**Frontend Component**:
```typescript
// Type-safe API call
const submitTask = async (request: TaskRequest): Promise<TaskResponse> => {
  const response = await API.post('/api/tasks/submit', request);
  return response; // TypeScript ensures correct structure
};
```

---

## Workflow Orchestration

### Main Dispatcher Flow (main.py)

```
User Input → main.py → Task Orchestrator → Task Manager → Specific Handler → Database
     ↓              ↓              ↓              ↓                ↓            ↓
  CLI Args    Initialize    Route Task    Background      Execute     Store Results
             Handlers       by Type      Processing      Business     in Tables
```

#### Detailed Flow Analysis

##### 1. Entry Point (`main.py`)
```python
async def main():
    # 1. Parse command line arguments
    args = parse_arguments()
    
    # 2. Initialize task handlers
    await initialize_task_handlers()
    
    # 3. Route to appropriate function
    if args.status:
        await check_task_status(args.status)
    elif args.list_tasks:
        await list_user_tasks(args.list_tasks)
    else:
        await submit_and_execute_task(args)
```

##### 2. Task Handler Initialization
```python
async def initialize_task_handlers():
    # Start orchestrator and monitoring
    await orchestrator_instance.start()
    
    # Register handlers for each task type
    orchestrator_instance.register_handler(TaskType.RESEARCH, ResearchTaskHandler)
    orchestrator_instance.register_handler(TaskType.KRU_ANALYSIS, KRUAnalysisTaskHandler)
    orchestrator_instance.register_handler(TaskType.DEBATE_LOGIC, DebateLogicTaskHandler)
```

##### 3. Task Submission Flow
```python
async def submit_and_execute_task(args):
    # 1. Create task request
    request = TaskRequest(
        task_type=args.task_type,
        user_id=args.user_id,
        project_id=args.project_id,
        priority=args.priority
    )
    
    # 2. Submit to orchestrator
    response = await orchestrator_instance.submit_task(request)
    
    # 3. Optionally wait for completion
    if args.wait:
        await wait_for_completion(response.task_id)
```

#### Task Routing Logic

##### 1. Task Orchestrator (`core/task_orchestrator.py`)
```python
class TaskOrchestrator:
    async def submit_task(self, request: TaskRequest) -> TaskResponse:
        # 1. Validate request
        self._validate_request(request)
        
        # 2. Get appropriate handler
        handler_class = self.handlers.get(request.task_type)
        if not handler_class:
            raise ValueError(f"No handler for task type: {request.task_type}")
        
        # 3. Submit to task manager for background processing
        task_id = await self.task_manager.submit_task(request, handler_class)
        
        # 4. Return response
        return TaskResponse(
            task_id=task_id,
            task_type=request.task_type,
            status=TaskStatus.PENDING,
            progress=0,
            message="Task submitted successfully"
        )
```

##### 2. Task Manager (`core/task_manager.py`)
```python
class TaskManager:
    async def submit_task(self, request: TaskRequest, handler_class) -> str:
        # 1. Generate task ID
        task_id = str(uuid.uuid4())
        
        # 2. Create task queue item
        task_item = TaskQueueItem(
            task_id=task_id,
            request=request,
            priority=request.priority
        )
        
        # 3. Add to priority queue
        await self.task_queue.put(task_item)
        
        # 4. Store in database
        await self._create_task_record(task_id, request)
        
        return task_id
```

##### 3. Background Task Execution
```python
async def _process_tasks(self):
    while True:
        # 1. Get next task from queue
        task_item = await self.task_queue.get()
        
        # 2. Check concurrency limit
        if len(self.running_tasks) >= self.max_concurrent_tasks:
            await self.task_queue.put(task_item)  # Put back
            await asyncio.sleep(1)
            continue
        
        # 3. Execute task in background
        task = asyncio.create_task(self._execute_task(task_item))
        self.running_tasks[task_item.task_id] = task
```

#### Task-Specific Routing

##### 1. SRO Research Task Flow
```
Research Request → ResearchTaskHandler → Paper Extraction → Entity Extraction → Knowledge Graph → Synthesis
        ↓                ↓                    ↓                ↓              ↓            ↓
   TaskRequest   Extract Metadata   Extract Entities   Build Graph   Generate   Store in
                     ↓                    ↓                ↓           Insights   res_papers
              Store in              Store in          Store in     Generate
           res_papers          core_entities    knowledge_graph   Report
```

##### 2. KRU Analysis Task Flow
```
KRU Request → KRUAnalysisTaskHandler → Question Extraction → Difficulty Analysis → Scoring Insights
      ↓                ↓                      ↓                  ↓              ↓
 TaskRequest   Extract Exam Metadata   Analyze Questions   Analyze Patterns   Store in
                     ↓                        ↓                ↓              kru_tables
              Store in               Store in            Store in         Generate
           kru_examinations        kru_questions     kru_patterns       Report
```

##### 3. Debate Logic Task Flow
```
Debate Request → DebateLogicTaskHandler → Argument Extraction → Fallacy Detection → Reasoning Analysis
       ↓                ↓                      ↓                  ↓              ↓
  TaskRequest   Extract Arguments      Detect Fallacies   Analyze Patterns   Store in
                     ↓                        ↓                ↓              debate_tables
              Store in               Store in            Store in         Generate
           debate_arguments       debate_fallacies   debate_patterns     Report
```

#### Error Handling and Monitoring

##### 1. Task Status Tracking
```python
# Every task status change is tracked
await self.update_task_status(task_id, TaskStatus.RUNNING, "Starting task execution")
await self.update_progress(task_id, 50, "Processing intermediate step")
await self.update_task_status(task_id, TaskStatus.COMPLETED, "Task completed successfully")
```

##### 2. Monitoring Integration
```python
# All task events are logged to monitoring system
monitoring_system.log_task_event(task_id, 'started', 'Task execution began', task_type)
monitoring_system.log_task_event(task_id, 'progress', f'{progress}% complete', task_type)
monitoring_system.log_task_event(task_id, 'completed', 'Task finished', task_type)
```

---

## User Guide for Developers

### 1. Adding New Tables (The Sync Process)

#### Step 1: Define Database Schema
```python
# backend/core/database/research_schema.py
class NewFeatureSchema:
    CREATE_NEW_FEATURE_TABLE = """
    CREATE TABLE IF NOT EXISTS new_feature_table (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        source_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        feature_data TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (source_id) REFERENCES sources(id),
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""
    
    @classmethod
    def get_new_feature_tables(cls):
        return [cls.CREATE_NEW_FEATURE_TABLE]
```

#### Step 2: Create Migration Script
```python
# backend/migrations/003_create_new_feature_tables.py
def run_migration(db_path: str = "data/super_app.db"):
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        from backend.core.database.new_feature_schema import NewFeatureSchema
        
        # Create tables
        for table_sql in NewFeatureSchema.get_new_feature_tables():
            cursor.execute(table_sql)
        
        conn.commit()
        logger.info("✅ New feature tables created successfully")
        return True
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        return False
```

#### Step 3: Update Persistence Service
```python
# backend/core/database/persistence_service.py
async def store_new_feature_data(self, task_id: str, user_id: int, 
                                project_id: int, source_id: int, 
                                feature_data: Dict[str, Any]) -> int:
    if not self.validate_source_project_access(user_id, project_id, source_id):
        raise ValueError("Invalid source/project access")
    
    try:
        with self.db_manager.get_connection(user_id=user_id) as conn:
            cursor = conn.execute("""
                INSERT INTO new_feature_table (
                    task_id, source_id, project_id, user_id, feature_data
                ) VALUES (?, ?, ?, ?, ?)
            """, (task_id, source_id, project_id, user_id, 
                  json.dumps(feature_data)))
            
            return cursor.lastrowid
    except Exception as e:
        logger.error(f"Error storing new feature data: {e}")
        raise
```

#### Step 4: Add Pydantic Models
```python
# backend/shared_models/models.py
class NewFeatureData(BaseModel):
    feature_name: str
    feature_value: str
    metadata: Optional[Dict[str, Any]] = None

class NewFeatureRequest(BaseModel):
    # Add any request-specific fields
    pass
```

#### Step 5: Generate TypeScript Types
```bash
cd backend
python shared_models/generate_types.py
```

#### Step 6: Update Frontend
```typescript
// frontend/src/types/shared.ts (auto-generated)
export interface NewFeatureData {
  feature_name: string;
  feature_value: string;
  metadata?: Record<string, any>;
}
```

#### Step 7: Run Migration
```bash
cd backend
python migrations/003_create_new_feature_tables.py
```

### 2. Running Extractor for Metadata (res_papers)

#### Step 1: Prepare Documents
```bash
# Ensure documents are uploaded and processed
python backend/main.py --task-type research --user_id 1 --project_id 1 --wait
```

#### Step 2: Check Processing Status
```python
# Verify sources are processed
from backend.core.database.validation import database_validator

sources = database_validator.get_project_sources(user_id=1, project_id=1, status='completed_extraction')
print(f"Found {len(sources)} processed sources")
```

#### Step 3: Manual Metadata Extraction (if needed)
```python
# backend/scripts/extract_metadata.py
import asyncio
from backend.core.database.persistence_service import persistence_service
from backend.tasks.research_service import ResearchTaskHandler

async def extract_metadata_for_project(user_id: int, project_id: int):
    handler = ResearchTaskHandler(db_manager, "manual_task")
    
    # Get processed sources
    sources = database_validator.get_project_sources(user_id, project_id, 'completed_extraction')
    
    for source in sources:
        # Extract paper metadata
        paper_data = await handler._extract_paper_metadata(source)
        if paper_data:
            await persistence_service.store_research_paper(
                "manual_task", user_id, project_id, source['id'], paper_data
            )
            print(f"Stored metadata for source {source['id']}")
        
        # Extract experimental context
        context_data = await handler._extract_experimental_context(source)
        if context_data:
            await persistence_service.store_experimental_context(
                "manual_task", user_id, project_id, source['id'], context_data
            )
            print(f"Stored experimental context for source {source['id']}")

# Run extraction
asyncio.run(extract_metadata_for_project(1, 1))
```

#### Step 4: Verify Results
```python
# Check stored metadata
from backend.core.database.persistence_service import persistence_service

papers = persistence_service.get_research_data(1, 1, 'res_papers')
contexts = persistence_service.get_research_data(1, 1, 'res_experimental_context')

print(f"Found {len(papers)} papers and {len(contexts)} experimental contexts")
```

#### Step 5: Monitor Extraction Quality
```python
# Check extraction statistics
stats = database_validator.get_project_statistics(1, 1)
print(f"Project statistics: {stats}")

# Audit data integrity
audit = database_validator.audit_data_integrity(1, 1)
if not audit['data_consistency']:
    print(f"Data integrity issues: {audit['issues']}")
```

### 3. Development Best Practices

#### Database Changes
1. **Always create migration scripts** for schema changes
2. **Test migrations on development database** first
3. **Backup production database** before running migrations
4. **Validate foreign key relationships** after changes

#### Type Safety
1. **Update Pydantic models** before changing database schema
2. **Regenerate TypeScript types** after model changes
3. **Test API validation** with malformed data
4. **Use type hints** throughout the codebase

#### Task Development
1. **Inherit from BaseTaskHandler** for new task types
2. **Implement proper progress updates** with descriptive messages
3. **Store results in database** using persistence service
4. **Handle errors gracefully** and log appropriately

#### Testing
1. **Test database validation** with invalid parameters
2. **Verify source/project isolation** for multi-user scenarios
3. **Test task cancellation** and cleanup
4. **Monitor performance** with large datasets

---

## Quick Reference

### File Locations
```
Backend:
├── backend/shared_models/models.py          # Pydantic models (Single Source of Truth)
├── backend/core/database/schema.py          # Core database schema
├── backend/core/database/research_schema.py # Research-specific tables
├── backend/core/database/persistence_service.py # Data storage service
├── backend/core/database/validation.py      # Database validation utilities
├── backend/core/task_orchestrator.py       # Task routing and management
├── backend/core/task_manager.py            # Background task processing
├── backend/tasks/research_service.py       # Research task handler
├── backend/tasks/kru_analysis_service.py   # KRU analysis handler
├── backend/tasks/debate_logic_service.py   # Debate logic handler
└── backend/migrations/                     # Database migration scripts

Frontend:
├── frontend/src/types/shared.ts            # Generated TypeScript types
├── frontend/src/pages/tasks.js             # Task management UI
└── frontend/src/main.js                    # Frontend routing

Generated:
├── reports/                                # Task-generated reports
├── logs/                                   # System and task logs
└── data/super_app.db                       # SQLite database
```

### Common Commands
```bash
# Run task
python backend/main.py --task-type research --user_id 1 --project_id 1

# Check task status
python backend/main.py --status <task_id>

# List user tasks
python backend/main.py --list-tasks 1

# Run migration
python backend/migrations/002_create_research_tables.py

# Generate TypeScript types
cd backend && python shared_models/generate_types.py

# Start frontend (if applicable)
cd frontend && python -m http.server 8000
```

### API Endpoints
```
POST /api/tasks/submit              # Submit new task
GET  /api/tasks/status/{task_id}    # Get task status
POST /api/tasks/cancel/{task_id}    # Cancel task
GET  /api/tasks/list/{user_id}      # List user tasks
GET  /api/tasks/types               # Get available task types
GET  /api/tasks/stats/{user_id}     # Get task statistics
```

---

*This document serves as the primary reference for the SRO Task Orchestrator system architecture and development guidelines.*
