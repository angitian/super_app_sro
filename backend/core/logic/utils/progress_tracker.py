import time

class ProgressTracker:
    def __init__(self, source_id):
        self.source_id = source_id
        self.start_time = time.time()
        self.total_tokens = 0
        self.total_sros = 0

    def log_step(self, step_name, message, status="INFO"):
        icons = {"INFO": "🔍", "SUCCESS": "✅", "WARNING": "⚠️", "ERROR": "❌"}
        print(f"{icons.get(status, '•')} [Source {self.source_id}] {step_name}: {message}")

    def update_usage(self, sros, tokens):
        self.total_sros += sros
        self.total_tokens += tokens
        
    def summary(self):
        duration = round(time.time() - self.start_time, 2)
        print(f"\n🏁 [Source {self.source_id}] เสร็จสิ้นใน {duration}s")
        print(f"   📊 รวม: {self.total_sros} SROs | ใช้ไป {self.total_tokens} Tokens")