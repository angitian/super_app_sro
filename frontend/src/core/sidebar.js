/**
 * core/sidebar.js
 * Left sidebar tree and context logic
 */
import { state } from './state.js';

const collapsedProjects = new Set();

export async function loadSidebarContext() {
    // ✅ จุดที่ 1: ตรวจสอบว่ามีที่แสดงผลไหม ถ้าโดนปิดใน HTML แล้วให้หยุดทำงานทันที
    const treeContainer = document.getElementById('context-tree');
    if (!treeContainer) {
        console.log('[Sidebar] Context Tree is disabled/hidden.');
        return;
    }

    try {
        const uid = state.currentUser?.id || 1;
        const res = await fetch(`/api/projects/tree?user_id=${uid}`);
        const json = await res.json();

        if (json?.status !== 'success' || !json?.data?.data || json.data.data.length === 0) {
            treeContainer.innerHTML = '<div class="text-[11px] text-slate-400 text-center py-4 font-bold uppercase">ไม่พบข้อมูลในระบบ</div>';
            return;
        }

        let html = '';
        json.data.data.forEach(p => {
            const isProjSelected = state.selectedProjects.includes(p.id);
            const isCollapsed = collapsedProjects.has(p.id);

            if (isProjSelected) {
                const headerProj = document.getElementById('header-project');
                if (headerProj) headerProj.textContent = p.project_name;
            }

            // ดึงข้อมูล sources จาก p.sources โดยตรง ไม่ต้อง fetch เพิ่มเติม
            const sources = p.sources || [];
            const allSelected = sources.length > 0 && sources.every(s => state.selectedSources.includes(s.source_id));

            html += `
            <div class="project-node mb-3">
                <div class="flex items-center justify-between group px-1">
                    <div class="flex items-center space-x-2 flex-1 overflow-hidden">
                        <button onclick="toggleCollapse(${p.id})" class="p-1 hover:bg-slate-100 rounded transition-colors text-slate-400">
                            <i data-feather="${isCollapsed ? 'chevron-right' : 'chevron-down'}" class="w-3.5 h-3.5"></i>
                        </button>
                        <input type="checkbox" id="chk-p-${p.id}" onchange="toggleProject(${p.id}, this.checked)" ${isProjSelected || allSelected ? 'checked' : ''} 
                               class="w-4 h-4 rounded border-slate-300 bg-white text-brand-indigo focus:ring-brand-indigo/20 cursor-pointer">
                        <label for="chk-p-${p.id}" class="text-sm font-bold text-slate-700 cursor-pointer group-hover:text-brand-indigo transition-colors truncate" title="${p.project_name}">
                            ${p.project_name} <span class="text-[10px] text-slate-400 font-normal ml-1">(${sources.length})</span>
                        </label>
                    </div>
                </div>
                
                <div id="sources-proj-${p.id}" class="pl-9 mt-2 space-y-2 ml-1 ${isCollapsed ? 'hide' : ''}">
            `;

            sources.forEach(s => {
                const isSourceSelected = state.selectedSources.includes(s.source_id) || isProjSelected;
                // เพิ่ม class ตามสถานะของ source
                let statusClass = '';
                if (s.status === 'completed') {
                    statusClass = 'text-emerald-500';
                } else if (s.status === 'failed') {
                    statusClass = 'text-rose-500';
                } else {
                    statusClass = 'text-slate-400';
                }

                html += `
                    <div class="flex items-center justify-between group/item py-0.5 pr-2">
                        <div class="flex items-center space-x-2 overflow-hidden flex-1">
                            <input type="checkbox" id="chk-s-${s.source_id}" onchange="toggleSource(${s.source_id}, ${p.id}, this.checked)" ${isSourceSelected ? 'checked' : ''}
                                   class="w-3.5 h-3.5 rounded border-slate-200 bg-white text-purple-600 focus:ring-purple-200 cursor-pointer">
                            <label for="chk-s-${s.source_id}" class="text-[11px] font-bold text-slate-500 cursor-pointer hover:text-purple-600 transition-colors truncate" title="${s.display_name}">
                                ${s.display_name}
                            </label>
                            <i data-feather="circle" class="w-2 h-2 ml-1 ${statusClass}"></i>
                        </div>
                        
                        <div class="relative flex-shrink-0 opacity-0 group-hover/item:opacity-100 transition-opacity">
                            <button onclick="toggleFileMenu(event, ${s.source_id})" class="p-1 hover:bg-slate-100 rounded text-slate-400 hover:text-brand-indigo">
                                <i data-feather="more-vertical" class="w-3 h-3"></i>
                            </button>
                            <div id="file-menu-${s.source_id}" class="hide absolute right-0 top-6 w-32 glass border border-black/5 rounded-xl shadow-xl z-30 overflow-hidden flex flex-col py-1">
                                <button onclick="viewPaperDetail(${s.source_id})" class="px-4 py-2 text-left text-[10px] font-bold text-slate-600 hover:bg-indigo-50 hover:text-brand-indigo transition-colors flex items-center">
                                    <i data-feather="eye" class="w-3 h-3 mr-2"></i> ดูรายละเอียด
                                </button>
                                <button onclick="deletePaper(${s.source_id})" class="px-4 py-2 text-left text-[10px] font-bold text-rose-500 hover:bg-rose-50 transition-colors flex items-center">
                                    <i data-feather="trash-2" class="w-3 h-3 mr-2"></i> ลบเอกสาร
                                </button>
                            </div>
                        </div>
                    </div>
                `;
            });

            html += `</div></div>`;
        });

        treeContainer.innerHTML = html;
        if (window.feather) feather.replace();
    } catch (err) {
        console.error('[Sidebar] Load error:', err);
    }
}

window.toggleCollapse = function (pid) {
    if (collapsedProjects.has(pid)) collapsedProjects.delete(pid);
    else collapsedProjects.add(pid);
    loadSidebarContext();
};

window.toggleFileMenu = function (event, sid) {
    event.stopPropagation();
    const menu = document.getElementById(`file-menu-${sid}`);
    const wasVisible = menu && !menu.classList.contains('hide');

    // Hide all menus first
    document.querySelectorAll('[id^="file-menu-"]').forEach(el => el.classList.add('hide'));

    if (menu && !wasVisible) {
        menu.classList.remove('hide');
        // Add one-time listener to close menu on click outside
        const close = () => {
            menu.classList.add('hide');
            document.removeEventListener('click', close);
        };
        setTimeout(() => document.addEventListener('click', close), 10);
    }
};

window.toggleProject = function (pid, isChecked) {
    if (isChecked) {
        if (!state.selectedProjects.includes(pid)) state.selectedProjects.push(pid);
    } else {
        state.selectedProjects = state.selectedProjects.filter(id => id !== pid);
        state.selectedSources = [];
    }
    loadSidebarContext();
    document.dispatchEvent(new CustomEvent('sro:sidebar-selection-changed'));
};

window.toggleSource = function (sid, pid, isChecked) {
    if (isChecked) {
        if (!state.selectedSources.includes(sid)) state.selectedSources.push(sid);
    } else {
        state.selectedSources = state.selectedSources.filter(id => id !== sid);
        if (state.selectedProjects.includes(pid)) {
            state.selectedProjects = state.selectedProjects.filter(id => id !== pid);
        }
    }
    loadSidebarContext();
    document.dispatchEvent(new CustomEvent('sro:sidebar-selection-changed'));
};

window.refreshContextTree = loadSidebarContext;

// LISTENERS TO OTHER MODULES
document.addEventListener('sro:project-changed', () => {
    loadSidebarContext();
});

document.addEventListener('sro:project-created', () => {
    const appView = document.getElementById('view-app');
    if (appView && !appView.classList.contains('hide')) {
        loadSidebarContext();
    }
});
