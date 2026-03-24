import logging
from typing import List, Dict, Any
# ไม่ต้อง import get_connection แล้ว เพราะเราจะใช้ผ่าน Repository

logger = logging.getLogger("ClusteringMapper")

class ClusteringMapper:
    def __init__(self, repo=None, ai_service=None):
        self.repo = repo
        self.ai_service = ai_service

    async def map_clusters_for_project(self, pipeline_ctx: Any):
        """🚀 [Phase 4.5] วิเคราะห์กลุ่มก้อนความรู้และสร้าง Topic สรุป"""
        project_id = pipeline_ctx.project_id # ดึงค่าจาก Object ที่ส่งมา
        logger.info(f"📦 [Clustering] เริ่มวิเคราะห์ความสัมพันธ์เชิงหัวข้อสำหรับ Project: {project_id}")
        
        # 1. 🔗 ดึงข้อมูลจากท่อ Knowledge
        causal_data = await self.repo.knowledge.get_causal_chain(project_id)
        
        if not causal_data:
            logger.info("ℹ️ ไม่พบข้อมูล SRO สำหรับจัดกลุ่ม")
            return

        try:
            # 2. กระบวนการจัดกลุ่ม Topic
            topics = self._group_by_causal_role(causal_data)
            
            # 3. 💾 บันทึกผลผ่านท่อ Insight (.insight)
            for topic_name, entities in topics.items():
                # เตรียมข้อความสรุปเบื้องต้นสำหรับกลุ่มนี้
                summary_content = f"พบความเชื่อมโยงในกลุ่ม {topic_name}: {', '.join(entities[:10])}"
                
                # ✅ แก้ไขการเรียกใช้: ต้องผ่าน .insight และส่งพารามิเตอร์ 3 ตัว (id, topic, summary)
                await self.repo.insight.save_synthesis_result(
                    project_id=project_id,
                    topic=f"Cluster: {topic_name}",
                    summary=summary_content
                )
            
            logger.info(f"✅ [Clustering] สร้างหัวข้อสังเคราะห์สำเร็จ {len(topics)} หัวข้อ")

        except Exception as e:
            logger.error(f"❌ map_related_insights Error: {e}", exc_info=True)

    def _group_by_causal_role(self, causal_data: List[Dict]) -> Dict[str, List[str]]:
        """จัดกลุ่ม Entity ตามบทบาทเชิงเหตุผล"""
        groups = {"Key Drivers": [], "Primary Outcomes": [], "Intermediary Mechanisms": []}
        
        for edge in causal_data:
            # ✅ แก้ไข: ใช้ชื่อ Key 'subject' และ 'object' ให้ตรงกับ Database
            sub_name = edge.get('subject') or "Unknown"
            obj_name = edge.get('object') or "Unknown"
            
            if sub_name not in groups["Key Drivers"]:
                groups["Key Drivers"].append(sub_name)
            if obj_name not in groups["Primary Outcomes"]:
                groups["Primary Outcomes"].append(obj_name)
                
        return {k: v for k, v in groups.items() if v}