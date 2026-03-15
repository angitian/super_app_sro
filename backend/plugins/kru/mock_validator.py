import logging
import yaml
import os
from typing import Dict, Any

logger = logging.getLogger("KruMockValidator")

class KruMockValidator:
    """
    Mock Validator for Kru Plugin (VPA Analysis)
    This serves as the 'single pipe test' for checking VPA criteria without fully calling AI.
    """
    def __init__(self, config_path: str = "backend/config/kru.yaml"):
        # Load Config internally for the mock
        self.config = {}
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f) or {}
                
        self.triggers = self.config.get("triggers", ["แผนการจัดการเรียนรู้", "ผู้เรียน", "นวัตกรรม", "ประเมินผล"])
        self.threshold = self.config.get("threshold", 70)

    async def run(self, context: Dict[str, Any], payload: Dict[str, Any], ai_service: Any, repo: Any) -> Dict[str, Any]:
        """
        Mock implementation of the plugin interface called by the Dispatcher.
        """
        source_id = context.get("source_id")
        logger.info(f"🎓 [KruMockValidator] Running VPA Analysis on source_id: {source_id}")
        
        # In a real scenario, we would fetch the SRO data or full text for this source_id
        # Here we'll simulate a mock validation purely for testing the pipe.
        mock_input_text = payload.get("input_source", "")
        
        confidence = 50.0  # Base confidence
        matched_trigger = None
        
        for keyword in self.triggers:
            if keyword in mock_input_text:
                confidence = 100.0
                matched_trigger = keyword
                logger.info(f"✨ VPA Keyword Matched: '{keyword}' -> Confidence 100%")
                break
                
        is_valid = confidence >= self.threshold
        result = {
            "plugin_name": "kru_mock_validator",
            "is_valid": is_valid,
            "confidence_score": confidence,
            "matched_trigger": matched_trigger,
            "reason": f"Matched VPA criteria '{matched_trigger}'" if matched_trigger else "Standard evaluation (No specific triggers found)"
        }
        
        # Optionally, save this mock result back to the database as a "summary"
        if source_id:
            await repo.update_source_status(source_id, "completed", str(result))
            
        return result
