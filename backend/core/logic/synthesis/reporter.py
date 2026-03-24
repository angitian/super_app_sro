import logging
import sqlite3
import os
from typing import List, Dict, Any

logger = logging.getLogger("SynthesisReporter")

class SynthesisReporter:
    def __init__(self, repo: Any):
        # มั่นใจว่ารับ Repository มาเก็บไว้
        self.repo = repo

    def get_project_report(self, pipeline_ctx):
        p_id = pipeline_ctx.project_id
        
        # แก้ไข Query ให้ตรงกับ Schema จริงใน DB
        query = """
            SELECT 
                insight_topic,     -- ใน DB ชื่อนี้
                summary_text,      -- ใน DB ชื่อนี้ (ไม่ใช่ summary)
                meta_confidence,
                synthesis_strategy
            FROM synthesis_results 
            WHERE project_id = ?
            ORDER BY created_at DESC;
        """
        
        try:
            with self.repo.get_connection() as conn:
                cursor = conn.execute(query, (p_id,))
                columns = [column[0] for column in cursor.description]
                
                results = []
                for row in cursor.fetchall():
                    results.append(dict(zip(columns, row)))
                
                return results
        except Exception as e:
            logger.error(f"❌ get_project_report Error: {e}")
            return []

    async def create_report_for_project(self, pipeline_ctx: Any) -> str:
        """
        📊 [Phase 5.2] ประกอบร่างข้อมูล Insight เป็นเนื้อหารายงาน Markdown
        """
        p_id = pipeline_ctx.project_id
        logger.info(f"📊 [Reporter] กำลังจัดทำรายงานฉบับสมบูรณ์สำหรับ Project ID: {p_id}")

        # ดึงข้อมูลจากฐานข้อมูล
        insights = self.get_project_report(pipeline_ctx)
        
        if not insights:
            logger.warning(f"⚠️ ไม่พบข้อมูลการสังเคราะห์สำหรับ Project ID: {p_id} (ตรวจสอบตาราง synthesis_results)")
            return f"# Research Intelligence Report\n\n**Project ID:** {p_id}\n\n**Status:** No synthesis data found in database."

        # สร้างเนื้อหารายงาน
        lines = []
        lines.append(f"# 🧬 Research Intelligence Report\n")
        lines.append(f"**Project ID:** {p_id} | **Status:** synthesis_completed\n\n")
        lines.append("---\n\n")

        for ins in insights:
            # เปลี่ยน Key ให้ตรงกับที่ SELECT มา
            topic = ins.get('insight_topic', 'General Insight') 
            lines.append(f"## 💡 Key Insight: {topic}\n")
            
            conf_raw = ins.get('meta_confidence')
            conf_val = float(conf_raw) if conf_raw is not None else 0.0
            strategy = ins.get('synthesis_strategy', 'Standard Synthesis')
            
            lines.append(f"**Confidence:** {conf_val*100:.1f}% | **Strategy:** {strategy}\n\n")
            
            # เปลี่ยน Key ให้ตรงกับที่ SELECT มา
            analysis_text = ins.get('summary_text', 'No analysis available.')
            lines.append(f"### 🧠 Analysis & Strategy\n{analysis_text}\n\n")
            lines.append("---\n\n")

        return "".join(lines)