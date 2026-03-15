import logging
import re
import asyncio
from typing import Any, Optional

logger = logging.getLogger("StatsStorage")

class StatsStorage:
    """
    [Layer 1: Database Access - Stats Module]
    จัดการการจัดเก็บข้อมูลสถิติ พร้อมระบบ Auto-Cleaning และ Normalization
    """

    def __init__(self, db_manager, user_id: int = None):
        self.db = db_manager
        self.user_id = user_id

    def _get_conn(self):
        return self.db.get_connection(user_id=self.user_id)

    async def save_experimental_context(self, source_id: int, kg_id: int, 
                                      sample_size: Any, p_value: Any, 
                                      statistical_method: str = None, 
                                      control_condition: str = None, 
                                      treatment_entity_id: int = None):
        """บันทึกข้อมูลสถิติโดยทำความสะอาดข้อมูลก่อนลง DB"""
        
        query = """
            INSERT OR IGNORE INTO res_experimental_context (
                source_id, kg_id, treatment_entity_id, 
                sample_size, p_value, statistical_method, control_condition
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        
        # 1. ทำความสะอาดข้อมูล (Cleaning)
        n_val = self._clean_int(sample_size)
        p_val = self._clean_p_value(p_value)

        try:
            def _run():
                with self._get_conn() as conn:
                    conn.execute(query, (
                        source_id, kg_id, treatment_entity_id, 
                        n_val, p_val, statistical_method, control_condition
                    ))
                    conn.commit()
            
            await asyncio.to_thread(_run)
            
            if p_val is not None:
                logger.debug(f"📊 [Stats Normalized] SRO {kg_id}: p={p_val}")
                
        except Exception as e:
            logger.error(f"❌ save_experimental_context Error: {e}")

    def _clean_int(self, value: Any) -> Optional[int]:
        """สกัดตัวเลขจำนวนเต็มออกจากข้อความ (เช่น 'n=12' -> 12)"""
        if value is None: return None
        try:
            if isinstance(value, (int, float)): return int(value)
            match = re.search(r'\d+', str(value).replace(',', ''))
            return int(match.group()) if match else None
        except: return None

    def _clean_p_value(self, value: Any) -> Optional[float]:
        """แปลงค่า p-value ให้เป็นตัวเลขมาตรฐาน (เช่น 'significant' -> 0.05)"""
        if value is None: return None
        if isinstance(value, (int, float)): return float(value)
        
        val_str = str(value).lower().strip()
        try:
            # ตรรกะตาม Blueprint Cycle 2
            if "not significant" in val_str or "ns" == val_str: return 1.0
            if "significant" in val_str: return 0.05
            
            # ดึงทศนิยม (เช่น 'p < 0.001' -> 0.001)
            match = re.search(r'0\.\d+', val_str)
            if match: return float(match.group())
            
            # กรณีเลขทศนิยมแบบไม่มี 0 นำหน้า (เช่น '.01' -> 0.01)
            match = re.search(r'\.\d+', val_str)
            if match: return float("0" + match.group())
            
            return None
        except: return None