/**
 * core/projects.js
 * Project grid and creation logic
 */
import { state } from './state.js';
import { switchView, switchSubView } from './router.js';
import { closeModal } from '../utils/ui.js';

let allProjectsData = []; 
/**
 * Initializes the selector view by fetching projects and rendering cards.
 */
export async function initSelector() {
    console.log("[Projects] Initializing Projects View...");
    try {
        const uid = state.currentUser?.id || 1;
        const res = await fetch(`/api/projects?user_id=${uid}`);
        const json = await res.json();

        if (json.status === 'success' && json.data) {
            populateProjectCards(json.data);
            populateLegacyDropdown(json.data);
        }
    } catch (err) {
        console.error('[Projects] initSelector error:', err);
    }
}

/**
 * Populates the large project cards (Senior-friendly)
 */
function populateProjectCards(projects) {
    allProjectsData = projects;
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
            <div class="flex justify-between items-start w-full mb-4">
                <div class="w-14 h-14 bg-brand-indigo/10 rounded-2xl flex items-center justify-center text-brand-indigo">
                    <i data-feather="folder" class="w-6 h-6"></i>
                </div>
                <div class="bg-emerald-50 text-emerald-600 px-3 py-1 rounded-full text-[10px] font-black uppercase tracking-widest">
                    พร้อมใช้งาน
                </div>
            </div>
            <h3 class="text-2xl font-bold mb-1 text-slate-900 leading-tight">${p.project_name}</h3>
            <p class="text-slate-400 text-xs mb-4">
                <i data-feather="calendar" class="w-3 h-3 mr-1"></i>
                ${new Date(p.created_at).toLocaleDateString('th-TH', { day: 'numeric', month: 'short', year: 'numeric' })}
            </p>
            <p class="text-slate-600 text-sm line-clamp-2 mb-6">${p.objective || 'ไม่มีจุดประสงค์การวิจัยระบุไว้'}</p>
            
            <div class="mt-auto w-full pt-4 border-t border-black/5 flex items-center justify-between group-hover:text-brand-indigo transition-all">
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
    const selectedProjectId = parseInt(pid);
    
    // ค้นหาข้อมูลโปรเจคที่สมบูรณ์จาก allProjectsData
    const selectedProject = allProjectsData.find(p => p.id === selectedProjectId);

    if (selectedProject) {
        state.currentProject = selectedProject; // <--- เก็บข้อมูลโปรเจคทั้งหมด (รวม sources) ลง state
        console.log(`[Projects] Switched to Project:`, state.currentProject);
    } else {
        console.error(`[Projects] Could not find project data for ID: ${selectedProjectId}`);
        // อาจจะต้องเคลียร์ state หรือแสดง error
        state.currentProject = null;
    }

    state.selectedProjects = [selectedProjectId]; // ยังคงเก็บไว้เพื่อความเข้ากันได้
    state.selectedSources = []; // เคลียร์ sources ที่เคยเลือกไว้

    // Dispatch event เพื่อบอกส่วนอื่นๆ ของแอปว่าโปรเจคได้เปลี่ยนไปแล้ว
    document.dispatchEvent(new CustomEvent('projectSelected'));
}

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

        const res = await fetch('/api/projects/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const json = await res.json();

        if (json.status === 'success' && json.data?.id) {
            closeModal('modal-new-project');
            nameInput.value = '';
            if (objInput) objInput.value = '';

            // Refresh project cards
            await initSelector();

            // Dispatch event to also update sidebar
            document.dispatchEvent(new CustomEvent('sro:project-created'));
        } else {
            alert('ล้มเหลวในการสร้างโปรเจกต์: ' + (json.detail || 'เกิดข้อผิดพลาดไม่ทราบสาเหตุ'));
        }
    } catch (err) {
        console.error('[Projects] Create project error:', err);
        alert('เกิดข้อผิดพลาดในการเชื่อมต่อระบบ');
    }
};

window.selectPlugin = selectPlugin;
window.changeProject = changeProject;
window.showSelector = () => switchView('view-selector');
window.logout = () => window.location.reload();
window.openModal = (id) => {
    const modal = document.getElementById(id);
    if (modal) modal.classList.remove('hide');
}

window.closeModal = (id) => {
    const modal = document.getElementById(id);
    if (modal) modal.classList.add('hide');
}
