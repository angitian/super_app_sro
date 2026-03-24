class FullResearchSchema:
    """
    Complete Schema for 'full_research' Plugin.
    Designed for Deep Extraction, Logic Alignment, and Bibliography Mapping.
    """

    # --- 1. ตาราง Metadata: หัวใจของเล่มวิจัย ---
    # เก็บ "พิมพ์เขียว" ของงานวิจัยเพื่อใช้เป็นฐานในการ Audit บทอื่น ๆ
    CREATE_THESIS_METADATA_TABLE = """
    CREATE TABLE IF NOT EXISTS fr_thesis_metadata (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id INTEGER UNIQUE NOT NULL,
        
        -- Basic Information --
        title TEXT,
        authors_json TEXT, -- [ "Name 1", "Name 2" ]
        publication_year INTEGER,
        university_institution TEXT,
        degree_level TEXT, -- e.g., Master, PhD
        
        -- Research Backbone (Sourced from Chapter 1) --
        research_problem TEXT, -- ความสำคัญและที่มาของปัญหา
        objectives_json TEXT, -- วัตถุประสงค์ (Array of strings)
        hypotheses_json TEXT, -- สมมติฐาน
        conceptual_framework_img TEXT, -- Path ไปยังรูปภาพกรอบแนวคิด (ถ้ามี)
        
        -- Methodology Summary (Sourced from Chapter 3) --
        population_sample TEXT, -- ประชากรและกลุ่มตัวอย่าง
        research_tools TEXT, -- เครื่องมือที่ใช้
        statistics_used TEXT, -- สถิติที่ใช้ในการวิเคราะห์
        
        status TEXT DEFAULT 'pending_extraction',
        FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE
    );
    """

    # --- 2. ตาราง Context: เชื่อม Knowledge Graph เข้ากับ "บท" ---
    # ทำให้ระบบรู้ว่า SRO นี้เป็น "ทฤษฎี" (บท 2) หรือ "ผลการทดลอง" (บท 4)
    CREATE_KG_CONTEXT_TABLE = """
    CREATE TABLE IF NOT EXISTS fr_kg_context (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kg_id INTEGER UNIQUE NOT NULL, -- เชื่อมกับ knowledge_graph.id
        source_id INTEGER NOT NULL, -- เพื่อการ Query ที่รวดเร็ว
        
        chapter_num INTEGER, -- 1, 2, 3, 4, 5
        section_name TEXT, -- เช่น "นิยามศัพท์เฉพาะ", "อภิปรายผล"
        
        -- Logic Alignment Bridge --
        linked_objective_index INTEGER, -- เชื่อมกับดัชนีวัตถุประสงค์ใน Metadata (0, 1, 2...)
        is_new_discovery BOOLEAN DEFAULT 0, -- 1 ถ้าเป็นผลใหม่จากบทที่ 4, 0 ถ้าเป็นทฤษฎีบทที่ 2
        raw_evidence_snippet TEXT, -- ข้อความสั้นๆ ที่เป็นหลักฐาน
        page_num INTEGER,
        
        FOREIGN KEY (kg_id) REFERENCES knowledge_graph(id) ON DELETE CASCADE,
        FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE
    );
    """

    # --- 3. ตาราง Bibliography: เครือข่ายการอ้างอิง ---
    CREATE_BIBLIOGRAPHY_TABLE = """
    CREATE TABLE IF NOT EXISTS fr_bibliography (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id INTEGER NOT NULL,
        raw_citation_text TEXT NOT NULL,
        
        -- AI Parsed Data --
        title TEXT,
        authors_json TEXT,
        pub_year INTEGER,
        source_name TEXT, -- Journal or Publisher
        citation_type TEXT, -- 'journal', 'book', 'thesis', 'website'
        doi TEXT,
        
        -- Reliability Index --
        is_verified_online BOOLEAN DEFAULT 0,
        
        FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE
    );
    """

    # --- 4. ตาราง Logic Audit: เก็บผลการตรวจสอบโดย AI Debate ---
    # ใช้เก็บว่าบทที่ 4 ตอบโจทย์บทที่ 1 หรือไม่
    CREATE_LOGIC_AUDIT_TABLE = """
    CREATE TABLE IF NOT EXISTS fr_logic_audit (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id INTEGER NOT NULL,
        objective_index INTEGER, -- ตรวจสอบวัตถุประสงค์ข้อที่...
        audit_result TEXT, -- 'aligned', 'conflicting', 'missing_evidence'
        ai_critique TEXT, -- คำวิจารณ์จาก AI Debate
        last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
        
        FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE
    );
    """

# --- 5. ตารางใหม่: เก็บการอ้างอิงในเนื้อหา ---
    # เพื่อใช้ตรวจสอบกับบรรณานุกรมท้ายเล่ม
    CREATE_IN_TEXT_CITATIONS_TABLE = """
    CREATE TABLE IF NOT EXISTS fr_in_text_citations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id INTEGER NOT NULL,
        chunk_id INTEGER, -- (Optional) เพื่อให้รู้ว่าเจอใน Chunk ไหน
        page_num INTEGER,
        raw_citation_text TEXT NOT NULL, -- เช่น "(Somsak, 2023)"
        
        -- AI Parsed Data --
        authors_json TEXT,
        publication_year INTEGER,
        
        -- Linkage --
        bibliography_id INTEGER, -- (Optional) FK ที่จะชี้ไปยัง fr_bibliography.id หลังทำ Mapping
        
        FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE CASCADE
    );
    """
    # --- Indexing Strategy ---
    CREATE_INDEX_STRATEGY = [
        "CREATE INDEX IF NOT EXISTS idx_fr_kg_ctx_chapter ON fr_kg_context(source_id, chapter_num);",
        "CREATE INDEX IF NOT EXISTS idx_fr_bib_year ON fr_bibliography(pub_year);",
        "CREATE INDEX IF NOT EXISTS idx_fr_audit_source ON fr_logic_audit(source_id);",
        "CREATE INDEX IF NOT EXISTS idx_fr_in_text_source ON fr_in_text_citations(source_id);"
    ]

    @classmethod
    def get_plugin_queries(cls):
        return [
            cls.CREATE_THESIS_METADATA_TABLE,
            cls.CREATE_KG_CONTEXT_TABLE,
            cls.CREATE_BIBLIOGRAPHY_TABLE,
            cls.CREATE_LOGIC_AUDIT_TABLE,
            cls.CREATE_IN_TEXT_CITATIONS_TABLE,
            *cls.CREATE_INDEX_STRATEGY
        ]