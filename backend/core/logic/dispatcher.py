import logging
import importlib
from typing import Dict, Any
from backend.core.database.repository import MasterRepository
from backend.core.logic.storage.handler import StorageHandler

logger = logging.getLogger("CentralDispatcher")

class Dispatcher:
    """
    Dispatcher v.5.2 (Enterprise Standard)
    ทำหน้าที่เป็นจราจรกลาง: คุม Permission -> จัดการ Storage -> สั่ง Plugin ทำงาน
    """
    def __init__(self, db_connection_pool):
        # ✅ สร้าง Repo และ StorageHandler ครั้งเดียว (Singleton Pattern)
        self.repo = MasterRepository(db_connection_pool)
        self.storage = StorageHandler(self.repo)
        
        # Mapping Plugin ไปยัง Class จริง (รองรับการขยายตัวในอนาคต)
        self.plugin_map = {
            "paper_research": "backend.plugins.research.extractor.ResearchExtractor",
            "kru_skill_analytics": "backend.plugins.kru.mock_validator.KruMockValidator",
            "news_intelligence": "backend.plugins.news.processor.NewsProcessor"
        }

    async def execute(self, request_data: Dict[str, Any], ai_service: Any) -> Dict[str, Any]:
        """
        Main Pipeline Entry Point
        """
        context = request_data.get("context", {})
        payload = request_data.get("payload", {})

        if not context or not payload:
            return {"status": "error", "message": "Invalid Request: Missing context or payload"}

        plugin_key = context.get("plugin_key")
        project_id = context.get("project_id")
        file_path = payload.get("input_source")

        # --- 🛡️ 1. Governance Layer (ตรวจสอบสิทธิ์) ---
        if not await self._has_permission(context):
            return {"status": "error", "message": "Access Denied: You don't have permission for this plugin/project"}

        try:
            # --- 📦 2. Storage Layer (Binary & Deduplication) ---
            # ใช้ StorageHandler จัดการหั่น Binary 6k-8k และเช็ค Hash (ครั้งเดียวจบ)
            # ถ้าเป็นไฟล์เก่า จะได้ source_id กลับมาทันทีโดยไม่ประมวลผลซ้ำ
            source_id = await self.storage.process_and_store(
                file_path=file_path,
                project_id=project_id,
                plugin_id=context.get("plugin_id", 1)
            )
            
            if not source_id:
                return {"status": "error", "message": "Storage processing failed"}
            
            # อัปเดต context ด้วย source_id เพื่อส่งต่อให้ Plugin
            context["source_id"] = source_id
            payload["source_id"] = source_id
            
            # ✅ เพิ่ม metadata_exists flag ให้ extractor ตรวจสอบ
            with self.repo.db_manager.get_connection(user_id=context.get("user_id", 1)) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT metadata_json FROM sources WHERE id = ?", (source_id,))
                result = cursor.fetchone()
                metadata_exists = result and result[0] is not None and result[0] != ''
                payload["metadata_exists"] = metadata_exists
            
            # --- 🔌 3. Dynamic Plugin Execution ---
            processor = self._get_plugin_instance(plugin_key)
            if not processor:
                return {"status": "error", "message": f"Plugin '{plugin_key}' not registered"}

            logger.info(f"⚡ Launching Plugin: {plugin_key} for Source: {source_id}")
            
            # ส่ง Repo ไปให้ Plugin เพื่อให้ Plugin เรียกใช้ save_knowledge_batch ได้
            result = await processor.run(context, payload, ai_service, self.repo)

            return {
                "status": "success",
                "source_id": source_id,
                "extraction_summary": result
            }

        except Exception as e:
            logger.error(f"❌ Pipeline Failure [{plugin_key}]: {str(e)}")
            if 'source_id' in locals():
                await self.repo.update_source_status(source_id, "failed", str(e))
            return {"status": "error", "message": f"Execution failed: {str(e)}", "error_details": str(e)}

    def _get_plugin_instance(self, plugin_key: str):
        """Dynamic Import แบบปลอดภัย"""
        try:
            path = self.plugin_map.get(plugin_key)
            if not path:
                return None
            
            module_path, class_name = path.rsplit(".", 1)
            module = importlib.import_module(module_path)
            plugin_class = getattr(module, class_name)
            return plugin_class()
        except Exception as e:
            logger.error(f"Failed to load plugin {plugin_key}: {e}")
            return None

    async def _has_permission(self, context: Dict) -> bool:
        """ตรวจสอบสิทธิ์ผ่านระบบ Core Permissions"""
        # Logic การตรวจสอบสิทธิ์ที่ดึงจาก Master Repository
        return await self.repo.check_user_permission(
            user_id=context.get('user_id'),
            project_id=context.get('project_id'),
            plugin_key=context.get('plugin_key')
        )