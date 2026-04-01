# backend/core/database/schema.py

class CoreSchema:
    """
    Research Intelligence OS v.5.6 - Industrial Grade Edition
    - รองรับระบบ Resume (Status & Retry)
    - รองรับ Dashboard (Total vs Processed Chunks)
    - รองรับ AI Debate Logs (Reviewer 1-5)
    - รองรับ User Profiles (ครู vs นักวิจัย)
    """

    # --- 1. Governance & Infrastructure ---
    
    CREATE_TIERS_TABLE = """
    CREATE TABLE IF NOT EXISTS core_tiers (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        tier_name TEXT UNIQUE NOT NULL, 
        max_projects INTEGER DEFAULT 3, 
        daily_token_limit INTEGER DEFAULT 50000, 
        features_json TEXT, 
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );"""

    CREATE_ORGANIZATIONS_TABLE = """
    CREATE TABLE IF NOT EXISTS core_organizations (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        org_name TEXT UNIQUE NOT NULL, 
        tier_id INTEGER, 
        org_api_key TEXT UNIQUE, 
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
        FOREIGN KEY (tier_id) REFERENCES core_tiers(id)
    );"""

    CREATE_USERS_TABLE = """
    CREATE TABLE IF NOT EXISTS core_users (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        org_id INTEGER, 
        username TEXT UNIQUE NOT NULL, 
        full_name TEXT, 
        email TEXT UNIQUE, 
        password_hash TEXT,
        role TEXT DEFAULT 'researcher', 
        status TEXT DEFAULT 'active', 
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (org_id) REFERENCES core_organizations(id)
    );"""

    # ✅ เพิ่ม: แยกโปรไฟล์เพื่อเก็บ Context (ครู/นักวิจัย)
    CREATE_USER_PROFILES_TABLE = """
    CREATE TABLE IF NOT EXISTS core_user_profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE NOT NULL,
        profile_type TEXT, -- 'researcher', 'teacher', 'expert'
        expertise_tags TEXT, -- JSON list
        preferences_json TEXT, -- เก็บค่า Journal Target หรือบริบทโรงเรียน
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES core_users(id)
    );"""

    CREATE_PLUGINS_TABLE = """
    CREATE TABLE IF NOT EXISTS core_plugins (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        plugin_key TEXT UNIQUE NOT NULL, 
        plugin_name TEXT, 
        is_active INTEGER DEFAULT 1, 
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );"""

    CREATE_PROJECTS_TABLE = """
    CREATE TABLE IF NOT EXISTS core_projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        user_id INTEGER NOT NULL, 
        org_id INTEGER, 
        project_name TEXT NOT NULL, 
        objective TEXT, 
        settings_json TEXT, 
        status TEXT DEFAULT 'active', 
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
        FOREIGN KEY (user_id) REFERENCES core_users(id)
    );"""

    CREATE_PERMISSIONS_TABLE = """
    CREATE TABLE IF NOT EXISTS core_permissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        user_id INTEGER NOT NULL, 
        project_id INTEGER NOT NULL, 
        plugin_id INTEGER NOT NULL, 
        access_level TEXT DEFAULT 'owner', 
        FOREIGN KEY (user_id) REFERENCES core_users(id), 
        FOREIGN KEY (project_id) REFERENCES core_projects(id), 
        FOREIGN KEY (plugin_id) REFERENCES core_plugins(id)
    );"""

    # --- 2. Source & Progress Tracking (สำหรับ Dashboard & Resume) ---

    CREATE_SOURCES_TABLE = """
    CREATE TABLE IF NOT EXISTS sources (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        plugin_id INTEGER DEFAULT 1,
        file_hash TEXT,
        filename TEXT,
        file_path TEXT,                -- ✅ เพิ่ม: ที่อยู่ไฟล์จริงบน Disk
        category TEXT,                 -- ✅ เพิ่ม: ประเภทไฟล์ (research_paper, teacher_vpa)
        metadata_json TEXT,
        total_chunks INTEGER DEFAULT 0,
        processed_chunks INTEGER DEFAULT 0,
        status TEXT DEFAULT 'pending',
        error_msg TEXT,
        last_processed_at DATETIME,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""

    CREATE_RES_CHUNKS_TABLE = """
    CREATE TABLE IF NOT EXISTS res_chunks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id INTEGER NOT NULL,
        chunk_index INTEGER,
        chunk_text TEXT, 
        char_count INTEGER,
        status TEXT DEFAULT 'pending', 
        retry_count INTEGER DEFAULT 0, 
        worker_id TEXT,
        error_log TEXT,                
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (source_id) REFERENCES sources(id)
    );"""

    # --- 3. Atomic Knowledge & Vector Storage ---

    CREATE_ENTITIES_TABLE = """
    CREATE TABLE IF NOT EXISTS core_entities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER DEFAULT 1, 
        standard_name TEXT UNIQUE, 
        category TEXT, 
        entity_metadata TEXT, 
        status TEXT DEFAULT 'pending', 
        merged_into_id INTEGER, 
        embedding BLOB,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );"""

    CREATE_ENTITY_ALIASES_TABLE = """
    CREATE TABLE IF NOT EXISTS entity_aliases (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        entity_id INTEGER, 
        alias_name TEXT UNIQUE, 
        FOREIGN KEY (entity_id) REFERENCES core_entities(id)
    );"""

    CREATE_CHUNK_EMBEDDINGS_TABLE = """
    CREATE TABLE IF NOT EXISTS chunk_embeddings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chunk_id INTEGER UNIQUE,
        embedding_blob BLOB, 
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (chunk_id) REFERENCES res_chunks(id)
    );"""

    CREATE_ENTITY_EMBEDDINGS_TABLE = """
    CREATE TABLE IF NOT EXISTS entity_embeddings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_id INTEGER UNIQUE,
        embedding_blob BLOB,
        FOREIGN KEY (entity_id) REFERENCES core_entities(id)
    );"""

    # --- 4. Deep Knowledge Graph (SRO Layer) ---

    CREATE_KNOWLEDGE_GRAPH_TABLE = """
    CREATE TABLE IF NOT EXISTS knowledge_graph (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        source_id INTEGER,
        chunk_id INTEGER,
        subject_entity_id INTEGER NOT NULL, 
        object_entity_id INTEGER NOT NULL,  
        relation TEXT,
        causal_direction TEXT,              
        impact_intensity TEXT,             
        confidence_score REAL,
        raw_evidence TEXT,                  
        page_num INTEGER,                   
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES core_projects(id),
        FOREIGN KEY (subject_entity_id) REFERENCES core_entities(id),
        FOREIGN KEY (object_entity_id) REFERENCES core_entities(id),
        FOREIGN KEY (chunk_id) REFERENCES res_chunks(id)
    );"""

    # --- 5. ✅ NEW: Debate & Peer-Review Logs (สำหรับสร้างรายงาน .md) ---

    CREATE_DEBATE_LOGS_TABLE = """
    CREATE TABLE IF NOT EXISTS core_debate_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        source_id INTEGER,
        topic TEXT,              -- หัวข้อที่ดีเบต เช่น 'Novelty', 'Method'
        bot_role TEXT,           -- Reviewer 1-5
        argument TEXT,           -- เนื้อหาการวิพากษ์
        reference_context TEXT, -- ✅ เพิ่ม: เก็บ JSON ว่าอ้างอิงจากหลักฐานไหน
        is_resolved INTEGER DEFAULT 0, -- ✅ เพิ่ม: 0=โต้แย้งอยู่, 1=จบประเด็นแล้ว
        round_number INTEGER,    -- รอบที่เท่าไหร่
        verdict TEXT,            -- ข้อสรุป/คะแนนในรอบนั้น
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES core_projects(id),
        FOREIGN KEY (source_id) REFERENCES sources(id)
    );"""

    # --- 6. Synthesis & Usage Logs ---

    CREATE_SYNTHESIS_RESULTS_TABLE = """
    CREATE TABLE IF NOT EXISTS synthesis_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        project_id INTEGER NOT NULL,
        insight_topic TEXT, 
        synthesis_note TEXT,          -- เนื้อหาหลักของรายงาน
        synthesis_type TEXT, 
        summary_text TEXT, 
        key_findings_json TEXT, 
        conflict_data_json TEXT, 
        meta_confidence REAL, 
        synthesis_strategy TEXT, 
        model_version TEXT, 
        input_hash TEXT, 
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""
    
    CREATE_USAGE_LOGS_TABLE = """
    CREATE TABLE IF NOT EXISTS core_usage_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        user_id INTEGER, 
        project_id INTEGER, 
        feature_name TEXT,  -- ✅ แก้จาก action_type เป็น feature_name หรือเพิ่มเข้าไป
        action_type TEXT,   -- (เก็บไว้เพื่อความปลอดภัย)
        prompt_tokens INTEGER, 
        completion_tokens INTEGER, 
        total_tokens INTEGER, 
        model_name TEXT, 
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );"""

    # --- 7. Chat System ---
    CREATE_CHAT_THREADS_TABLE = """
    CREATE TABLE IF NOT EXISTS chat_threads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
"""

    CREATE_CHAT_THREAD_SOURCES_TABLE = """
    CREATE TABLE IF NOT EXISTS chat_thread_sources (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        thread_id INTEGER NOT NULL,
        source_id INTEGER NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (thread_id) REFERENCES chat_threads(id) ON DELETE CASCADE,
        FOREIGN KEY (source_id) REFERENCES sources(id),
        UNIQUE(thread_id, source_id)
    );
"""

    CREATE_CHAT_MESSAGES_TABLE = """
    CREATE TABLE IF NOT EXISTS chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        thread_id INTEGER NOT NULL,
        role TEXT NOT NULL, -- 'user' or 'assistant'
        content TEXT NOT NULL,
        references_json TEXT, -- JSON array of chunk IDs or reference IDs
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (thread_id) REFERENCES chat_threads(id)
    );
    """

    CREATE_CHAT_SUMMARIES_TABLE = """
    CREATE TABLE IF NOT EXISTS chat_summaries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        thread_id INTEGER NOT NULL,
        summary TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (thread_id) REFERENCES chat_threads(id)
    );
    """


    # --- Performance Strategy (Indices) ---

    CREATE_INDEX_STRATEGY = [
        # 1. Index สำหรับ Knowledge Graph
        "CREATE INDEX IF NOT EXISTS idx_kg_entities ON knowledge_graph(subject_entity_id, object_entity_id);",
        "CREATE INDEX IF NOT EXISTS idx_kg_source ON knowledge_graph(source_id);",
        "CREATE INDEX IF NOT EXISTS idx_kg_project ON knowledge_graph(project_id);",
        "CREATE INDEX IF NOT EXISTS idx_kg_causal ON knowledge_graph(subject_entity_id, relation);",
        
        # 2. Index สำหรับ Entities
        "CREATE INDEX IF NOT EXISTS idx_entities_name ON core_entities(standard_name);",
        "CREATE INDEX IF NOT EXISTS idx_entities_category ON core_entities(category);",
        "CREATE INDEX IF NOT EXISTS idx_entities_merged ON core_entities(merged_into_id);",
        
        # 3. Index สำหรับ Infrastructure & AI Analysis
        "CREATE INDEX IF NOT EXISTS idx_sources_hash ON sources(file_hash);",
        "CREATE INDEX IF NOT EXISTS idx_sources_status ON sources(status);",
        "CREATE INDEX IF NOT EXISTS idx_sources_project_status ON sources(project_id, status);",
        "CREATE INDEX IF NOT EXISTS idx_res_chunks_status ON res_chunks(status);",
        "CREATE INDEX IF NOT EXISTS idx_res_chunks_source_status ON res_chunks(source_id, status);",
        "CREATE INDEX IF NOT EXISTS idx_kg_relation ON knowledge_graph(relation);",
        "CREATE INDEX IF NOT EXISTS idx_kg_page ON knowledge_graph(page_num);",
        "CREATE INDEX IF NOT EXISTS idx_synthesis_type ON synthesis_results(synthesis_type);",
        "CREATE INDEX IF NOT EXISTS idx_debate_project ON core_debate_logs(project_id);",
        
        # 4. Index สำหรับ Chat System
        "CREATE INDEX IF NOT EXISTS idx_chat_messages_thread ON chat_messages(thread_id);",
        "CREATE INDEX IF NOT EXISTS idx_chat_summaries_thread ON chat_summaries(thread_id);",
        "CREATE INDEX IF NOT EXISTS idx_chat_thread_sources_thread ON chat_thread_sources(thread_id);",
        "CREATE INDEX IF NOT EXISTS idx_chat_thread_sources_source ON chat_thread_sources(source_id);"
    ] # Removed trailing comma for syntax correctness
                       
    @classmethod
    def get_master_queries(cls):
        """ตารางสำหรับ Master Vault (ข้อมูลส่วนกลางและการจัดการระบบ)"""
        return [
            cls.CREATE_TIERS_TABLE, 
            cls.CREATE_ORGANIZATIONS_TABLE, 
            cls.CREATE_USERS_TABLE,
            cls.CREATE_USER_PROFILES_TABLE, 
            cls.CREATE_PLUGINS_TABLE,
            cls.CREATE_USAGE_LOGS_TABLE
        ]
    
    @classmethod
    def get_user_queries(cls):
        """คืนค่าชุดคำสั่งสร้างตารางพร้อม Index (สำหรับ User DB)"""
        user_tables = [
            # Infrastructure
            cls.CREATE_PROJECTS_TABLE,
            cls.CREATE_PERMISSIONS_TABLE,
            
            # Content Layer
            cls.CREATE_SOURCES_TABLE,
            cls.CREATE_RES_CHUNKS_TABLE,
            cls.CREATE_CHUNK_EMBEDDINGS_TABLE,
            
            # Knowledge & AI Layer
            cls.CREATE_ENTITIES_TABLE,
            cls.CREATE_ENTITY_ALIASES_TABLE,
            cls.CREATE_ENTITY_EMBEDDINGS_TABLE,
            cls.CREATE_KNOWLEDGE_GRAPH_TABLE,
            cls.CREATE_DEBATE_LOGS_TABLE,
            cls.CREATE_SYNTHESIS_RESULTS_TABLE,
            
            # Interaction & Usage (ย้ายมาไว้ข้างใน List)
            cls.CREATE_CHAT_THREADS_TABLE,
            cls.CREATE_CHAT_THREAD_SOURCES_TABLE,
            cls.CREATE_CHAT_MESSAGES_TABLE,
            cls.CREATE_CHAT_SUMMARIES_TABLE
        ]  # <--- ย้ายมาปิดตรงนี้
        
        # ปรับการเยื้องให้ตรงกัน
        return user_tables + cls.CREATE_INDEX_STRATEGY
