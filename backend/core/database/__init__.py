# backend/core/database/repository/__init__.py

from backend.core.database.repository.storage import StorageRepository
from backend.core.database.repository.knowledge import KnowledgeRepository
from backend.core.database.repository.insight import InsightRepository
from backend.core.database.repository.governance import GovernanceRepository

class MasterRepository:
    def __init__(self, db_manager):
        # 🔗 เชื่อมต่อท่อส่งข้อมูลทั้ง 4 สาย
        self.storage = StorageRepository(db_manager)
        self.knowledge = KnowledgeRepository(db_manager)
        self.insight = InsightRepository(db_manager)
        self.governance = GovernanceRepository(db_manager)