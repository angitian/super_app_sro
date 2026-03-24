import asyncio
import logging
import yaml
import os
from typing import List, Dict, Any

# ✅ ปรับการ Import ให้ตรงกับโครงสร้าง v.5.8
# หมายเหตุ: หากยังไม่ใช้ Interface จริงในตอนนี้ ให้ใช้ Type Hint เป็น Any ไปก่อนได้
logger = logging.getLogger("EntityEmbedder")

class EntityEmbedder:
    def __init__(self, repo: Any, ai_service: Any, config_path: str = "configs/core_settings.yaml"):
        """
        [v.5.8 Industrial Worker] 
        รับหน้าที่ทำ Vector Embeddings ให้กับ Entity ที่สกัดได้
        """
        self.repo = repo
        self.ai_service = ai_service
        
        # ⚙️ Load Config (ถ้าไม่มีไฟล์ให้ใช้ค่า Default)
        self.config = self._load_config(config_path)
        
        # 🚩 Feature Flags
        self.db_enabled = self.config.get('features', {}).get('enable_database', True)
        self.batch_size = self.config.get('embedder', {}).get('batch_size', 100)

    def _load_config(self, path: str) -> Dict:
        if not os.path.exists(path):
            return {"features": {"enable_database": True}, "embedder": {"batch_size": 100}}
        try:
            with open(path, 'r') as f:
                return yaml.safe_load(f)
        except:
            return {"features": {"enable_database": True}}

    async def generate_embeddings_for_project(self, context: Any):
        # ดึงค่า project_id จาก context (SimpleNamespace) ที่ส่งมาจาก Engine
        project_id = context.project_id
        """
        [The Vector Loop] 
        กวาด Entity ที่ยังไม่มี Embedding มาทำเป็น Batch
        """
        if not self.db_enabled:
            logger.warning("🛡️ [Refactoring Mode] Database bypass active")
            return

        try:
            # 🔄 ดึงข้อมูลผ่าน InsightRepository (ท่อ .insight)
            # ต้องมั่นใจว่าใน InsightRepository มีฟังก์ชัน get_pending_embedding_entities
            pending_entities = await self.repo.insight.get_pending_embedding_entities(project_id)
            
            if not pending_entities:
                logger.info(f"✨ Project {project_id}: ไม่มี Entity ที่ต้องทำ Embedding เพิ่ม")
                return

            logger.info(f"🔮 เริ่มทำ Embedding ให้ {len(pending_entities)} รายการ (Batch Size: {self.batch_size})")

            # แบ่ง Batch ทำงาน (ป้องกัน API Timeout และประหยัด Memory)
            for i in range(0, len(pending_entities), self.batch_size):
                batch = pending_entities[i:i + self.batch_size]
                await self._process_batch(batch, project_id)

        except Exception as e:
            logger.error(f"🚨 process_pending_entities Error: {e}")

    async def _process_batch(self, entity_batch: List[Dict], project_id: int):
        """ส่งไป AI และบันทึกกลับลง KnowledgeRepository"""
        try:
            # 1. เตรียมข้อความ (Format: "Category: Name")
            texts = [f"{e.get('category', 'General')}: {e['standard_name']}" for e in entity_batch]
            
            # 2. เรียก AI Service (เรียกใช้ฟังก์ชัน get_embedding_batch ที่เราสร้างไว้ใน base_service)
            vectors = await self.ai_service.get_embedding_batch(texts)
            
            if vectors and len(vectors) == len(entity_batch):
                # 3. บันทึกผ่าน KnowledgeRepository (ท่อ .knowledge)
                # ต้องสร้างฟังก์ชัน update_entity_embeddings ใน KnowledgeRepository ด้วย
                await self.repo.knowledge.update_entity_embeddings(
                    entity_ids=[e['id'] for e in entity_batch],
                    vectors=vectors
                )
                logger.info(f"✅ บันทึก Batch ({len(entity_batch)} รายการ) ลงฐานข้อมูลสำเร็จ")
            else:
                logger.error("❌ ข้อมูล Vector ที่ได้จาก AI ไม่ครบถ้วนหรือว่างเปล่า")
                
        except Exception as e:
            logger.error(f"❌ Batch Embedding Error: {e}")