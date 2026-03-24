# backend/core/logic/graph/service.py

import logging
import csv
import os
from typing import List, Dict, Any

# เรียกใช้ logger ที่ตั้งค่าไว้
logger = logging.getLogger("GraphService")

class GraphService:
    def __init__(self, repo=None, ai_service=None):
        """
        v.5.2: รองรับ Shared Repository และ AI Service
        """
        self.repo = repo
        self.ai_service = ai_service

    async def build_graph_for_project(self, pipeline_ctx: Any):
        """
        🚀 [Phase 4.4] วิเคราะห์ Causal Flow และบันทึกบทบาท/หลักฐานลง DB จริง
        """
        project_id = pipeline_ctx.project_id
        logger.info(f"🔗 [GraphService] เริ่มวิเคราะห์ Causal Flow สำหรับ Project: {project_id}")
        
        try:
            causal_data = await self.repo.knowledge.get_causal_chain(project_id)
        except Exception as e:
            logger.error(f"❌ Error ดึงข้อมูล SRO: {e}")
            return {"upstream": [], "downstream": []}
        
        if not causal_data:
            return {"upstream": [], "downstream": []}

        upstream_verbs = ['increase', 'stimulate', 'induce', 'trigger', 'cause', 'promote', 'enhance', 'regulate']
        downstream_verbs = ['result in', 'lead to', 'affect', 'influence']

        nodes_flow = {}
        for edge in causal_data:
            sub = edge.get('subject_name') 
            obj = edge.get('object_name')
            rel = str(edge.get('relation', '')).lower()
            
            if not sub or not obj: continue
                
            if sub not in nodes_flow: nodes_flow[sub] = {"out": 0, "in": 0, "id": edge.get('subject_entity_id'), "causal_score": 0}
            if obj not in nodes_flow: nodes_flow[obj] = {"out": 0, "in": 0, "id": edge.get('object_entity_id'), "causal_score": 0}
            
            nodes_flow[sub]["out"] += 1
            nodes_flow[obj]["in"] += 1

            if any(v in rel for v in upstream_verbs):
                nodes_flow[sub]["causal_score"] += 2
            if any(v in rel for v in downstream_verbs):
                nodes_flow[obj]["causal_score"] -= 1

        upstream = [name for name, d in nodes_flow.items() 
                   if (d['out'] > 0 and d['in'] == 0) or d['causal_score'] >= 1]
        
        downstream = [name for name, d in nodes_flow.items() 
                     if (d['in'] > 0 and d['out'] == 0) or d['causal_score'] <= 0]

        # 4. ✅ บันทึกบทบาทลง res_entity_map (หรือ core_entities ตามสถานการณ์) แบบ Batch
        entity_updates = []
        for name, data in nodes_flow.items():
            current_role = "mechanism"
            if name in upstream: current_role = "upstream"
            elif name in downstream: current_role = "outcome"
            entity_updates.append((current_role, data['id']))

        if entity_updates:
            try:
                await self.repo.knowledge.bulk_update_entity_category(entity_updates)
            except Exception as e:
                logger.error(f"❌ ไม่สามารถบันทึกบทบาทแบบกลุ่มได้: {e}")

        # 5. ✅ บันทึกหลักฐานลง kg_evidence แบบ Batch (Optimized)
        evidence_data = []
        for edge in causal_data:
            if edge.get('raw_evidence') and edge.get('id'):
                evidence_data.append((
                    edge.get('id'),
                    edge.get('raw_evidence'),
                    edge.get('chunk_id', 0)
                ))
        
        if evidence_data:
            try:
                # แบ่งบันทึกเป็นชุดละ 500 รายการเพื่อความเสถียร
                for i in range(0, len(evidence_data), 500):
                    batch = evidence_data[i : i + 500]
                    await self.repo.knowledge.bulk_insert_kg_evidence(batch)
                evidence_count = len(evidence_data)
            except Exception as e:
                logger.error(f"❌ ไม่สามารถบันทึกหลักฐานแบบกลุ่มได้: {e}")
                evidence_count = 0
        else:
            evidence_count = 0

        logger.info(f"✅ [GraphService] วิเคราะห์เสร็จสมบูรณ์ (Parallel Batch): พบต้นน้ำ {len(upstream)}, ปลายน้ำ {len(downstream)}, บันทึกหลักฐาน {evidence_count} รายการ")
        return {"upstream": upstream, "downstream": downstream}

    def export_data(self, project_id: int):
        """ดึงข้อมูลโดยใช้ Repo (v.5.2) แทนการ Query ตรง"""
        # ใช้ get_causal_chain ที่เราเติมไปใน SynthesisRepository
        data = self.repo.get_causal_chain([project_id])
        
        # แปลงรูปแบบให้เข้ากับ Code Export เดิม (Neo4j)
        nodes = []
        edges = []
        seen_nodes = set()

        for item in data:
            # เก็บโหนดที่ไม่ซ้ำ
            if item['subject'] not in seen_nodes:
                nodes.append((len(seen_nodes), item['subject'], "Uncategorized"))
                seen_nodes.add(item['subject'])
            
            # จัดรูปแบบ Edges (v.5.2 Schema)
            edges.append((
                item['subject'], 
                item['object'], 
                item['relation'], 
                "", # note
                item.get('source_id', 1), 
                "verified"
            ))
            
        return {"nodes": nodes, "edges": edges}

def run_export():
    gs = GraphService()
    
    # 1. สร้างไฟล์ CSV
    print("📊 กำลังสร้างไฟล์ CSV...")
    n_path, e_path = gs.generate_csv_files("nodes.csv", "edges.csv") 
    print(f"📍 บันทึก CSV Nodes ที่: {n_path}")
    print(f"📍 บันทึก CSV Edges ที่: {e_path}")
    
    # 2. สร้างไฟล์ Cypher
    print("📝 กำลังสร้างไฟล์ Cypher Script...")
    queries = gs.generate_cypher_queries()
    cypher_filename = "import_to_neo4j.cypher"
    with open(cypher_filename, "w", encoding="utf-8") as f:
        f.write("\n".join(queries))
    print(f"📍 บันทึก Cypher ที่: {os.path.abspath(cypher_filename)}")
    
    print("\n✅ เสร็จสมบูรณ์! ตรวจสอบไฟล์ได้ตาม Path ด้านบนครับ")

if __name__ == "__main__":
    run_export()