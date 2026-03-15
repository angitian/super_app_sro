import logging
import sqlite3
import os
from typing import List, Dict, Any
from backend.core.database.repository import MasterRepository

logger = logging.getLogger("SynthesisReporter")

class SynthesisReporter:
    def __init__(self, repo: "MasterRepository"):
        self.repo = repo

    def get_project_report(self, context):
        """ดึงผลการสังเคราะห์จากตาราง synthesis_results (v.5.8 Fixed)"""
        # ตรวจสอบหา project_id ให้ชัวร์
        p_id = context.project_id if hasattr(context, 'project_id') else context
        
        # ✅ SQL Query: ตรวจสอบว่ามีคอลัมน์เหล่านี้ในตาราง synthesis_results จริง
        query = """
            SELECT 
                insight_topic,
                summary_text, 
                meta_confidence,
                synthesis_strategy, 
                created_at
            FROM synthesis_results 
            WHERE project_id = ?
            ORDER BY created_at DESC;
        """
        
        try:
            # ใช้การจัดการ Connection ที่ปลอดภัย
            with self.repo._get_conn() as conn:
                #conn.row_factory = sqlite3.Row 
                results = conn.execute(query, (p_id,)).fetchall()
                
                # แปลง Row เป็น List of Dict เพื่อให้ง่ายต่อการดักจับค่า None ในภายหลัง
                return [dict(row) for row in results]
        except Exception as e:
            logger.error(f"❌ get_project_report Error: {e}")
            return []

    def export_to_markdown(self, filename: str, context: Any):
        """สร้างรายงาน Markdown จากข้อมูลที่มีอยู่ในตาราง Insights"""
        p_id = context.project_id if hasattr(context, 'project_id') else context
        if not filename:
            filename = f"research_report_proj_{p_id}.md"

        insights = self.get_project_report(context)
        
        if not insights:
            logger.warning(f"⚠️ ไม่พบข้อมูลการสังเคราะห์สำหรับ Project ID: {p_id}")
            return

        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(f"# 🧬 Research Intelligence Report\n")
                f.write(f"**Project ID:** {p_id} | **Status:** synthesis_completed\n\n")
                f.write("---\n\n")

                for ins in insights:
                    f.write(f"## 💡 Key Insight: {ins.get('insight_topic', 'General Insight')}\n")
                    
                    # 1. ✅ ดักจับค่า None เพื่อป้องกัน Error NoneType * int (ใช้ .get ปลอดภัยกว่า)
                    conf_raw = ins.get('meta_confidence')
                    conf_val = conf_raw if conf_raw is not None else 0.0
                    
                    # 2. ✅ ดักจับค่า Strategy ป้องกันกรณีเป็น None
                    strategy = ins.get('synthesis_strategy', 'Standard Synthesis')
                    
                    f.write(f"**Confidence:** {conf_val*100:.1f}% | **Strategy:** {strategy}\n\n")
                    
                    # 3. ✅ ใช้ summary_text ตามที่ SELECT มาจาก DB และดักค่าว่าง
                    analysis_text = ins.get('summary_text', 'No analysis available for this insight.')
                    
                    f.write(f"### 🧠 Analysis & Strategy\n{analysis_text}\n\n")
                    f.write(f"\n---\n\n")

            logger.info(f"✅ [Report Created] {os.path.abspath(filename)}")
        except Exception as e:
            logger.error(f"❌ Failed to write Markdown file: {e}", exc_info=True)