import os
import logging
from datetime import datetime

class ExtractionLogger:
    """
    Enterprise Logger v.5.4: บันทึก Log ลงในโฟลเดอร์ของ Plugin โดยตรง
    """
    def __init__(self, source_id: int, plugin_path: str):
        # plugin_path คือ __file__ ของตัว extractor เอง
        self.source_id = source_id
        # หา Path ของโฟลเดอร์ logs ภายใน Plugin นั้นๆ
        self.plugin_dir = os.path.dirname(plugin_path)
        self.log_dir = os.path.join(self.plugin_dir, "logs")
        
        self._setup_dir()
        self.logger = self._init_logger()

    def _setup_dir(self):
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir, exist_ok=True)

    def _init_logger(self):
        logger_name = f"Log_Source_{self.source_id}"
        logger = logging.getLogger(logger_name)
        
        if not logger.handlers:
            logger.setLevel(logging.INFO)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_path = os.path.join(self.log_dir, f"source_{self.source_id}_{timestamp}.log")
            
            handler = logging.FileHandler(log_path, encoding='utf-8')
            handler.setFormatter(logging.Formatter('%(asctime)s | %(levelname)s | %(message)s'))
            logger.addHandler(handler)
        return logger