/**
 * core/selector.js
 * Plugin selection screen logic.
 */

import { state } from './state.js';
import { switchView, switchSubView } from './router.js';

/**
 * Initializes the selector view by fetching projects and rendering cards.
 */
export async function initSelector() {
    console.log("[Selector] Initializing Selector View...");
    try {
        const uid = state.currentUser?.id || 1;
        const res = await fetch(`/api/projects?user_id=${uid}`);
        const json = await res.json();

        if (json.status === 'success' && json.data) {
            populateProjectCards(json.data);
            populateLegacyDropdown(json.data);
        }
    } catch (err) {
        console.error('[Selector] initSelector error:', err);
    }
}

/**
 * Populates the large project cards (Senior-friendly)
 */
function populateProjectCards(projects) {
    const container = document.getElementById('project-cards-container');
    if (!container) return;

    if (projects.length === 0) {
        container.innerHTML = `
            <div class="col-span-full p-20 glass border-2 border-dashed border-slate-200 rounded-[3rem] text-center">
                <div class="w-20 h-20 bg-slate-50 rounded-full flex items-center justify-center mx-auto mb-6">
                    <i data-feather="folder-plus" class="w-10 h-10 text-slate-300"></i>
                </div>
                <h3 class="text-2xl font-bold mb-2 text-slate-900">ยังไม่มีโปรเจกต์งานวิจัย</h3>
                <p class="text-muted mb-8 text-slate-600">เริ่มสร้างโปรเจกต์แรกของคุณเพื่อเริ่มการวิเคราะห์ข้อมูล</p>
                <button onclick="document.getElementById('modal-new-project').classList.remove('hide')" class="bg-brand-indigo text-white px-10 py-4 rounded-2xl font-bold shadow-lg shadow-indigo-500/20 hover:scale-105 transition-all">
                    + สร้างโปรเจกต์ใหม่
                </button>
            </div>
        `;
        if (window.feather) feather.replace();
        return;
    }

    container.innerHTML = '';
    projects.forEach(p => {
        const card = document.createElement('div');
        card.className = 'senior-card glass rounded-[2.5rem] p-10 flex flex-col items-start relative group';
        card.onclick = () => {
            changeProject(p.id);
            selectPlugin('research');
        };

        card.innerHTML = `
            <div class="flex justify-between items-start w-full mb-8">
                <div class="w-14 h-14 bg-brand-indigo/10 rounded-2xl flex items-center justify-center text-brand-indigo font-black text-xl">
                    ${p.id}
                </div>
                <div class="bg-emerald-50 text-emerald-600 px-3 py-1 rounded-full text-[10px] font-black uppercase tracking-widest">
                    พร้อมใช้งาน
                </div>
            </div>
            <h3 class="text-2xl font-bold mb-2 text-slate-900 leading-tight">${p.project_name}</h3>
            <p class="text-slate-600 text-sm line-clamp-2 mb-8">${p.objective || 'ไม่มีจุดประสงค์การวิจัยระบุไว้'}</p>
            
            <div class="mt-auto w-full pt-6 border-t border-black/5 flex items-center justify-between group-hover:text-brand-indigo transition-all">
                <span class="font-bold text-sm">เข้าสู่พื้นที่วิจัย</span>
                <i data-feather="arrow-right" class="w-5 h-5 transform group-hover:translate-x-1 transition-all"></i>
            </div>
        `;
        container.appendChild(card);
    });

    if (window.feather) feather.replace();
}

/**
 * Fallback for legacy dropdowns if they still exist
 */
function populateLegacyDropdown(projects) {
    const selector = document.getElementById('project-selector');
    if (!selector) return;
    selector.innerHTML = projects.map(p => `
        <option value="${p.id}">ID: ${p.id} | ${p.project_name}</option>
    `).join('');
}

/**
 * Handles plugin selection and view switching
 */
export function selectPlugin(type) {
    if (type !== 'research') {
        alert('ระบบนี้ยังไม่เปิดใช้งานในเวอร์ชันนี้');
        return;
    }
    switchView('view-app');
    switchSubView('dashboard');
}

/**
 * Changes the active project and refreshes UI
 */
export function changeProject(pid) {
    state.selectedProjects = [parseInt(pid)];
    state.selectedSources = [];
    console.log(`[Selector] Switched Project to: ${pid}`);

    loadSidebarContext();
}

const collapsedProjects = new Set();
const openMenus = new Set();

/**
 * Fetches and builds the Sidebar Context Tree (Thai labels)
 */
export async function loadSidebarContext() {
    try {
        const uid = state.currentUser?.id || 1;
        const res = await fetch(`/api/projects/tree?user_id=${uid}`);
        const json = await res.json();
        const treeContainer = document.getElementById('context-tree');

        if (!treeContainer) return;

        if (json.status !== 'success' || !json.data || json.data.length === 0) {
            treeContainer.innerHTML = '<div class="text-[11px] text-slate-400 text-center py-4 font-bold uppercase">ไม่พบข้อมูลในระบบ</div>';
            return;
        }

        let html = '';
        json.data.forEach(p => {
            const isProjSelected = state.selectedProjects.includes(p.id);
            const isCollapsed = collapsedProjects.has(p.id);

            if (isProjSelected) {
                const headerProj = document.getElementById('header-project');
                if (headerProj) headerProj.textContent = p.project_name;
            }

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
                html += `
                    <div class="flex items-center justify-between group/item py-0.5 pr-2">
                        <div class="flex items-center space-x-2 overflow-hidden flex-1">
                            <input type="checkbox" id="chk-s-${s.source_id}" onchange="toggleSource(${s.source_id}, ${p.id}, this.checked)" ${isSourceSelected ? 'checked' : ''}
                                   class="w-3.5 h-3.5 rounded border-slate-200 bg-white text-purple-600 focus:ring-purple-200 cursor-pointer">
                            <label for="chk-s-${s.source_id}" class="text-[11px] font-bold text-slate-500 cursor-pointer hover:text-purple-600 transition-colors truncate" title="${s.display_name}">
                                ${s.display_name}
                            </label>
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
        console.error('[Selector] Sidebar load error:', err);
    }
}

// Global Context Handlers (Exposed to window)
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
        // Also clear specific sources for this project since whole project is selected
        // (Optional: depending on how you want selection to behave)
    } else {
        state.selectedProjects = state.selectedProjects.filter(id => id !== pid);
        state.selectedSources = []; // Clear all specific sources if any project is unticked for simplicity in this version
    }
    loadSidebarContext();
};

window.toggleSource = function (sid, pid, isChecked) {
    if (isChecked) {
        if (!state.selectedSources.includes(sid)) state.selectedSources.push(sid);
    } else {
        state.selectedSources = state.selectedSources.filter(id => id !== sid);
        // If we untick a source, we must untick the parent project
        if (state.selectedProjects.includes(pid)) {
            state.selectedProjects = state.selectedProjects.filter(id => id !== pid);
        }
    }
    loadSidebarContext();
};

window.createProject = async function () {
    const nameInput = document.getElementById('new-project-name');
    const objInput = document.getElementById('new-project-objective');

    if (!nameInput || !nameInput.value.trim()) {
        alert('กรุณาระบุชื่อโปรเจกต์งานวิจัย');
        return;
    }

    try {
        const payload = {
            project_name: nameInput.value.trim(),
            objective: objInput ? objInput.value.trim() : "",
            user_id: state.currentUser?.id || 1
        };

        const res = await fetch('/api/projects', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const json = await res.json();

        if (json.status === 'success' && json.data?.id) {
            if (window.closeModal) window.closeModal('modal-new-project');
            nameInput.value = '';
            if (objInput) objInput.value = '';

            // Re-init the selector to show new card
            await initSelector();

            // If in app view, refresh sidebar
            const appView = document.getElementById('view-app');
            if (appView && !appView.classList.contains('hide')) {
                await loadSidebarContext();
            }
        } else {
            alert('ล้มเหลวในการสร้างโปรเจกต์: ' + (json.detail || 'เกิดข้อผิดพลาดไม่ทราบสาเหตุ'));
        }
    } catch (err) {
        console.error('[Selector] Create project error:', err);
        alert('เกิดข้อผิดพลาดในการเชื่อมต่อระบบ');
    }
};

window.refreshContextTree = loadSidebarContext;
window.selectPlugin = selectPlugin;
window.changeProject = changeProject;
window.showSelector = () => switchView('view-selector');
window.logout = () => window.location.reload(); // Simple logout for now
