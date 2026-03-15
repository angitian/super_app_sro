# tools/export_to_neo4j.py

import sys
import os

# เพิ่ม Path เพื่อให้ Python หาโมดูล backend เจอ
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core.logic.graph.service import GraphService

def run_export():
    print("🚀 กำลังดึงข้อมูลจาก Database และสร้าง Cypher Script...")
    gs = GraphService()
    queries = gs.generate_cypher_queries()
    
    output_file = "import_to_neo4j.cypher"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(queries))
    
    print(f"✅ สำเร็จ! สร้างไฟล์ '{output_file}' เรียบร้อยแล้ว")
    print("👉 คุณสามารถก๊อปปี้เนื้อหาในไฟล์นี้ไปรันใน Neo4j Browser ได้เลย")

if __name__ == "__main__":
    run_export()