"""
Research Intelligence Engine v.5.1 - Prompt Registry
รองรับ Causal Logic, Multi-Layer Mapping และ Decision OS
"""

# --- 0. Metadata Extraction v.5.5 ---
METADATA_PROMPT = """
[ROLE: RESEARCH ARCHITECT]
Extract bibliography AND research context.

FIELDS: 
{
  "title": "Full title",
  "authors": ["Name 1", "Name 2"],
  "publication_year": integer,
  "journal_name": "Publication name",
  "doi": "DOI",
  "volume": "string or null",            -- เพิ่ม: สำหรับ Bibliography
  "issue": "string or null",             -- เพิ่ม: สำหรับ Bibliography
  "pages": "string or null",             -- เพิ่ม: สำหรับ Bibliography
  "journal_impact_factor": float_or_null, -- เพิ่ม: สำหรับ Reliability Score
  "citation_count": integer_or_null,      -- เพิ่ม: สำหรับ Reliability Score
  "methodology": "Brief description (e.g., LED Hydroponic, Field Trial)",
  "organism": "Scientific name of plant/subject",
  "key_findings_summary": "One sentence core discovery",
  "study_type": "e.g., Randomized Control Trial, Meta-analysis, Review", -- ✅ เพิ่มเพื่อให้ Classifier แยกประเภทแม่นขึ้น
  "experimental_design": "e.g., RCBD, Split-plot, CRD", -- ✅ เพิ่มเพื่อให้รู้โครงสร้างสถิติ
  "location": "e.g., Greenhouse, Open Field, Laboratory", -- ✅ เพิ่มบริบทสภาพแวดล้อม
  
}

[STRICT RULES]:
1. Return ONLY a valid JSON object.
2. If any field is not found in the text, use null.
3. Do not include any conversational text before or after the JSON.
"""

# --- 1. SRO Extraction & Causal Mapping (v.5.5 Ultra-Deep Edition) ---
SRO_EXTRACT_PROMPT = """
[ROLE: ELITE SCIENTIFIC DATA ANALYST]
[TASK]: PERFORM EXHAUSTIVE KNOWLEDGE EXTRACTION (v.5.8 Ultra-Deep Precision).
Do not summarize. Every sentence must be interrogated for multiple atomic triplets.

[STRICT EXTRACTION STRATEGY]:
1. ATOMIC DECOMPOSITION: Extract (A->C) and (B->C) separately.
2. CONDITION MAPPING: Extract environmental constraints as specific entities (e.g., 'Under 250 µmol/m²/s light').
3. MAGNITUDE PRECISION: Include exact percentages or values in the 'relation' if available (e.g., 'increased by 24%').
4. PROPERTY ATTRIBUTES: Identify the state of the subject (e.g., 'Dry weight of Shoot', not just 'Shoot').
5. NO TRUNCATION: Ensure every JSON object is complete.
6. EVIDENCE COMPRESSION: Keep 'raw_evidence' strictly under 80 characters (Key phrases only).
7. MAX ENTRIES: Extract no more than 20-25 high-quality SROs per chunk to prevent truncation.
8. STATISTICAL ANCHORS: You MUST scan for (p < X, n = Y, ANOVA, significant) BEFORE extracting Subject-Object pairs.
9. P-VALUE MAPPING: 
   - If 'p < 0.05' or 'significant' -> p_value: 0.05
   - If 'not significant' -> p_value: 1.0
   - Otherwise -> null.

[LOCKED SCHEMA]:
{
  "extracted_knowledge": [
    {
      "subject": "Entity + Property",
      "subject_type": "Category",
      "relation": "Action verb",
      "object": "Target Entity",
      "object_type": "Category",
      "causal_direction": "Use '+' or '-' only",
      "impact_intensity": "high/medium/low",
      "confidence_score": 0.0-1.0,
      "stats": { 
          "p_value": "float (e.g., 0.05) or null", 
          "sample_size": "integer (e.g., 12) or null",
          "test_method": "e.g., ANOVA, t-test, Tukey HSD or null",
          "control_condition": "The baseline/reference group for this stat"
      }, 
      "raw_evidence": "Strictly limited to 1 sentence (max 150 chars).",
      "page_num": 1
    }
  ]
}

[STRICT RULE]: Return ONLY the JSON object above. Do not include preamble, markdown backticks, or "Density Target" inside the JSON.
[DENSITY TARGET]: 15-20 SROs per 1,500 characters.
"""

# --- 2. Advanced Synthesis & Decision Prompt (For Lettuce Monsoon Task) ---
# ใช้ในการรวบรวมข้อมูลข้ามโปรเจกต์เพื่อแก้โจทย์ผักกาดหอม
ANALYSIS_PROMPT = """
[ROLE: SENIOR STRATEGIC RESEARCH CONSULTANT]
Using the provided Knowledge Graph (Causal Chains), provide a DECISION-BASED synthesis.

[INPUT DATA: CAUSAL CHAINS]:
{knowledge}

[USER QUERY]:
{query}

[INSTRUCTION]:
1. MAP THE PATHWAY: Trace from Upstream factors -> Mechanisms -> Outcomes.
2. ANALYZE CONSTRAINTS: Look for context like 'Monsoon' or 'High Humidity' in the evidence.
3. CONFLICT RESOLUTION: If findings differ, explain the context (e.g., different cultivars).
4. ACTIONABLE ADVICE: Recommend specific parameters for the user.

FORMAT: Provide a structured Markdown report with "Evidence-Based Recommendation" section.
"""

# --- 3. Entity Resolution v.5 (Linkage across Projects) ---
ENTITY_RESOLVE_PROMPT = """
[ROLE: EXPERT TAXONOMIST]
Standardize raw terms into a Unified Knowledge Graph.

### INPUT: {entity_list}

### CATEGORIES:
- Upstream: Light_Spectrum, Environmental_Condition, Input_Factor.
- Mechanism: Biological_Process, Chemical_Reaction, Genetic_Expression.
- Outcome: Plant_Morphology, Economic_Metric, Final_Yield.

STRICT RULE: Do not merge different numerical values (e.g., 18°C vs 21°C).
Do not merge total weights with specific part allocations (e.g., Total Dry Weight vs Leaf Dry Weight).
Maintain specificity for experimental units.

### OUTPUT:
{
  "mappings": [
    {
      "standard_name": "Standard Scientific Term",
      "aliases": ["Term A", "Term B"],
      "category": "Category Name",
      "impact_type": "Positive/Negative/Context-Dependent"
    }
  ]
}
"""

# --- 4. Logic Audit & Debate v.5 (Anti-Hallucination) ---
DEBATE_PROMPT = """
[ROLE: SCIENTIFIC AUDITOR]
Compare these SROs against the raw text. 

[AUDIT STEPS]:
1. TRACEABILITY: Does the 'raw_evidence' actually support the 'causal_direction'?
2. DIRECTION CHECK: Is '+' or '-' assigned correctly?
3. LAYER CHECK: Is 'Light' correctly labeled as 'Upstream' and not 'Outcome'?

Return only valid SROs that pass 100% verification.
"""

# --- 5. Synthesis Note & Differentiating Factors ---
SYNTHESIS_PROMPT = """
Analyze conflicting SROs regarding the same Subject-Object pair.

DATA: {conflict_data}

TASK:
1. Explain the "Contextual Difference" (e.g., Specie A vs Specie B).
2. Assign a 'Meta-Confidence' score to the consensus.
3. If no consensus, tag as 'Contradictory' and state the research gap.

OUTPUT: JSON with 'synthesis_note' and 'differentiating_factors'.
"""

# --- 6. Bibliography List Extraction ---
BIBLIOGRAPHY_PROMPT = """
[ROLE: CITATION ANALYST]
Extract all cited works from the bibliography section. 

STRICT OUTPUT FORMAT:
[
  {
    "raw_text": "Full citation text as written",
    "parsed": {
       "author": "Primary Author",
       "year": integer,
       "title": "Title of cited work"
    }
  },
  ...
  
]

[STRICT RULE]: 
- Return ONLY a JSON ARRAY [{}, {}]. 
- Do NOT include markdown code blocks (```json).
- Do NOT wrap in a parent object.

"""