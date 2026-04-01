# backend/plugins/research/schema.py

class ResearchSchema:
    """
    Research Plugin Schema v.5.2 - Enterprise Standard
    ปรับปรุงให้เชื่อมต่อกับ Dispatcher, Extractor และ Reporter ได้สมบูรณ์ 100%
    """

    # --- Layer 1: Source Specific Metadata (ทะเบียนงานวิจัย) ---
    CREATE_RES_PAPERS_TABLE = """
    CREATE TABLE IF NOT EXISTS res_papers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id INTEGER NOT NULL,    -- เชื่อมกับ core_vault.sources(id)
        file_hash TEXT UNIQUE NOT NULL, 
        title TEXT,
        authors TEXT,
        publication_year INTEGER,
        journal_name TEXT,
        doi TEXT,                    -- เพิ่ม: สำหรับระบบอ้างอิงสากล
        volume TEXT,                 -- เพิ่ม
        issue TEXT,                  -- เพิ่ม
        pages TEXT,                  -- เพิ่ม
        citation_count INTEGER,      -- เพิ่ม: สำหรับคำนวณ Reliability Score
        journal_impact_factor REAL,
        abstract TEXT,               -- เพิ่ม: บทคัดย่อ
        keywords TEXT,               -- เพิ่ม: คำค้นหา (JSON array)
        methodology TEXT,            -- เพิ่ม: วิธีการทดลอง
        findings TEXT,               -- เพิ่ม: ผลการวิจัย
        conclusions TEXT,            -- เพิ่ม: สรุปผลการวิจัย
        status TEXT DEFAULT 'pending', 
        processing_log TEXT,           
        FOREIGN KEY(source_id) REFERENCES sources(id)
    );
    """

    # --- Layer 2: Binary Content & Vector Store (คลังเนื้อหาดิบ) ---
    CREATE_RES_CHUNKS_TABLE = """
    CREATE TABLE IF NOT EXISTS res_chunks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id INTEGER NOT NULL,    -- ✅ เปลี่ยนเป็น source_id เพื่อให้ Extractor Query ง่ายขึ้น
        paper_id INTEGER,              -- ยังเก็บไว้เป็น Metadata
        chunk_index INTEGER NOT NULL,  
        chunk_text BLOB NOT NULL,      -- เก็บ Binary
        embedding_768 BLOB,            
        char_count INTEGER,
        page_number INTEGER,           -- ✅ เพิ่ม: สำหรับติดตามหน้าที่อ้างอิง
        status TEXT DEFAULT 'pending', 
        FOREIGN KEY (source_id) REFERENCES sources(id),
        FOREIGN KEY (paper_id) REFERENCES res_papers(id)
    );
    """

    # --- Layer 3: Evidence Layer (เชื่อม Paper กับ Core SRO) ---
    CREATE_KG_EVIDENCE_TABLE = """
    CREATE TABLE IF NOT EXISTS kg_evidence (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kg_id INTEGER NOT NULL,        
        chunk_id INTEGER NOT NULL,     
        raw_evidence_text TEXT,        
        page_number INTEGER,
        confidence_score REAL DEFAULT 0.0,
        significance_value TEXT,       
        causal_strength TEXT,          
        extraction_version TEXT,       
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (kg_id) REFERENCES knowledge_graph(id) ON DELETE CASCADE,
        FOREIGN KEY (chunk_id) REFERENCES res_chunks(id)
    );
    """

    # --- ✅ เพิ่ม Layer 4: Synthesis Results (แก้ปัญหา 'no such table') ---
    CREATE_SYNTHESIS_RESULTS_TABLE = """
    CREATE TABLE IF NOT EXISTS synthesis_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        insight_topic TEXT,
        synthesis_note TEXT,
        meta_confidence REAL DEFAULT 0.0,
        synthesis_strategy TEXT, -- รองรับ 'conflict_resolution', 'summary', ฯลฯ
        model_version TEXT,
        input_hash TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );
    """

    CREATE_RES_EXPERIMENTAL_CONTEXT_TABLE = """
    CREATE TABLE IF NOT EXISTS res_experimental_context (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id INTEGER,                -- ✅ เพิ่ม: เชื่อมกับ sources(id) โดยตรง
        kg_id INTEGER,                   -- เปลี่ยนเป็น Nullable ได้หากเป็นข้อมูลระดับ Paper
        treatment_entity_id INTEGER,
        sample_size INTEGER,             -- ค่า n
        p_value REAL,                    -- นัยสำคัญทางสถิติ
        statistical_method TEXT,         
        reproducibility_score REAL,
        control_condition TEXT,          
        treatment_intensity TEXT,       
        experimental_design TEXT,        
        FOREIGN KEY(source_id) REFERENCES sources(id), -- ✅ เพิ่ม
        FOREIGN KEY(kg_id) REFERENCES knowledge_graph(id)
    );
    """

    CREATE_RES_BIBLIOGRAPHY_TABLE = """
    CREATE TABLE IF NOT EXISTS res_bibliography (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id INTEGER NOT NULL,
        raw_reference_text TEXT,         -- ข้อความดิบท้ายเล่ม
        parsed_metadata_json TEXT,       -- ข้อมูลที่ AI แยกส่วนแล้ว (Author, Year, Title)
        FOREIGN KEY(source_id) REFERENCES sources(id)
    );
    """

    # --- Performance Strategy: Indexing ---
    CREATE_INDEX_STRATEGY = [
        "CREATE INDEX IF NOT EXISTS idx_res_papers_source ON res_papers(source_id);",
        "CREATE INDEX IF NOT EXISTS idx_res_chunks_source ON res_chunks(source_id);",
        "CREATE INDEX IF NOT EXISTS idx_evidence_kg ON kg_evidence(kg_id);",
        "CREATE INDEX IF NOT EXISTS idx_synthesis_project ON synthesis_results(project_id);",
        "CREATE INDEX IF NOT EXISTS idx_res_papers_doi ON res_papers(doi);",
        "CREATE INDEX IF NOT EXISTS idx_res_stats_kg ON res_experimental_context(kg_id);",
        "CREATE INDEX IF NOT EXISTS idx_res_bib_source ON res_bibliography(source_id);",
        "CREATE INDEX IF NOT EXISTS idx_res_stats_p ON res_experimental_context(p_value);",
        "CREATE INDEX IF NOT EXISTS idx_res_papers_if ON res_papers(journal_impact_factor);",
        "CREATE INDEX IF NOT EXISTS idx_res_stats_source ON res_experimental_context(source_id);",
        "CREATE INDEX IF NOT EXISTS idx_kg_evidence_chunk ON kg_evidence(chunk_id);",
        "CREATE INDEX IF NOT EXISTS idx_res_chunks_index ON res_chunks(chunk_index);",
        "CREATE INDEX IF NOT EXISTS idx_res_chunks_page ON res_chunks(page_number);",  # เพิ่ม: สำหรับค้นหาตามหน้า
        
        # ส่วนที่เพิ่มใหม่สำหรับ v.5.9
        "CREATE INDEX IF NOT EXISTS idx_res_stats_treatment ON res_experimental_context(treatment_entity_id);", # เร่งสปีด Standardizer
        "CREATE INDEX IF NOT EXISTS idx_res_papers_hash ON res_papers(file_hash);",                             # เร่งสปีดการเช็คไฟล์ซ้ำ
        "CREATE INDEX IF NOT EXISTS idx_entity_map_raw ON res_entity_map(raw_name);",                         # เร่งสปีดการ Map ชื่อ Entity
        "CREATE INDEX IF NOT EXISTS idx_synthesis_topic ON synthesis_results(insight_topic);"                 # เร่งสปีดการออกรายงาน
    ]

    CREATE_RES_ENTITY_MAP_TABLE = """
        CREATE TABLE IF NOT EXISTS res_entity_map (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            raw_name TEXT NOT NULL,
            standard_name TEXT NOT NULL,
            category TEXT,
            confidence REAL,
            FOREIGN KEY(project_id) REFERENCES core_projects(id)
        );
    """


    @classmethod
    def get_queries(cls):
        """คืนค่าลำดับการสร้างตารางเพื่อให้ Foreign Key ไม่พัง"""
        queries = [
            cls.CREATE_RES_PAPERS_TABLE,
            cls.CREATE_RES_CHUNKS_TABLE,
            cls.CREATE_RES_EXPERIMENTAL_CONTEXT_TABLE, # เพิ่มใหม่
            cls.CREATE_RES_BIBLIOGRAPHY_TABLE,
            cls.CREATE_RES_ENTITY_MAP_TABLE,
            cls.CREATE_KG_EVIDENCE_TABLE,
            cls.CREATE_SYNTHESIS_RESULTS_TABLE  # ✅ ต้องรันคิวสร้างตารางนี้ด้วย
        ]
        queries.extend(cls.CREATE_INDEX_STRATEGY)
        return queries