import unittest
from unittest.mock import MagicMock, patch
import ast
import os

# Import ฟังก์ชันที่คุณต้องการทดสอบจากไฟล์หลัก (สมมติว่าไฟล์หลักชื่อ guardian_app.py)
# from guardian_app import scan_pipes, analyze_structure, calculate_risk

class TestGuardianCore(unittest.TestCase):

    def setUp(self):
        """เตรียมข้อมูลจำลองสำหรับ Registry (ทะเบียนฟังก์ชันในเครื่อง)"""
        self.mock_registry = {
            "extract_sro": {"file": "backend/core/extractor.py", "args": 2},
            "save_batch": {"file": "backend/core/repository.py", "args": 1},
            "get_connection": {"file": "backend/core/db.py", "args": 1}
        }

    # --- [1. ทดสอบการเชื่อมต่อของท่อ (Pipe Connectivity)] ---
    def test_pipe_connection_success(self):
        """ทดสอบกรณีที่เรียกฟังก์ชันถูกต้องและพารามิเตอร์ครบ"""
        proposed_code = "extract_sro(data, config)"
        # สมมติฟังก์ชัน scan_pipes อยู่ในไฟล์นี้ หรือ import มา
        from hybrid_guardian_app_2 import scan_pipes 
        issues = scan_pipes(proposed_code, self.mock_registry)
        self.assertEqual(len(issues), 0, "ควรไม่มี Error เมื่อท่อต่อกันถูกต้อง")

    def test_pipe_connection_mismatch(self):
        """ทดสอบกรณีที่จำนวนพารามิเตอร์ไม่ตรง (Pipe Size Mismatch)"""
        proposed_code = "get_connection()" # ในเครื่องรับ 1 แต่ส่ง 0
        from hybrid_guardian_app_2 import scan_pipes
        issues = scan_pipes(proposed_code, self.mock_registry)
        self.assertTrue(any("ขนาดท่อไม่ตรง" in msg for msg in issues))

    def test_broken_pipe_missing_function(self):
        """ทดสอบกรณีเรียกฟังก์ชันที่ไม่มีอยู่ในเครื่อง (Broken Pipe)"""
        proposed_code = "unknown_function(data)"
        from hybrid_guardian_app_2 import scan_pipes
        # เราจะจำลองฟังก์ชันที่อยู่ใน Protected List แต่ไม่มีใน Registry
        issues = scan_pipes(proposed_code, self.mock_registry)
        # ตรวจสอบว่ามีการแจ้งเตือนเรื่องสายไฟขาดหรือไม่ (ขึ้นอยู่กับ RULES)
        
    # --- [2. ทดสอบโครงสร้างและความเสี่ยง (Logic & Risk)] ---
    def test_risk_analysis_security(self):
        """ทดสอบการตรวจจับ API Key ที่หลุดในโค้ด"""
        from hybrid_guardian_app_2 import calculate_risk
        bad_code = 'API_KEY = "AIzaSyD4KJxa3qscKkPisiijh2lDWaO2eKcHqM0"'
        score, warnings = calculate_risk(bad_code)
        self.assertGreaterEqual(score, 50)
        self.assertTrue(any("API Key" in w for w in warnings))

    def test_structure_integrity(self):
        """ทดสอบว่าตรวจเจอเมื่อฟังก์ชันสำคัญหายไป"""
        from hybrid_guardian_app_2 import analyze_structure
        incomplete_code = "def some_other_func(): pass"
        missing = analyze_structure(incomplete_code, "SRO_RESEARCH")
        self.assertIn("extract_sro", missing, "ควรแจ้งว่า extract_sro หายไป")

    # --- [3. ทดสอบการเชื่อมต่อระบบแบบจำลอง (Mocking Environment)] ---
    @patch('os.path.exists')
    def test_system_health_mock(self, mock_exists):
        """ทดสอบ logic การเช็ค DB โดยไม่ต้องมีไฟล์จริง"""
        from hybrid_guardian_app_2 import check_system_readiness
        mock_exists.return_value = False # จำลองว่าไฟล์ DB หาย
        ok, issues = check_system_readiness("fake_path.db")
        self.assertFalse(ok)
        self.assertIn("ไม่พบไฟล์ Database", issues[0])

if __name__ == "__main__":
    unittest.main()