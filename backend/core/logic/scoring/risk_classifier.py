# backend/core/logic/scoring/risk_classifier.py

import re
import logging
from typing import Any

logger = logging.getLogger("RiskClassifier")

class RiskClassifier:
    def __init__(self, repo=None, ai_service=None):
        """
        [v.5.2] รองรับการรับ repo และ ai_service เพื่อบันทึกผลลง DB
        """
        self.repo = repo
        self.ai_service = ai_service

    async def classify_risks_for_project(self, ctx_obj: Any):
        # 2. ดึง project_id ออกมาจาก ctx_obj ที่ส่งมาจาก engine.py
        project_id = ctx_obj.project_id
        
        logger.info(f"⚖️ [Phase 4.3] เริ่มการประเมินความเสี่ยงขนานสำหรับ Project ID: {project_id}")
        
        # 1. ดึง SRO ทั้งหมด
        sro_list = await self.repo.knowledge.get_causal_chain(project_id)
        
        # กรองเฉพาะตัวที่ยังไม่มีคะแนนหรือยังไม่ได้ประเมิน (Resume Support)
        # เราจะถือว่าถ้า confidence_score คือ 0.8 (default) หรือ NULL คือยังไม่ได้ประเมินเชิงลึก
        pending_sros = [s for s in sro_list if s.get('confidence_score') is None or s.get('confidence_score') == 0.8]
        
        if not pending_sros:
            logger.info("✅ ทุกรายการถูกประเมินความเสี่ยงเรียบร้อยแล้ว (Skip)")
            return

        import asyncio
        semaphore = asyncio.Semaphore(15) # ทำงานพร้อมกัน 15 ท่อ
        batch_updates = []
        batch_size = 100
        total = len(pending_sros)
        processed = 0

        async def process_task(sro):
            nonlocal processed
            async with semaphore:
                evidence_text = sro.get('raw_evidence', '') 
                confidence = self.calculate_confidence(sro, evidence_text)
                risk_level = self.classify_by_score(confidence)
                direction = sro.get('causal_direction', '0')
                if direction in ['0', 'neutral', None]:
                    direction = self._infer_direction(sro.get('relation', ''))
                
                # เก็บเข้าบัฟเฟอร์ (Scoring, Risk, Direction, ID)
                batch_updates.append((confidence, risk_level, direction, sro['id']))
                
                # ถ้าบัฟเฟอร์เต็ม ให้บันทึก (Incremental Batch Commit)
                if len(batch_updates) >= batch_size:
                    to_save = list(batch_updates)
                    batch_updates.clear()
                    await self.repo.knowledge.bulk_update_sro_intelligence(to_save)
                
                processed += 1
                if processed % 100 == 0:
                    logger.info(f"⚖️ กำลังประเมินความเสี่ยง... {processed}/{total} ({int(processed/total*100)}%)")

        # สร้างท่อทำงานขนาน
        tasks = [process_task(s) for s in pending_sros]
        await asyncio.gather(*tasks)

        # บันทึกส่วนที่เหลือ
        if batch_updates:
            await self.repo.knowledge.bulk_update_sro_intelligence(batch_updates)

        logger.info(f"✅ ประเมินความเสี่ยงเสร็จสิ้นทุกลำดับ: {total} รายการ (Super Parallel)")

    def calculate_confidence(self, sro_data: dict, raw_text: str) -> float:
        """
        [v.5.9.3] อัปเกรดการคำนวณคะแนนโดยใช้ข้อมูลสถิติจริง (Quantitative Scoring)
        """
        score = 0.5
        raw_lower = raw_text.lower() if raw_text else ""
        
        # ✅ 1. ตรวจสอบค่า P-Value (จาก DB โดยตรง)
        p_val = sro_data.get('p_value')
        if p_val is not None:
            if p_val < 0.01: score += 0.25  # มีนัยสำคัญสูงมาก
            elif p_val < 0.05: score += 0.15 # มีนัยสำคัญ
            elif p_val > 0.1: score -= 0.2   # ไม่มีความแตกต่างทางสถิติ

        # ✅ 2. ตรวจสอบ Sample Size (n) - ยิ่งเยอะยิ่งน่าเชื่อถือ
        n_val = sro_data.get('sample_size')
        if n_val is not None:
            if n_val >= 30: score += 0.15   # กลุ่มตัวอย่างขนาดใหญ่
            elif n_val >= 10: score += 0.10
            elif n_val < 5: score -= 0.10   # กลุ่มตัวอย่างน้อยเกินไป

        # 🔴 3. [Penalty] การใช้สรรพนาม (เหมือนเดิม)
        sub = str(sro_data.get('subject_name', '')).lower()
        obj = str(sro_data.get('object_name', '')).lower()
        pronouns = {"it", "they", "this", "these", "those", "that", "which"}
        if sub in pronouns or obj in pronouns:
            score -= 0.35 

        # 🟢 4. [Bonus] Impact Factor (ถ้ามีข้อมูล Metadata)
        if sro_data.get('journal_impact_factor'):
            score += 0.05

        return min(max(score, 0.0), 1.0)

    def classify_by_score(self, confidence: float) -> str:
        if confidence >= 0.75: return "low"
        elif confidence >= 0.45: return "medium"
        return "high"

    def _infer_direction(self, relation: str) -> str:
        """ช่วยระบุทิศทาง Upstream/Downstream เบื้องต้นจากคำกริยา"""
        rel = relation.lower()
        if any(x in rel for x in ["increase", "promote", "stimulate", "cause"]): return "upstream"
        if any(x in rel for x in ["affected by", "result of", "measured"]): return "downstream"
        return "neutral"