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