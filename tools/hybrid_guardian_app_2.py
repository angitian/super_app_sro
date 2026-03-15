import os
import ast
import json
import uvicorn
import webbrowser
import unittest
import re
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from google import genai
from threading import Timer

# --- [CONFIG] ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyD4KJxa3qscKkPisiijh2lDWaO2eKcHqM0")
client = genai.Client(api_key=GEMINI_API_KEY)

PROJECT_ROOT = "backend/core"


RULES = {
    "SRO_RESEARCH": {
        "protected_funcs": ['extract_sro', 'chunk_text', 'save_batch', 'resolve_entities_locally', 'analyze_conflicts'],
        "protected_schema": ['sources', 'entities', 'knowledge_graph', 'subject_entity_id'],
        "desc": "Research Intelligence Engine (SRO Logic & Schema Protection)"
    },
    "GENERAL_PY": {
        "protected_funcs": [],
        "protected_schema": [],
        "desc": "General Python Analysis (Clean Code & Logic)"
    }
}

app = FastAPI()

def get_project_function_registry(root_dir):
    """สแกนโฟลเดอร์จริงเพื่อสร้างทะเบียนฟังก์ชันและพารามิเตอร์"""
    registry = {}
    if not os.path.exists(root_dir):
        return registry
    for root, _, files in os.walk(root_dir):
        for file in files:
            if file.endswith(".py"):
                path = os.path.join(root, file)
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        tree = ast.parse(f.read())
                        for node in ast.walk(tree):
                            if isinstance(node, ast.FunctionDef):
                                registry[node.name] = {"file": path, "args": len(node.args.args)}
                except: continue
    return registry

def analyze_structure(code, rule_key):
    missing = []
    rule = RULES.get(rule_key, RULES["GENERAL_PY"])
    try:
        tree = ast.parse(code)
        found_funcs = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
        found_names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
        all_elements = found_funcs.union(found_names)
        for item in rule["protected_funcs"] + rule["protected_schema"]:
            if item not in all_elements and item not in code:
                missing.append(item)
    except SyntaxError:
        return ["SYNTAX_ERROR"]
    return missing

def calculate_risk(code):
    risk_score = 0
    warnings = []
    if "try:" not in code and ("extract" in code or "save" in code):
        risk_score += 30
        warnings.append("ขาด Error Handling (try-except) ในจุดวิกฤต")
    if re.search(r'API_KEY\s*=\s*["\'][A-Za-z0-9]{20,}', code):
        risk_score += 50
        warnings.append("พบการใส่ API Key ลงในโค้ดโดยตรง")
    return risk_score, warnings

def scan_pipes(proposed_code, registry):
    """ตรวจสอบว่าโค้ดใหม่เชื่อมต่อกับท่อเดิมในเครื่องได้จริงไหม"""
    pipe_issues = []
    try:
        tree = ast.parse(proposed_code)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and hasattr(node.func, 'id'):
                func_name = node.func.id
                # ถ้าเป็นการเรียกฟังก์ชันที่มีอยู่ในทะเบียนโปรเจกต์
                if func_name in registry:
                    expected_args = registry[func_name]["args"]
                    actual_args = len(node.args)
                    
                    # ตรวจสอบขนาดท่อ (Parameter Mismatch)
                    if expected_args != actual_args:
                        pipe_issues.append(
                            f"❌ ขนาดท่อไม่ตรง: {func_name} ในเครื่องรับ {expected_args} แต่โค้ดใหม่ส่ง {actual_args}"
                        )
                elif func_name in RULES["SRO_RESEARCH"]["protected_funcs"]:
                    pipe_issues.append(f"❌ สายไฟขาด: ไม่พบฟังก์ชัน {func_name} ในโฟลเดอร์ {PROJECT_ROOT}")
    except SyntaxError:
        return ["🚨 Syntax Error ในโค้ดใหม่"]
    
    return pipe_issues

def audit_entire_project(root_dir=PROJECT_ROOT):
    """สแกนหาจุดที่สายไฟขาดทั่วทั้งโปรเจกต์โดยอ่านจากไฟล์จริง"""
    all_issues = []
    # 1. สร้างทะเบียนฟังก์ชันจากโลกความเป็นจริง (Source of Truth)
    registry = get_project_function_registry(root_dir)
    
    # 2. วนลูปอ่านทุกไฟล์ .py เพื่อตรวจสอบท่อเชื่อมต่อ
    for root, _, files in os.walk(root_dir):
        for file in files:
            if file.endswith(".py"):
                path = os.path.join(root, file)
                with open(path, "r", encoding="utf-8") as f:
                    code = f.read()
                    # ตรวจสอบท่อในไฟล์นี้เทียบกับทะเบียนกลาง
                    file_issues = scan_pipes(code, registry)
                    if file_issues:
                        all_issues.append(f"📄 ในไฟล์ {file}: {', '.join(file_issues)}")
                        
    return all_issues

# --- [SECTION 3: SYSTEM HEALTH CHECK] ---
def check_system_readiness(db_path):
    """เช็คความพร้อมของฐานข้อมูลจริง"""
    issues = []
    if not os.path.exists(db_path):
        return False, ["❌ ไม่พบไฟล์ Database (main_vault.db)"]
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        required = ['sources', 'knowledge_graph', 'core_permissions']
        for table in required:
            cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}';")
            if not cursor.fetchone():
                issues.append(f"❌ ขาดตาราง {table}")
        conn.close()
    except:
        issues.append("❌ เชื่อมต่อ DB ไม่ได้")
    return len(issues) == 0, issues


# --- [UI TEMPLATE - UPDATED FOR COPY-PASTE] ---
HTML_TEMPLATE = """
<html lang="th">
<head>
    <meta charset="UTF-8">
    <title>Guardian Deep Scanner v2.5</title>
    <style>
        :root { --primary: #1890ff; --danger: #cf1322; --bg: #f0f2f5; --dark: #001529; }
        body { font-family: 'Chakra Petch', sans-serif; margin: 0; background: var(--bg); color: #333; }
        
        /* Header & Status Bar */
        .header { background: var(--dark); color: white; padding: 12px 25px; display: flex; justify-content: space-between; align-items: center; box-shadow: 0 2px 8px rgba(0,0,0,0.15); }
        .badge { padding: 4px 10px; border-radius: 12px; font-size: 12px; font-weight: bold; margin-left: 8px; }
        .badge-ok { background: #52c41a; color: white; }
        .badge-warn { background: #faad14; color: white; }
        .badge-error { background: var(--danger); color: white; }

        /* Layout Container */
        .container { display: grid; grid-template-columns: 1fr 1.2fr 1fr; height: calc(100vh - 60px); gap: 12px; padding: 12px; box-sizing: border-box; }
        .column { display: flex; flex-direction: column; background: white; border-radius: 8px; border: 1px solid #d9d9d9; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }
        .col-header { padding: 12px; font-weight: bold; background: #fafafa; border-bottom: 1px solid #eee; display: flex; justify-content: space-between; align-items: center; }
        
        /* Editors & Display */
        textarea { flex: 1; border: none; padding: 15px; font-family: 'Fira Code', 'Cascadia Code', monospace; font-size: 13px; outline: none; background: #fafafa; resize: none; line-height: 1.5; }
        .prop-area { background: #fffbe6; } /* โค้ดใหม่จะเป็นสีเหลืองอ่อน */
        .result-area { background: #f6ffed; color: #135200; font-weight: 500; }

        /* Action Buttons */
        .action-group { display: grid; grid-template-columns: 1fr 1fr; gap: 2px; background: #ddd; border-top: 1px solid #ddd; }
        .btn { border: none; padding: 14px; cursor: pointer; font-size: 14px; font-weight: bold; transition: 0.2s; display: flex; align-items: center; justify-content: center; gap: 8px; }
        .btn-verify { background: var(--primary); color: white; }
        .btn-audit { background: #722ed1; color: white; } /* สีม่วงสำหรับ Full Audit */
        .btn:hover { opacity: 0.9; filter: brightness(1.1); }
        .btn:disabled { background: #ccc; cursor: not-allowed; }

        /* Status & Issues */
        .status-box { padding: 15px; background: white; border-top: 2px solid var(--primary); font-size: 13px; height: 180px; overflow-y: auto; }
        .issue { color: var(--danger); background: #fff1f0; padding: 10px; border-radius: 6px; margin-bottom: 8px; border-left: 5px solid var(--danger); font-family: monospace; }
        .loader { border: 3px solid #f3f3f3; border-top: 3px solid var(--primary); border-radius: 50%; width: 14px; height: 14px; animation: spin 1s linear infinite; display: inline-block; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
    </style>
</head>
<body>
    <div class="header">
        <div>🛡️ <b>Guardian Deep Scanner</b> <small>v2.5</small></div>
        <div id="sysHealth">
            ระบบจริง: <span class="badge badge-warn">กำลังตรวจสอบ...</span>
        </div>
    </div>

    <div class="container">
        <div class="column">
            <div class="col-header">
                <span>1. โค้ดต้นฉบับ (Original)</span>
                <button onclick="clearText('orig')" style="font-size: 11px; cursor:pointer;">ล้างค่า</button>
            </div>
            <textarea id="orig" placeholder="วางโค้ดที่รันได้ในปัจจุบันที่นี่..."></textarea>
        </div>

        <div class="column">
            <div class="col-header">
                <span>2. โค้ดใหม่ (Proposed Code)</span>
                <span id="testStatus" class="badge">TEST: N/A</span>
            </div>
            <textarea id="prop" class="prop-area" placeholder="วางโค้ดที่ AI แก้ไขที่นี่..."></textarea>
            
            <div id="status" class="status-box">
                <div style="color: #888;">&gt;_ พร้อมตรวจสอบความเข้ากันได้ของระบบ (Pipe Analysis)</div>
            </div>

            <div class="action-group">
                <button id="btnVerify" class="btn btn-verify" onclick="runVerify('single')">
                    🔍 ตรวจสอบโค้ดชุดนี้
                </button>
                <button id="btnAudit" class="btn btn-audit" onclick="runVerify('full')">
                    📁 สแกนทั้งโปรเจกต์
                </button>
            </div>
        </div>

        <div class="column">
            <div class="col-header">3. บทวิเคราะห์จาก AI (Senior Insights)</div>
            <textarea id="aiAnalysis" class="result-area" readonly placeholder="ผลการวิเคราะห์ตรรกะเชิงลึก..."></textarea>
        </div>
    </div>

    <script>
        function clearText(id) { document.getElementById(id).value = ''; }

        async function runVerify(mode) {
            const prop = document.getElementById('prop').value;
            const orig = document.getElementById('orig').value;
            const statusBox = document.getElementById('status');
            const ai = document.getElementById('aiAnalysis');
            const btns = document.querySelectorAll('.btn');

            if (mode === 'single' && !prop) return alert("กรุณาวางโค้ดใหม่ก่อนสแกน");

            // UI Loading State
            btns.forEach(b => b.disabled = true);
            statusBox.innerHTML = `<div class="loader"></div> กำลังสแกน ${mode === 'full' ? 'ทั้งโปรเจกต์' : 'ท่อเชื่อมต่อ'}...`;
            ai.value = "AI กำลังอ่านโค้ดและเปรียบเทียบตรรกะในคลังข้อมูล...";

            try {
                const res = await fetch('/verify', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ 
                        original: orig, 
                        proposed: prop,
                        mode: mode // ส่งโหมดไปด้วย (single หรือ full)
                    })
                });
                const data = await res.json();

                // 1. Update Pipe Issues
                let issuesHtml = "";
                if (data.pipe_issues && data.pipe_issues.length > 0) {
                    data.pipe_issues.forEach(msg => {
                        issuesHtml += `<div class="issue">${msg}</div>`;
                    });
                } else {
                    issuesHtml = "<div style='color:#52c41a; font-weight:bold;'>✅ ท่อเชื่อมต่อสมบูรณ์ (Pipe Match)</div>";
                }
                statusBox.innerHTML = issuesHtml;

                // 2. Update AI Analysis
                ai.value = data.analysis;

                // 3. Update Status Badges
                const testBadge = document.getElementById('testStatus');
                testBadge.innerText = `TEST: ${data.test_status}`;
                testBadge.className = `badge ${data.test_status === '✅ PASS' ? 'badge-ok' : 'badge-error'}`;

                const sysBadge = document.querySelector('#sysHealth .badge');
                sysBadge.innerText = data.db_status || 'ปกติ';
                sysBadge.className = `badge ${data.db_status === 'ปกติ' ? 'badge-ok' : 'badge-error'}`;

            } catch (err) {
                statusBox.innerHTML = `<div class="issue">Error: ${err.message}</div>`;
            } finally {
                btns.forEach(b => b.disabled = false);
            }
        }
    </script>
</body>
</html>
"""

# --- [SECTION 1: SYSTEM HEALTH CHECK] ---
# ยกตรรกะมาจาก fix_and_reset.py เพื่อเช็คระบบจริงก่อนรัน
def check_system_readiness(db_path):
    """ตรวจสอบความพร้อมของ Database และตารางที่จำเป็น"""
    issues = []
    if not os.path.exists(db_path):
        return False, ["ไม่พบไฟล์ Database ในเครื่อง"]
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        # ตรวจสอบตารางสำคัญตามโครงสร้าง SRO
        required_tables = ['sources', 'knowledge_graph', 'core_permissions']
        for table in required_tables:
            cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}';")
            if not cursor.fetchone():
                issues.append(f"ขาดตาราง {table}")
        conn.close()
    except Exception as e:
        issues.append(f"ไม่สามารถเชื่อมต่อ DB ได้: {str(e)}")
        
    return len(issues) == 0, issues

# --- [SECTION 2: INTEGRATED UNIT TESTS] ---
# เขียน Test ไว้ในไฟล์เดียวกัน เพื่อเช็ค Logic ก่อนส่ง AI
class TestGuardianLogic(unittest.TestCase):
    def test_risk_scorer(self):
        # ทดสอบว่าตัววัดความเสี่ยงไม่พังเมื่อเจอโค้ดว่าง
        score, warnings = calculate_risk("")
        self.assertEqual(score, 0)

    def test_ast_analyzer(self):
        # ทดสอบการตรวจจับฟังก์ชันสำคัญ
        code = "def extract_sro(): pass"
        missing = analyze_structure(code, "SRO_RESEARCH")
        self.assertNotIn("extract_sro", missing)

@app.get("/")
async def index(): return HTMLResponse(HTML_TEMPLATE)

@app.post("/verify")
async def verify(request: Request):
    data = await request.json()
    mode = data.get("mode", "single") 
    prop_code = data.get("proposed", "")
    
    # 1. สแกนทะเบียนฟังก์ชันจากไฟล์จริงในเครื่อง (Source of Truth)
    registry = get_project_function_registry(PROJECT_ROOT)
    
    # 2. เช็คสถานะ DB แยกไว้เป็นข้อมูลเสริม (ไม่เอามาตัดสินผลการตรวจโค้ด)
    db_ok, db_issues = check_system_readiness("backend/data/main_vault.db")
    db_status_text = "ปกติ" if db_ok else "รื้อระบบ (ไม่พบไฟล์ DB)"
    
    # 3. ตรวจสอบท่อเชื่อมต่อ (Pipe Issues)
    if mode == "full":
        pipe_issues = audit_entire_project(PROJECT_ROOT)
    else:
        pipe_issues = scan_pipes(prop_code, registry)

    # 4. วิเคราะห์โครงสร้างและความเสี่ยงของโค้ด
    missing = analyze_structure(prop_code, "SRO_RESEARCH") if prop_code else []
    risk_score, risk_warnings = calculate_risk(prop_code) if prop_code else (0, [])
    
    # 5. [จุดสำคัญ] ตัดสินผลเฉพาะ "ความถูกต้องของโค้ด" เท่านั้น
    # ระบบจะ PASS ถ้าท่อไม่ขาด และฟังก์ชันสำคัญอยู่ครบ (ไม่สนว่ามีไฟล์ DB หรือไม่)
    code_passed = len(pipe_issues) == 0 and len(missing) == 0
    test_status = "✅ PASS" if code_passed else "❌ FAIL"

    # 6. ส่งบริบทให้ AI ทราบว่าเราตั้งใจลบ DB เพื่อรื้อระบบ
    prompt = f"""
    คุณคือ Code Guardian 🛡️ วิเคราะห์โค้ดในสภาวะ 'รื้อถอนฐานข้อมูล' (Refactoring Phase)
    ตอบเป็นภาษาไทยเท่านั้น
    
    [สถานะทางกายภาพ]: {db_status_text}
    [ผลการตรวจโค้ด]: {test_status}
    [สายไฟที่ขาด]: {", ".join(pipe_issues) if pipe_issues else "เชื่อมต่อสมบูรณ์"}
    
    Proposed Code:
    {prop_code}
    
    คำแนะนำ: 
    1. ตรวจสอบว่าโค้ดใหม่นี้ "เตรียมพร้อม" สำหรับ Schema ใหม่ได้ดีแค่ไหน
    2. วิเคราะห์เฉพาะตรรกะ (Logic) และการเชื่อมต่อฟังก์ชัน (Function Connectivity) เป็นหลัก
    3. ไม่ต้องกังวลเรื่องไฟล์ DB หาย เพราะผู้ใช้กำลังปรับปรุงระบบ
    """
    
    try:
        response = client.models.generate_content(model="gemini-2.0-flash", contents=prompt)
        analysis = response.text
    except Exception as e:
        analysis = f"AI Error: {str(e)}"

    return {
        "pipe_issues": pipe_issues + risk_warnings, # ไม่ต้องส่ง db_issues ไปรวมในลิสต์นี้เพื่อให้ช่อง Status ไม่แดงเถือก
        "analysis": analysis,
        "test_status": test_status,
        "db_status": db_status_text # ส่งไปแสดงที่ Badge ด้านบนแทน
    }

# --- [SECTION 4: EXECUTION CONTROL] ---
if __name__ == "__main__":
    # ถ้าอยากรัน Test อย่างเดียวให้ใช้: python guardian.py test
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        unittest.main(argv=['first-arg-is-ignored'], exit=False)
    else:
        # รัน Dashboard ปกติ
        Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:8000")).start()
        uvicorn.run(app, port=8000)