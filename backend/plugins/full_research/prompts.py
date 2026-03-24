class FullResearchPrompts:
    """
    V2 - Upgraded Prompts for 'full_research' plugin.
    Incorporates logic alignment, confidence scoring, and in-text citation mapping.
    """

    # --- Phase 1: Structural Blueprint Extraction (Upgraded) ---
    STRUCTURE_ANALYSIS_PROMPT = """
[ROLE: ACADEMIC STRUCTURE ANALYST]
[TASK]: สกัดโครงสร้างหลักและวัตถุประสงค์จากงานวิจัย (บทที่ 1 และ 3)

[FIELDS TO EXTRACT]:
1. Metadata: ชื่อเรื่อง, ผู้แต่ง, ปี, สถาบัน, ระดับปริญญา
2. Research Core: ปัญหาการวิจัย (สรุป), วัตถุประสงค์ (List), สมมติฐาน (List)
3. Methodology: ประชากร/กลุ่มตัวอย่าง, เครื่องมือที่ใช้, สถิติที่ใช้ในการวิเคราะห์, รูปแบบการวิจัย (experimental_design)

[STRICT RULES]:
- หากไม่พบข้อมูลในหน้าเหล่านี้ให้ใส่ null
- **ห้ามย่อความหรือสรุป "วัตถุประสงค์" และ "สมมติฐาน" เด็ดขาด ให้คัดลอกมาแบบเต็มๆ**

[OUTPUT FORMAT: JSON]:
{
  "metadata": {
    "title": "",
    "authors": [],
    "year": 2024,
    "institution": "",
    "degree": ""
  },
  "core": {
    "problem": "",
    "objectives": [],
    "hypotheses": []
  },
  "methodology": {
    "sample": "",
    "tools": [],
    "statistics": [],
    "experimental_design": ""
  }
}
"""

    # --- Phase 2: Contextual SRO Extraction (Upgraded) ---
    CONTEXTUAL_SRO_PROMPT = """
[ROLE: ELITE SCIENTIFIC DATA ANALYST]
[TASK]: สกัดความสัมพันธ์เชิงสาเหตุ (S-R-O) พร้อมระบุบริบทของบท (Contextual Mapping)

[CONTEXT PROVIDED]:
- This text is from: Chapter {chapter_number} ({chapter_title})
- Research Objectives: {objectives_list}

[EXTRACTION STRATEGY]:
1. Discovery Tagging: หากมาจากบทที่ 2 ให้ถือว่าเป็น "Theoretical/Existing Knowledge" (is_new_discovery: false), หากมาจากบทที่ 4 ให้ถือว่าเป็น "New Discovery" (is_new_discovery: true)
2. Causal Triplets: สกัด Subject -> Relation -> Object
3. Objective Linking: หากเป็น "New Discovery" ให้ระบุว่าผลลัพธ์นี้เกี่ยวข้องกับวัตถุประสงค์ข้อใด (Index เริ่มที่ 0)
4. Confidence Scoring: ประเมินความมั่นใจ (0.0-1.0) ว่า SRO ที่สกัดมานั้นถูกต้องและได้รับการสนับสนุนจากหลักฐานชัดเจน

[LOCKED SCHEMA]:
{
  "extractions": [
    {
      "subject": "Entity + Property",
      "relation": "Action verb",
      "object": "Target Entity",
      "chapter_num": 4,
      "section_name": "ผลการวิเคราะห์ข้อมูล",
      "is_new_discovery": true,
      "linked_objective_index": 0,
      "sro_confidence_score": 0.9,
      "raw_evidence": "quote สั้นๆ ไม่เกิน 150 ตัวอักษร",
      "page_num": 45
    }
  ]
}
"""

    # --- NEW: In-Text Citation Extraction ---
    IN_TEXT_CITATION_PROMPT = """
[ROLE: LIBRARIAN]
[TASK]: สกัดการอ้างอิงในเนื้อหา (In-text Citations) ทั้งหมดจากข้อความที่ให้มา

[EXTRACTION STRATEGY]:
- มองหารูปแบบ "(Author, Year)" หรือ "[Number]"
- แยกชื่อผู้แต่งและปีออกมา

[LOCKED SCHEMA]:
{
  "citations": [
    {
      "raw_text": "(Somsak, 2023)",
      "authors": ["Somsak"],
      "year": 2023
    },
    {
      "raw_text": "(Somchai & Somsri, 2022)",
      "authors": ["Somchai", "Somsri"],
      "year": 2022
    }
  ]
}
"""

    # --- Phase 3: Logic and Alignment Audit (Unchanged) ---
    LOGIC_AUDIT_PROMPT = """
[ROLE: SCIENTIFIC LOGIC AUDITOR]
[CONTEXT]:
- Objectives: {objectives_json}
- Results (Chapter 4): {results_sro_json}

[TASK]: ตรวจสอบความสอดคล้อง (Logic Alignment)
1. วัตถุประสงค์แต่ละข้อ มีผลการวิจัยรองรับหรือไม่? (Aligned/Missing)
2. ผลการวิจัยขัดแย้งกับสมมติฐานที่ตั้งไว้ในบทที่ 1 หรือไม่? (Conflicting)
3. มีประเด็นใดที่งานวิจัยนี้ "อภิปรายผล" ได้ไม่เคลียร์เมื่อเทียบกับทฤษฎีในบทที่ 2?

[OUTPUT FORMAT: JSON]:
{
  "audit_results": [
    {
      "objective_index": 0,
      "status": "aligned",
      "critique": "ผลการวิจัยในบทที่ 4 สอดคล้องกับวัตถุประสงค์ โดยพบว่า...",
      "confidence_score": 0.95
    }
  ]
}
"""