#!/usr/bin/env python3
"""
Automation Script: Generate TypeScript Types from Pydantic Models
Type-Safe Bridge v.5.2 - Auto-generate frontend types from backend models

รันทุกครั้งที่มีการเปลี่ยนแปลงใน models.py
Usage: python generate_types.py
"""

import sys
from pathlib import Path
from typing import Dict, Any

def get_pydantic_schema():
    """Generate OpenAPI schema from Pydantic models"""
    try:
        # Add current directory to path for imports
        current_dir = Path(__file__).parent
        parent_dir = current_dir.parent
        sys.path.insert(0, str(parent_dir))
        
        # Import models directly
        from shared_models.models import (
            PaperMetadata, ExperimentalContext, SroData, SourceData, 
            ProjectData, UserData, ChatMessage, ChatThread,
            PaperListResponse, SourceListResponse, ProjectListResponse,
            UserResponse, ChatThreadResponse, ChatMessageResponse,
            SourceWithPaper, SourceWithPaperResponse, ProjectTree, ProjectTreeResponse,
            # Task models
            TaskRequest, TaskResponse, TaskListResponse
        )
        
        # Create schema dict manually
        schema = {
            "PaperMetadata": PaperMetadata.model_json_schema(),
            "ExperimentalContext": ExperimentalContext.model_json_schema(),
            "SroData": SroData.model_json_schema(),
            "SourceData": SourceData.model_json_schema(),
            "ProjectData": ProjectData.model_json_schema(),
            "UserData": UserData.model_json_schema(),
            "ChatMessage": ChatMessage.model_json_schema(),
            "ChatThread": ChatThread.model_json_schema(),
            "PaperListResponse": PaperListResponse.model_json_schema(),
            "SourceListResponse": SourceListResponse.model_json_schema(),
            "ProjectListResponse": ProjectListResponse.model_json_schema(),
            "UserResponse": UserResponse.model_json_schema(),
            "ChatThreadResponse": ChatThreadResponse.model_json_schema(),
            "ChatMessageResponse": ChatMessageResponse.model_json_schema(),
            "SourceWithPaper": SourceWithPaper.model_json_schema(),
            "SourceWithPaperResponse": SourceWithPaperResponse.model_json_schema(),
            "ProjectTree": ProjectTree.model_json_schema(),
            "ProjectTreeResponse": ProjectTreeResponse.model_json_schema(),
            # Task models
            "TaskRequest": TaskRequest.model_json_schema(),
            "TaskResponse": TaskResponse.model_json_schema(),
            "TaskListResponse": TaskListResponse.model_json_schema()
        }
        
        return schema
        
    except Exception as e:
        print(f"❌ Error importing models: {e}")
        return None

def json_type_to_typescript(prop_schema: Dict[str, Any]) -> str:
    """Convert JSON schema type to TypeScript type"""
    prop_type = prop_schema.get("type", "any")
    
    # Handle Pydantic specific type mappings
    if "anyOf" in prop_schema:
        # Handle optional types (e.g., string | null)
        types = []
        for type_def in prop_schema["anyOf"]:
            if type_def.get("type") == "null":
                continue
            types.append(json_type_to_typescript(type_def))
        return " | ".join(types) if types else "any"
    
    if prop_type == "string":
        return "string"
    elif prop_type == "integer":
        return "number"
    elif prop_type == "number":
        return "number"
    elif prop_type == "boolean":
        return "boolean"
    elif prop_type == "array":
        items = prop_schema.get("items", {})
        item_type = json_type_to_typescript(items)
        return f"{item_type}[]"
    elif prop_type == "object" and "properties" in prop_schema:
        # Handle nested objects
        return "any"  # For now, simplify nested objects
    else:
        # Default to string for common cases
        return "string"

def generate_typescript_interface(name: str, schema: Dict[str, Any]) -> str:
    """Generate TypeScript interface from JSON schema"""
    properties = schema.get("properties", {})
    required = schema.get("required", [])
    
    lines = [f"export interface {name} {{"]
    
    for prop_name, prop_schema in properties.items():
        ts_type = json_type_to_typescript(prop_schema)
        
        # Check if property is optional
        if prop_name not in required:
            prop_name = f"{prop_name}?"
        
        lines.append(f"  {prop_name}: {ts_type};")
    
    lines.append("}")
    lines.append("")
    
    return "\n".join(lines)

def generate_typescript_file(schema: Dict[str, Any], output_file: Path):
    """Generate complete TypeScript file"""
    
    lines = [
        "// Auto-generated from Pydantic Models - Type-Safe Bridge v.5.2",
        "// Generated at: " + str(Path(__file__).stat().st_mtime),
        "// Do not edit manually - run generate_types.py to regenerate",
        "",
    ]
    
    # Generate interfaces for each model
    for name, model_schema in schema.items():
        if name.endswith("Response"):
            # Response models
            interface = generate_typescript_interface(name, model_schema)
            lines.append(interface)
        else:
            # Core models
            interface = generate_typescript_interface(name, model_schema)
            lines.append(interface)
    
    # Write to file
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("\n".join(lines))

def main():
    """Main generation function"""
    print("🔄 Generating TypeScript types from Pydantic models...")
    
    # Get schema
    schema = get_pydantic_schema()
    if not schema:
        print("❌ Failed to generate schema")
        return False
    
    # Generate TypeScript file
    backend_root = Path(__file__).parent.parent
    output_file = backend_root.parent / "frontend" / "src" / "types" / "schema.d.ts"
    
    try:
        generate_typescript_file(schema, output_file)
        print(f"✅ TypeScript types generated: {output_file}")
        print(f"📊 Generated {len(schema)} interfaces")
        
        # Show summary
        print("\n📋 Generated interfaces:")
        for name in schema.keys():
            print(f"  - {name}")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to generate TypeScript file: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
