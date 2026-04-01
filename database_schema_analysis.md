# Database Schema Analysis - SRO Research System

## 1. Data Tables & Fields

### Core Infrastructure Tables

| Table Name | Field Name | Type | Description |
|------------|------------|------|-------------|
| **core_tiers** | id | INTEGER PRIMARY KEY | Tier ID |
| | tier_name | TEXT UNIQUE | Tier name (e.g., 'basic', 'premium') |
| | max_projects | INTEGER | Maximum projects allowed |
| | daily_token_limit | INTEGER | Daily API token limit |
| | features_json | TEXT | Features available in JSON format |
| | created_at | DATETIME | Creation timestamp |

| **core_organizations** | id | INTEGER PRIMARY KEY | Organization ID |
| | org_name | TEXT UNIQUE | Organization name |
| | tier_id | INTEGER | Foreign key to core_tiers |
| | org_api_key | TEXT UNIQUE | Organization API key |
| | created_at | DATETIME | Creation timestamp |

| **core_users** | id | INTEGER PRIMARY KEY | User ID |
| | org_id | INTEGER | Foreign key to core_organizations |
| | username | TEXT UNIQUE | Username |
| | full_name | TEXT | Full name |
| | email | TEXT UNIQUE | Email address |
| | password_hash | TEXT | Hashed password |
| | role | TEXT | User role ('researcher', 'teacher') |
| | status | TEXT | Account status ('active', 'inactive') |
| | created_at | DATETIME | Creation timestamp |
| | updated_at | DATETIME | Last update timestamp |

| **core_user_profiles** | id | INTEGER PRIMARY KEY | Profile ID |
| | user_id | INTEGER UNIQUE | Foreign key to core_users |
| | profile_type | TEXT | Profile type ('researcher', 'teacher', 'expert') |
| | expertise_tags | TEXT | JSON list of expertise areas |
| | preferences_json | TEXT | User preferences in JSON |
| | created_at | DATETIME | Creation timestamp |

### Project Management Tables

| Table Name | Field Name | Type | Description |
|------------|------------|------|-------------|
| **core_projects** | id | INTEGER PRIMARY KEY | Project ID |
| | user_id | INTEGER | Foreign key to core_users |
| | org_id | INTEGER | Foreign key to core_organizations |
| | project_name | TEXT | Project name |
| | objective | TEXT | Project objective |
| | settings_json | TEXT | Project settings in JSON |
| | status | TEXT | Project status ('active', 'completed') |
| | created_at | DATETIME | Creation timestamp |

| **sources** | id | INTEGER PRIMARY KEY | Source ID |
| | user_id | INTEGER | Foreign key to core_users |
| | project_id | INTEGER | Foreign key to core_projects |
| | plugin_id | INTEGER | Plugin ID |
| | file_hash | TEXT | File hash for deduplication |
| | filename | TEXT | Original filename |
| | file_path | TEXT | File path on disk |
| | category | TEXT | File category ('research_paper', 'teacher_vpa') |
| | metadata_json | TEXT | Metadata in JSON format |
| | total_chunks | INTEGER | Total number of chunks |
| | processed_chunks | INTEGER | Number of processed chunks |
| | status | TEXT | Processing status ('pending', 'completed') |
| | error_msg | TEXT | Error message if failed |
| | last_processed_at | DATETIME | Last processing timestamp |
| | created_at | DATETIME | Creation timestamp |

### Content & Chunk Tables

| Table Name | Field Name | Type | Description |
|------------|------------|------|-------------|
| **res_chunks** | id | INTEGER PRIMARY KEY | Chunk ID |
| | source_id | INTEGER | Foreign key to sources |
| | chunk_index | INTEGER | Chunk order index |
| | chunk_text | TEXT | Chunk content text |
| | char_count | INTEGER | Character count |
| | status | TEXT | Processing status |
| | retry_count | INTEGER | Number of retries |
| | worker_id | TEXT | Worker identifier |
| | error_log | TEXT | Error log |
| | created_at | DATETIME | Creation timestamp |

| **res_papers** | id | INTEGER PRIMARY KEY | Paper ID |
| | source_id | INTEGER | Foreign key to sources |
| | file_hash | TEXT UNIQUE | Unique file hash |
| | title | TEXT | Paper title |
| | authors | TEXT | Authors (JSON array) |
| | publication_year | INTEGER | Publication year |
| | journal_name | TEXT | Journal name |
| | doi | TEXT | Digital Object Identifier |
| | volume | TEXT | Journal volume |
| | issue | TEXT | Journal issue |
| | pages | TEXT | Page numbers |
| | citation_count | INTEGER | Citation count |
| | journal_impact_factor | REAL | Journal impact factor |
| | abstract | TEXT | Paper abstract |
| | keywords | TEXT | Keywords (JSON array) |
| | methodology | TEXT | Research methodology |
| | findings | TEXT | Research findings |
| | conclusions | TEXT | Research conclusions |
| | status | TEXT | Processing status |
| | processing_log | TEXT | Processing log |

### Knowledge Graph & SRO Tables

| Table Name | Field Name | Type | Description |
|------------|------------|------|-------------|
| **core_entities** | id | INTEGER PRIMARY KEY | Entity ID |
| | project_id | INTEGER | Foreign key to core_projects |
| | standard_name | TEXT UNIQUE | Standard entity name |
| | category | TEXT | Entity category |
| | entity_metadata | TEXT | Entity metadata |
| | status | TEXT | Entity status |
| | merged_into_id | INTEGER | ID of merged entity |
| | embedding | BLOB | Vector embedding |
| | created_at | DATETIME | Creation timestamp |

| **knowledge_graph** | id | INTEGER PRIMARY KEY | Knowledge graph ID |
| | project_id | INTEGER | Foreign key to core_projects |
| | source_id | INTEGER | Foreign key to sources |
| | chunk_id | INTEGER | Foreign key to res_chunks |
| | subject_entity_id | INTEGER | Foreign key to core_entities |
| | object_entity_id | INTEGER | Foreign key to core_entities |
| | relation | TEXT | Relationship type |
| | causal_direction | TEXT | Causal direction |
| | impact_intensity | TEXT | Impact intensity |
| | confidence_score | REAL | Confidence score |
| | raw_evidence | TEXT | Raw evidence text |
| | page_num | INTEGER | Page number |
| | created_at | DATETIME | Creation timestamp |

| **res_experimental_context** | id | INTEGER PRIMARY KEY | Experimental context ID |
| | source_id | INTEGER | Foreign key to sources |
| | kg_id | INTEGER | Foreign key to knowledge_graph |
| | treatment_entity_id | INTEGER | Treatment entity ID |
| | sample_size | INTEGER | Sample size (n) |
| | p_value | REAL | P-value |
| | statistical_method | TEXT | Statistical method |
| | reproducibility_score | REAL | Reproducibility score |
| | control_condition | TEXT | Control condition |
| | treatment_intensity | TEXT | Treatment intensity |
| | experimental_design | TEXT | Experimental design |

### Chat System Tables

| Table Name | Field Name | Type | Description |
|------------|------------|------|-------------|
| **chat_threads** | id | INTEGER PRIMARY KEY | Thread ID |
| | title | TEXT | Thread title |
| | created_at | DATETIME | Creation timestamp |

| **chat_messages** | id | INTEGER PRIMARY KEY | Message ID |
| | thread_id | INTEGER | Foreign key to chat_threads |
| | role | TEXT | Message role ('user', 'assistant') |
| | content | TEXT | Message content |
| | references_json | TEXT | References in JSON |
| | created_at | DATETIME | Creation timestamp |

## 2. Current Relationships

### Primary Relationships
- **Users → Organizations** (Many-to-One): core_users.org_id → core_organizations.id
- **Organizations → Tiers** (Many-to-One): core_organizations.tier_id → core_tiers.id
- **Users → Projects** (One-to-Many): core_projects.user_id → core_users.id
- **Projects → Sources** (One-to-Many): sources.project_id → core_projects.id
- **Sources → Chunks** (One-to-Many): res_chunks.source_id → sources.id
- **Sources → Papers** (One-to-One): res_papers.source_id → sources.id

### Knowledge Graph Relationships
- **Entities → Knowledge Graph** (Many-to-Many): 
  - knowledge_graph.subject_entity_id → core_entities.id
  - knowledge_graph.object_entity_id → core_entities.id
- **Chunks → Knowledge Graph** (One-to-Many): knowledge_graph.chunk_id → res_chunks.id
- **Knowledge Graph → Experimental Context** (One-to-Many): res_experimental_context.kg_id → knowledge_graph.id

### Chat System Relationships
- **Threads → Messages** (One-to-Many): chat_messages.thread_id → chat_threads.id
- **Sources → Threads** (Many-to-Many): chat_thread_sources connects sources and threads

## 3. SRO Storage Logic

### Current SRO Storage Format
The system uses **structured relational tables** for SRO (Subject-Relation-Object) storage:

1. **Subject/Object Storage**: `core_entities` table stores normalized entities
2. **Relationship Storage**: `knowledge_graph` table stores SRO triples
3. **Evidence Linking**: `res_experimental_context` stores experimental metadata
4. **Content Linking**: `res_chunks` provides raw text evidence

### SRO Data Flow
```
Raw Documents → res_chunks → core_entities → knowledge_graph → res_experimental_context
     ↓              ↓              ↓              ↓                    ↓
   Text Content  Text Chunks  Normalized     SRO Triples        Experimental
                               Entities    (Subject-Relation-Object)   Metadata
```

### Metadata Storage
- **Entity Metadata**: JSON in `core_entities.entity_metadata`
- **Experimental Metadata**: Structured fields in `res_experimental_context`
- **Processing Metadata**: JSON in `sources.metadata_json`

## 4. Gap Analysis for Knowledge Graph

### Current Strengths
✅ **Structured SRO Storage**: Well-designed knowledge_graph table with subject/object entities
✅ **Entity Normalization**: core_entities table with standardization
✅ **Evidence Linking**: Direct links to chunks and sources
✅ **Experimental Context**: Rich metadata for scientific data
✅ **Vector Support**: Embedding fields for semantic similarity

### Missing Elements for Cross-Project Graph

| Missing Element | Purpose | Current Status | Recommended Solution |
|-----------------|---------|----------------|---------------------|
| **Node_Type Classification** | Distinguish entity types across projects | Limited to `category` field | Add `node_type` enum in core_entities |
| **Global_Taxonomy_Tag** | Cross-project entity matching | No global tagging system | Add `global_taxonomy_tags` JSON field |
| **Semantic_Vector_Link** | Cross-project similarity matching | Local embeddings only | Add `global_embedding` field |
| **Project_Boundary_Marker** | Track cross-project relationships | No boundary tracking | Add `source_project_id` in knowledge_graph |
| **Relationship_Weight** | Quantify relationship strength | Only confidence_score | Add `relationship_weight` field |
| **Temporal_Dimension** | Track time-based relationships | No temporal data | Add `temporal_validity` field |
| **Graph_Cluster_ID** | Group related entities | No clustering | Add `cluster_id` field |

### Recommended Schema Additions

```sql
-- Enhanced core_entities
ALTER TABLE core_entities ADD COLUMN node_type TEXT;
ALTER TABLE core_entities ADD COLUMN global_taxonomy_tags TEXT;
ALTER TABLE core_entities ADD COLUMN global_embedding BLOB;
ALTER TABLE core_entities ADD COLUMN cluster_id INTEGER;

-- Enhanced knowledge_graph
ALTER TABLE knowledge_graph ADD COLUMN source_project_id INTEGER;
ALTER TABLE knowledge_graph ADD COLUMN relationship_weight REAL;
ALTER TABLE knowledge_graph ADD COLUMN temporal_validity TEXT;
ALTER TABLE knowledge_graph ADD COLUMN cross_project_flag BOOLEAN DEFAULT FALSE;

-- New cross_project_links table
CREATE TABLE cross_project_links (
    id INTEGER PRIMARY KEY,
    source_entity_id INTEGER,
    target_entity_id INTEGER,
    source_project_id INTEGER,
    target_project_id INTEGER,
    similarity_score REAL,
    link_type TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### Implementation Priority
1. **High Priority**: Node_Type, Global_Taxonomy_Tag, Semantic_Vector_Link
2. **Medium Priority**: Cross-Project Links, Relationship_Weight
3. **Low Priority**: Temporal_Dimension, Graph_Cluster_ID

This analysis provides the foundation for implementing a robust cross-project knowledge graph system.
