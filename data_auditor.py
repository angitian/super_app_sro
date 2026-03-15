import os
import json
import logging
from datetime import datetime
from backend.core.database.connection import db_manager

class DataAuditor:
    def __init__(self, user_id: int):
        self.user_id = user_id
        self.report_dir = "data/reports"
        os.makedirs(self.report_dir, exist_ok=True)

    def audit_project_integrity(self, project_id: int):
        """ตรวจสอบความสมบูรณ์ของข้อมูลใน Project"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "project_id": project_id,
            "user_id": self.user_id,
            "summary": {},
            "issues": []
        }

        with db_manager.get_connection(user_id=self.user_id) as conn:
            # 1. ตรวจสอบจำนวน Chunk ที่ประมวลผลเทียบกับทั้งหมด
            source_row = conn.execute(
                "SELECT id, filename, total_chunks, processed_chunks, status FROM sources WHERE project_id = ?",
                (project_id,)
            ).fetchone()
            
            if source_row:
                report["summary"]["source_status"] = source_row['status']
                if source_row['processed_chunks'] < source_row['total_chunks']:
                    report["issues"].append(f"⚠️ ไฟล์ {source_row['filename']} ประมวลผลไม่ครบ ({source_row['processed_chunks']}/{source_row['total_chunks']})")

            # 2. ตรวจสอบความสมบูรณ์ของ Knowledge Graph
            sro_count = conn.execute(
                "SELECT COUNT(*) as cnt FROM knowledge_graph WHERE project_id = ?",
                (project_id,)
            ).fetchone()['cnt']
            report["summary"]["total_sros"] = sro_count

            # 3. ตรวจสอบค่าสถิติที่หายไป (p-value / sample size)
            missing_stats = conn.execute("""
                SELECT kg.relation, s.standard_name as subject 
                FROM knowledge_graph kg
                JOIN core_entities s ON kg.subject_entity_id = s.id
                LEFT JOIN res_experimental_context rec ON kg.id = rec.kg_id
                WHERE rec.kg_id IS NULL AND kg.project_id = ?
            """, (project_id,)).fetchall()
            
            if missing_stats:
                report["issues"].append(f"🔍 พบ {len(missing_stats)} SROs ที่ไม่มีข้อมูลสถิติ (Experimental Context)")

        return report

    def export_to_markdown(self, report: dict):
        """Export เป็น Markdown เพื่อให้ AI (เช่น Gemini/Claude) อ่านง่าย"""
        filename = f"{self.report_dir}/audit_user_{self.user_id}_proj_{report['project_id']}.md"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(f"# 📊 Data Integrity Report\n\n")
            f.write(f"- **User ID:** {report['user_id']}\n")
            f.write(f"- **Project ID:** {report['project_id']}\n")
            f.write(f"- **Scan Time:** {report['timestamp']}\n\n")
            
            f.write(f"## 📈 Summary\n")
            for k, v in report['summary'].items():
                f.write(f"- **{k}:** {v}\n")
            
            f.write(f"\n## ⚠️ Issues Identified\n")
            if not report['issues']:
                f.write("- ✅ ไม่พบปัญหาด้านโครงสร้างข้อมูล\n")
            for issue in report['issues']:
                f.write(f"- {issue}\n")
        
        print(f"✅ Exported Markdown to: {filename}")

# --- วิธีใช้งาน ---
if __name__ == "__main__":
    auditor = DataAuditor(user_id=1)
    results = auditor.audit_project_integrity(project_id=1)
    auditor.export_to_markdown(results)