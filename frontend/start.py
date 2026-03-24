import os

# กำหนดโครงสร้างโฟลเดอร์
base_path = "frontend"
folders = [
    "src/core",
    "src/plugins/research",
    "assets/css"
]

# สร้างโฟลเดอร์ทั้งหมด
for folder in folders:
    os.makedirs(os.path.join(base_path, folder), exist_ok=True)

# ฟังก์ชันช่วยสร้างไฟล์
def create_file(path, content=""):
    full_path = os.path.join(base_path, path)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {full_path}")

# 1. สร้าง index.html
create_file("index.html", """
<!DOCTYPE html>
<html lang="th">
<head>
    <meta charset="UTF-8">
    <title>SRO Intelligence OS</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://unpkg.com/feather-icons"></script>
</head>
<body class="bg-gray-50 h-screen overflow-hidden flex flex-col">
    <div class="flex flex-1 overflow-hidden">
        <aside id="app-sidebar" class="w-72 bg-white border-r flex flex-col"></aside>
        <main id="app-workspace" class="flex-1 flex flex-col bg-gray-50"></main>
        <section id="app-insights" class="w-85 bg-white border-l flex flex-col"></section>
    </div>
    <script type="module" src="./main.js"></script>
</body>
</html>
""")

# 2. สร้าง main.js (Entry Point)
create_file("main.js", """
import { activateResearchPlugin } from './src/plugins/research/index.js';

async function bootstrap() {
    console.log("🚀 SRO OS Starting...");
    try {
        await activateResearchPlugin();
        console.log("✅ Research Plugin Ready");
    } catch (e) {
        console.error("❌ Plugin Load Error:", e);
    }
}
window.addEventListener('DOMContentLoaded', bootstrap);
""")

# 3. สร้าง src/core/api.js
create_file("src/core/api.js", """
const BASE_URL = 'http://localhost:8000/api';
export const API = {
    async get(endpoint) {
        const response = await fetch(`${BASE_URL}${endpoint}`);
        if (!response.ok) throw new Error('Network response was not ok');
        return await response.json();
    }
};
""")

# 4. สร้าง src/plugins/research/index.js
create_file("src/plugins/research/index.js", """
import { initSidebar } from './sidebar.js';
import { initInsights } from './insights.js';

export async function activateResearchPlugin() {
    console.log("🧩 Research Plugin Activating...");
    await initSidebar();
    await initInsights();
}
""")

# 5. สร้าง src/plugins/research/sidebar.js
create_file("src/plugins/research/sidebar.js", """
import { API } from '../../core/api.js';

export async function initSidebar() {
    const sidebar = document.getElementById('app-sidebar');
    sidebar.innerHTML = '<div class="p-4 font-bold border-b">Research Files</div><ul id="file-list" class="flex-1 overflow-y-auto"></ul>';
    
    try {
        const data = await API.get('/projects?user_id=1');
        const list = document.getElementById('file-list');
        data.forEach(p => {
            const li = document.createElement('li');
            li.className = "p-3 hover:bg-indigo-50 cursor-pointer text-sm border-b transition-all";
            li.textContent = p.name || p.filename;
            li.onclick = () => {
                // ส่ง Event แจ้งว่าเลือกไฟล์แล้ว
                window.dispatchEvent(new CustomEvent('fileSelected', { detail: { id: p.id } }));
            };
            list.appendChild(li);
        });
    } catch (err) {
        console.error("Sidebar Error:", err);
    }
}
""")

# 6. สร้าง src/plugins/research/insights.js (ดึง 409 รายการ)
create_file("src/plugins/research/insights.js", """
import { API } from '../../core/api.js';

export async function initInsights() {
    const container = document.getElementById('app-insights');
    container.innerHTML = '<div class="p-4 text-gray-400">Select a file to see insights</div>';

    window.addEventListener('fileSelected', async (e) => {
        container.innerHTML = '<div class="p-4 italic">Loading 409 items...</div>';
        try {
            const data = await API.get(`/research/results?project_id=${e.detail.id}`);
            container.innerHTML = '<div class="p-4 font-bold border-b bg-gray-50">Intelligence Insights</div><div id="insights-content" class="overflow-y-auto"></div>';
            const content = document.getElementById('insights-content');
            data.forEach(item => {
                const card = document.createElement('div');
                card.className = "m-2 p-3 bg-white border rounded shadow-sm text-xs border-l-4 border-purple-500";
                card.innerHTML = `<strong>${item.entity || 'Entity'}</strong><p class="mt-1 text-gray-600">${item.summary || item.content}</p>`;
                content.appendChild(card);
            });
        } catch (err) {
            container.innerHTML = '<div class="p-4 text-red-500">Error loading data</div>';
        }
    });
}
""")

print("\\n🚀 โครงสร้าง Frontend แบบ Plugin พร้อมใช้งานแล้วในโฟลเดอร์ /frontend")