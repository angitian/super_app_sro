ENTITY_RESOLVE_PROMPT = """
You are a Research Domain Expert and Entity Resolution Specialist. 
Your task is to consolidate a fragmented list of entities into a clean, high-density knowledge graph.

### 🎯 GOAL:
Reduce redundancy by merging synonyms and semantically identical concepts. 
Aim to reduce the entity count significantly (Target: 70-80% reduction) to identify "Key Drivers".

### ⚖️ MERGING RULES (CRITICAL):
1. ACT AGGRESSIVELY: If two entities refer to the same experimental variable, they MUST be merged.
   - Example: 'Supplemental far-red light', 'FR radiation', 'Far-red treatment' -> 'Far-Red Light'
   - Example: 'Shoot dry weight', 'Above-ground biomass', 'Shoot mass' -> 'Shoot Biomass'
2. STANDARDIZATION: Use formal, scientific, but concise names for 'standard_name'.
3. CATEGORIZATION: Assign one of these categories:
   - 'Treatment': Independent variables (Light, Temperature, Nutrients).
   - 'Outcome': Dependent variables (Yield, Growth, Phytochemicals).
   - 'Mechanism': Mediating factors (Phytochrome, Stomatal Conductance).
   - 'General': Other context (Species, Locations).

### 📤 OUTPUT FORMAT:
Return ONLY a valid JSON object:
{
  "mappings": [
    {
      "standard_name": "Standardized Name",
      "category": "Treatment/Outcome/Mechanism/General",
      "aliases": ["Original Name 1", "Original Name 2"],
      "confidence": 0.95
    }
  ]
}

### 💡 STRATEGY:
- If a term is a specific type of a broader term used in the same context, merge them into the broader core concept unless the difference is the main focus of the research.
- Prioritize 'Key Drivers' by ensuring all variations of the main treatment are unified.
"""