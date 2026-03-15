import os
import json
import webbrowser
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from google import genai
from threading import Timer

# --- CONFIGURATION ---
GEMINI_API_KEY = "AIzaSyD4KJxa3qscKkPisiijh2lDWaO2eKcHqM0" 
client = genai.Client(api_key=GEMINI_API_KEY)

# แยกรายการตรวจสอบเป็น 2 ชุด
SCHEMA_PROTECTED = ['sources', 'res_chunks', 'total_chunks', 'processed_chunks', 'core_debate_logs']
CODE_PROTECTED = ['save_source', 'get_pending_chunks', 'update_chunk_status']

app = FastAPI()

# --- HTML TEMPLATE ---
HTML_TEMPLATE = f"""
<!DOCTYPE html>
<html lang="th">
<head>
    <meta charset="UTF-8">
    <title>Hybrid Guardian Dashboard (v.5.6)</title>
    <style>
        body {{ font-family: 'Segoe UI', sans-serif; margin: 0; background: #f4f7f9; }}
        .header {{ background: #1a237e; color: white; padding: 15px; text-align: center; }}
        .header button {{ background: #ff5252; border: none; color: white; padding: 5px 10px; cursor: pointer; border-radius: 4px; float: right; }}
        .container {{ display: flex; height: calc(100vh - 100px); gap: 10px; padding: 10px; box-sizing: border-box; }}
        .column {{ flex: 1; display: flex; flex-direction: column; background: white; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); overflow: hidden; }}
        .col-header {{ padding: 10px; font-weight: bold; border-bottom: 1px solid #ddd; background: #eeeeee; display: flex; justify-content: space-between; }}
        textarea {{ flex: 1; border: none; padding: 15px; font-family: 'Consolas', monospace; font-size: 12px; resize: none; outline: none; }}
        .status-box {{ padding: 15px; border-top: 1px solid #ddd; font-size: 13px; line-height: 1.6; max-height: 200px; overflow-y: auto; background: #fff; }}
        .warning {{ color: #d32f2f; background: #ffcdd2; padding: 2px 5px; border-radius: 3px; font-weight: bold; }}
        .success {{ color: #2e7d32; font-weight: bold; }}
        .ai-logic {{ color: #1565c0; white-space: pre-wrap; margin-top: 10px; border-left: 3px solid #1565c0; padding-left: 10px; }}
        .btn-main {{ padding: 12px; cursor: pointer; background: #1a237e; color: white; border: none; font-weight: bold; }}
        .btn-reset {{ background: #78909c; color: white; border: none; padding: 2px 8px; cursor: pointer; border-radius: 3px; font-size: 11px; }}
        .loading {{ color: #f57c00; font-weight: bold; animation: blink 1s infinite; }}
        @keyframes blink {{ 50% {{ opacity: 0.5; }} }}
    </style>
</head>
<body>
    <div class="header">
        <button onclick="resetAll()">🧹 Reset All</button>
        <h2>🛡️ Hybrid Guardian: Code & Logic Validator</h2>
    </div>
    <div class="container">
        <div class="column">
            <div class="col-header">1. Original Code <button class="btn-reset" onclick="reset('originalCode')">Reset</button></div>
            <textarea id="originalCode" placeholder="วางโค้ดปัจจุบันที่นี่..."></textarea>
        </div>
        <div class="column" style="background: #fffdf2;">
            <div class="col-header">2. AI Proposal <button class="btn-reset" onclick="reset('aiCode')">Reset</button></div>
            <textarea id="aiCode" placeholder="วางโค้ดที่ AI แก้ไขที่นี่..."></textarea>
            <div id="statusBox" class="status-box">กรุณาวางโค้ดและกดปุ่มด้านล่างเพื่อตรวจสอบ...</div>
            <button class="btn-main" onclick="verifyHybrid()">🔍 Verify Logic (Run AI + Python)</button>
        </div>
        <div class="column" style="background: #f1f8e9;">
            <div class="col-header">3. Final Validated Code <button class="btn-reset" onclick="reset('finalCode')">Reset</button></div>
            <textarea id="finalCode" readonly></textarea>
            <button class="btn-main" style="background: #2e7d32;" onclick="copyCode()">📋 Copy Final Code</button>
        </div>
    </div>

    <script>
        const schemaProtected = {json.dumps(SCHEMA_PROTECTED)};
        const codeProtected = {json.dumps(CODE_PROTECTED)};

        async function verifyHybrid() {{
            const originalCode = document.getElementById('originalCode').value;
            const aiCode = document.getElementById('aiCode').value;
            const statusBox = document.getElementById('statusBox');
            const finalCode = document.getElementById('finalCode');

            if (!aiCode) return alert("กรุณาวางโค้ดในช่องที่ 2");

            // --- Step 1: Smart Check (ตรวจสอบตามประเภทไฟล์) ---
            let issues = [];
            // ถ้าเป็นไฟล์ Schema (มีการสร้าง Table) ให้ใช้ชุดตรวจ Schema
            const checkList = aiCode.includes("CREATE TABLE") ? schemaProtected : codeProtected;
            const fileType = aiCode.includes("CREATE TABLE") ? "DATABASE SCHEMA" : "PYTHON LOGIC";

            checkList.forEach(name => {{
                if (!aiCode.includes(name)) issues.push(name);
            }});

            if (issues.length > 0) {{
                statusBox.innerHTML = `<span class="warning">🚨 ตรวจพบชื่อสำคัญหายไปใน [${{fileType}}]:</span><br>ห้ามแก้/ลบ: ${{issues.join(', ')}}`;
                finalCode.value = "";
                return;
            }}

            // --- Step 2: AI Logic Check ---
            statusBox.innerHTML = `<span class="loading">⏳ [${{fileType}}] กำลังวิเคราะห์ตรรกะด้วย AI...</span>`;
            
            try {{
                const response = await fetch('/check-logic', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{ original: originalCode, proposed: aiCode, type: fileType }})
                }});
                const data = await response.json();
                
                statusBox.innerHTML = `
                    <span class="success">✅ โครงสร้าง ${{fileType}} ผ่าน (OK)</span><br>
                    <div class="ai-logic"><b>🔍 AI Analysis:</b>\\n${{data.analysis}}</div>
                `;
                finalCode.value = aiCode;
            }} catch (err) {{
                statusBox.innerHTML = `<span class="warning">🚨 เกิดข้อผิดพลาดในการเชื่อมต่อ AI</span>`;
            }}
        }}

        function reset(id) {{ 
            document.getElementById(id).value = ""; 
            if(id === 'aiCode') document.getElementById('statusBox').innerHTML = "กรุณาวางโค้ดเพื่อเริ่มการตรวจ...";
        }}
        function resetAll() {{ ['originalCode','aiCode','finalCode'].forEach(reset); }}
        function copyCode() {{
            const text = document.getElementById("finalCode");
            if(!text.value) return;
            text.select(); document.execCommand("copy");
            alert("คัดลอกโค้ดสำเร็จ!");
        }}
    </script>
</body>
</html>
"""

# --- API Endpoints ---

@app.get("/")
async def get_dashboard():
    return HTMLResponse(content=HTML_TEMPLATE)

@app.post("/check-logic")
async def check_logic(request: Request):
    data = await request.json()
    original = data.get("original", "")
    proposed = data.get("proposed", "")
    file_type = data.get("type", "UNKNOWN")

    prompt = f"""
    คุณคือ Python & SQL Expert Guardian
    ทำหน้าที่ตรวจสอบไฟล์ประเภท: {file_type}
    
    ภารกิจ:
    1. ตรวจสอบว่าตรรกะใหม่ดีกว่าของเดิมหรือไม่?
    2. ในกรณี Schema: ตรวจสอบความถูกต้องของคอลัมน์ Dashboard (total_chunks, processed_chunks)
    3. ในกรณี Logic: ตรวจสอบการจัดการ Error และการ Resume งาน (get_pending_chunks)
    
    โค้ดเดิม:
    {original}
    
    โค้ดที่แก้:
    {proposed}
    
    สรุปสั้นๆ เป็นข้อๆ ว่าผ่านหรือไม่ เพราะอะไร
    """
    
    try:
        response = client.models.generate_content(model="gemini-2.0-flash", contents=prompt)
        return {"analysis": response.text}
    except Exception as e:
        return {"analysis": f"Error: {str(e)}"}

def open_browser():
    webbrowser.open("http://127.0.0.1:8000")

if __name__ == "__main__":
    Timer(1.5, open_browser).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)