# backend/plugins/generic/schema.py

class GenericSchema:
    """
    Generic Plugin Schema v.1.0 - มาตรฐานกลางสำหรับเอกสารทั่วไป
    เน้นการเก็บข้อมูลแบบ Flattened เพื่อรองรับไฟล์ทุกประเภท (Fallback Layer)
    """

    # --- Layer 1: Universal Metadata (ทะเบียนเอกสารทั่วไป) ---
    CREATE_GEN_DOCUMENTS_TABLE = """
    CREATE TABLE IF NOT EXISTS gen_documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id INTEGER NOT NULL,          -- เชื่อมกับ core_vault.sources(id)
        file_hash TEXT UNIQUE NOT NULL, 
        title TEXT,                          -- หัวข้อหรือชื่อเอกสาร
        creator TEXT,                        -- ผู้จัดทำ/หน่วยงาน
        created_date TEXT,                   -- วันที่ระบุในเอกสาร
        doc_type_refined TEXT,               -- ประเภทเจาะลึกที่ AI วิเคราะห์ (เช่น ใบเสนอราคา, แผนการสอน)
        doc_summary TEXT,                    -- สรุปใจความสำคัญสั้นๆ
        keywords TEXT,                       -- คำสำคัญ (เก็บเป็น String คอมม่าคั่น)
        raw_metadata_json TEXT,              -- เก็บข้อมูลอื่นๆ ทั้งหมดที่ AI สกัดได้ในรูปแบบ JSON
        status TEXT DEFAULT 'pending', 
        FOREIGN KEY(source_id) REFERENCES sources(id)
    );
    """

    # --- Layer 2: Generic Knowledge (ความสัมพันธ์ทั่วไป) ---
    # หมายเหตุ: สำหรับ SRO พื้นฐาน จะไหลลงตาราง knowledge_graph ของ Core 
    # แต่ถ้าต้องการเก็บ Context เฉพาะของ Generic สามารถเพิ่มที่นี่ได้

    # --- Indexing Strategy ---
    CREATE_INDEX_STRATEGY = [
        "CREATE INDEX IF NOT EXISTS idx_gen_docs_source ON gen_documents(source_id);",
        "CREATE INDEX IF NOT EXISTS idx_gen_docs_hash ON gen_documents(file_hash);",
        "CREATE INDEX IF NOT EXISTS idx_gen_docs_type ON gen_documents(doc_type_refined);"
    ]

    @classmethod
    def get_queries(cls):
        """คืนค่าลำดับการสร้างตาราง"""
        return [
            cls.CREATE_GEN_DOCUMENTS_TABLE
        ] + cls.CREATE_INDEX_STRATEGY