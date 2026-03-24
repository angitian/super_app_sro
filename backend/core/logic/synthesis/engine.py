import json
import asyncio
from typing import List, Any, Dict
from backend.core.database.repository import MasterRepository
# หมายเหตุ: ตรวจสอบว่า ProjectContext ถูกนิยามไว้ในที่ที่ถูกต้องหรือใช้ SimpleNamespace แทน
from backend.plugins.research.prompts import ANALYSIS_PROMPT, SYNTHESIS_PROMPT
from backend.core.logic.utils.logger_config import setup_custom_logger

logger = setup_custom_logger("SynthesisEngine")

class SynthesisEngine:
    def __init__(self, repo: MasterRepository, ai_service: Any):
        """
        [v.5.8 Industrial Synthesis] 
        เชื่อมต่อท่อ Insight และ Knowledge เพื่อสร้างรายงานสรุป
        """
        self.repo = repo
        self.ai = ai_service
        self.semaphore = asyncio.Semaphore(5)

    async def synthesize_for_project(self, pipeline_ctx: Any):
        """
        🧠 [Phase 5.1] เริ่มการสังเคราะห์ระดับสูง
        """
        # ดึงค่าจาก Object ที่ Engine ส่งมา
        project_id = pipeline_ctx.project_id
        logger.info(f"🧠 [Synthesis] เริ่มการสังเคราะห์ระดับสูงสำหรับ Project ID: {project_id}")

        # 1. 🔗 ดึงข้อมูลพื้นฐาน (Causal Chain) และ ข้อมูลกลุ่ม (Clusters/Roles)
        knowledge_base = await self.repo.knowledge.get_causal_chain(project_id)
        
        # 🛠️ [จุดแก้สำคัญ 1] ดึงข้อมูลที่วิเคราะห์ไว้จาก Phase 3.4/3.5
        # เพื่อนำมาเติมในรายงานส่วนที่ยังเป็น Unknown
        clusters = await self.repo.insight.get_project_clusters(project_id)
        causal_roles = await self.repo.insight.get_entity_causal_roles(project_id)
        
        if not knowledge_base:
            logger.warning("⏭️ ไม่พบข้อมูล SRO")
            return

        # 2. เตรียมข้อมูล (Format ข้อมูลเข้าสู่ Context ของ AI)
        knowledge_text = self._format_knowledge_for_ai(knowledge_base)
        cluster_context = self._format_clusters_for_ai(clusters, causal_roles)
        
        try:
            # 3. 🤖 เรียก AI เพื่อสังเคราะห์ภาพรวม (Executive Report)
            response_text, usage = await self.ai.process_with_prompt(
                system_prompt=ANALYSIS_PROMPT.format(
                    knowledge=knowledge_text,
                    clusters=cluster_context, # ✅ ส่งข้อมูลกลุ่มเข้าไปให้ AI เห็นภาพรวม
                    query="วิเคราะห์ปัจจัยขับเคลื่อนหลัก (Key Drivers) และผลลัพธ์ (Outcomes)"
                ),
                user_content="สรุปกลไกเชิงระบบและคำแนะนำเชิงกลยุทธ์",
                is_json=False
            )

            if not response_text: return

            # 4. 📊 Log Usage
            if usage:
                await self.repo.governance.log_usage(project_id, usage, "decision_synthesis")

            # 5. 💾 บันทึกผลลัพธ์ลง DB แบบแยก Topic (เพื่อให้รายงานดึงค่าได้ถูกจุด)
            
            # 5.1 บันทึกรายงานภาพรวม
            scores = [float(i.get('reliability_score') or i.get('confidence_score') or 0.85) for i in knowledge_base]
            avg_conf = sum(scores) / len(scores) if scores else 0.85

            await self.repo.insight.save_synthesis_result(
                project_id=project_id,
                topic="Executive Intelligence Report",
                summary=response_text,
                meta_confidence=avg_conf,
                synthesis_strategy="causal_logic"
            )

            # 🛠️ [จุดแก้สำคัญ 2] บันทึกข้อมูลแยก Topic เพื่อให้ Key Driver/Outcome ไม่เป็น 0
            if clusters or causal_roles:
                await self._save_specific_insights(project_id, clusters, causal_roles)

            logger.info(f"✅ [Success] บันทึกผลการสังเคราะห์และ Cluster Insights เรียบร้อย")

        except Exception as e:
            logger.error(f"❌ Synthesis Engine Error: {str(e)}", exc_info=True)

    # 🛠️ ฟังก์ชันช่วยเหลือที่ต้องเพิ่ม
    def _format_clusters_for_ai(self, clusters: List[dict], roles: List[dict]) -> str:
        """แปลงกลุ่มความรู้เป็นข้อความให้ AI เข้าใจโครงสร้างกราฟ"""
        up = [r['name'] for r in roles if r['role'] == 'upstream']
        down = [r['name'] for r in roles if r['role'] == 'outcome']
        
        text = f"Key Drivers Identified: {', '.join(up) if up else 'N/A'}\n"
        text += f"Primary Outcomes Identified: {', '.join(down) if down else 'N/A'}\n"
        
        if clusters:
            text += "\nDetected Knowledge Clusters:\n"
            for c in clusters:
                text += f"- {c.get('cluster_name')}: {c.get('members')}\n"
        return text

    async def _save_specific_insights(self, project_id: int, clusters: List[dict], roles: List[dict]):
        """บันทึก Insight แยกหัวข้อเพื่อให้ Reporter ดึงข้อมูลไปแสดงผลได้"""
        up = [r['name'] for r in roles if r['role'] == 'upstream']
        down = [r['name'] for r in roles if r['role'] == 'outcome']

        # บันทึก Key Drivers
        if up:
            await self.repo.insight.save_synthesis_result(
                project_id=project_id,
                topic="Cluster: Key Drivers",
                summary=f"พบความเชื่อมโยงในกลุ่ม Key Drivers: {', '.join(up)}",
                meta_confidence=0.95,
                synthesis_strategy="graph_centrality"
            )

        # บันทึก Primary Outcomes
        if down:
            await self.repo.insight.save_synthesis_result(
                project_id=project_id,
                topic="Cluster: Primary Outcomes",
                summary=f"พบความเชื่อมโยงในกลุ่ม Primary Outcomes: {', '.join(down)}",
                meta_confidence=0.95,
                synthesis_strategy="graph_causality"
            )
            
    def _format_knowledge_for_ai(self, kb: List[dict]) -> str:
        """
        [v.5.9.1 Fixed] แปลง SRO เป็น Text 
        แก้ไข Key ให้ตรงกับฐานข้อมูล (subject_name, object_name)
        """
        lines = []
        for item in kb:
            # ✅ แก้ไขจาก 'subject' เป็น 'subject_name' และ 'object' เป็น 'object_name'
            subj = item.get('subject_name') or item.get('subject') or "Unknown Entity"
            obj = item.get('object_name') or item.get('object') or "Unknown Entity"
            rel = item.get('relation') or "relates to"
            conf = item.get('confidence_score', 0.85)
            
            # ตรวจสอบเผื่อกรณี p_value และ sample_size หลุดมาด้วยเพื่อเพิ่มน้ำหนักให้ AI
            stats_info = ""
            if item.get('p_value') is not None:
                stats_info = f" [p={item.get('p_value')}, n={item.get('sample_size', 'N/A')}]"

            line = f"- {subj} --({rel})--> {obj} (Conf: {conf:.2f}){stats_info}"
            lines.append(line)
            
        return "\n".join(lines)