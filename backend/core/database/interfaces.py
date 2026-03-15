from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class IRepository(ABC):
    """
    🛡️ Master Interface สำหรับ Repository
    กำหนดมาตรฐานเพื่อให้ทั้งระบบเรียกใช้งานได้เหมือนกัน ไม่ว่าเบื้องหลังจะเป็น DB จริงหรือ Mock
    """
    
    @abstractmethod
    def get_connection(self):
        """ส่งคืน Database Connection"""
        pass

    @abstractmethod
    async def save_usage(self, project_id: int, usage_data: Dict):
        """บันทึกการใช้ Token (Governance)"""
        pass

class IStorageRepository(ABC):
    """สัญญาสำหรับท่อ Storage (การจัดการไฟล์และ Chunk)"""
    @abstractmethod
    async def save_source(self, job_data: Dict) -> int: pass
    
    @abstractmethod
    async def get_pending_chunks(self, project_id: int) -> List[Dict]: pass
    
    @abstractmethod
    async def update_chunk_status(self, chunk_id: int, status: str): pass

class IKnowledgeRepository(ABC):
    """สัญญาสำหรับท่อ Knowledge (SRO และ Entity)"""
    @abstractmethod
    async def find_or_create_entity(self, name: str, category: str) -> int: pass
    
    @abstractmethod
    async def save_sro_batch(self, project_id: int, sro_list: List[Dict]): pass
    
    @abstractmethod
    async def merge_entities(self, source_id: int, target_id: int): pass