/**
 * plugins/research/papers.js
 * Research Hub - Paper Vault: List, detail modal, and delete actions.
 */

import { state } from '../../core/state.js';

/**
 * Fetches and renders the list of uploaded papers.
 */
export async function loadPapers() {
    const container = document.getElementById('sub-papers');
    if (!container) return;

    // Build base skeleton if missing
    if (!document.getElementById('vault-projects-container')) {
        container.innerHTML = buildPaperListHTML();
        if (window.feather) feather.replace();
    }

    const vaultContainer = document.getElementById('vault-projects-container');
    if (!vaultContainer) return;

    vaultContainer.innerHTML = `<div class="p-10 text-center text-slate-400 text-[11px] uppercase tracking-widest font-black">กำลังเชื่อมต่อคลังข้อมูล...</div>`;

    try {
        const uid = state.currentUser?.id || 1;

        if (!state.selectedProjects || state.selectedProjects.length === 0) {
            vaultContainer.innerHTML = `<div class="p-20 text-center text-slate-500 font-bold glass rounded-[2.5rem]">กรุณาเลือกโปรเจกต์งานวิจัยจากแถบเมนู "คลังข้อมูล" ทางซ้ายก่อนครับ</div>`;
            return;
        }

        // 1. Fetch Projects to get details (Name, Objective)
        const projRes = await fetch(`/api/projects?user_id=${uid}`);
        const projJson = await projRes.json();
        const allProjects = projJson?.data?.data || [];
        const activeProjects = allProjects.filter(p => state.selectedProjects.includes(p.id));

        // 2. Fetch Sources
        const queryStr = state.selectedProjects.map(id => `project_id=${id}`).join('&');
        const sourceRes = await fetch(`/api/sources?${queryStr}&user_id=${uid}`);
        const sourceJson = await sourceRes.json();
        let sources = sourceJson?.data?.data || [];

        if (state.selectedSources && state.selectedSources.length > 0) {
            sources = sources.filter(s => state.selectedSources.includes(s.id));
        }

        if (activeProjects.length === 0) {
            vaultContainer.innerHTML = `<div class="p-20 text-center text-slate-400 font-bold glass rounded-[2.5rem]">ไม่พบข้อมูลโปรเจกต์ครับ</div>`;
            return;
        }

        const statusThai = {
            completed: 'วิเคราะห์เสร็จสิ้น',
            processing: 'กำลังวิเคราะห์',
            pending: 'รอคอย',
            failed: 'ผิดพลาด'
        };

        // 3. Build HTML
        vaultContainer.innerHTML = activeProjects.map(proj => {
            const projSources = sources.filter(s => s.project_id === proj.id);
            const totalFiles = projSources.length;

            // Calculate project completion %
            let totalChunks = 0;
            let processedChunks = 0;
            projSources.forEach(s => {
                totalChunks += s.total_chunks || 0;
                processedChunks += s.processed_chunks || 0;
                // If status is completed but chunks are 0 (e.g. legacy data), fake it for display
                if (s.status === 'completed' && s.total_chunks === 0) {
                    totalChunks += 1;
                    processedChunks += 1;
                }
            });
            const projPct = totalChunks > 0 ? Math.min(100, Math.round((processedChunks / totalChunks) * 100)) : (totalFiles === 0 ? 0 : (projSources.every(s => s.status === 'completed') ? 100 : 0));

            // Build files TRs
            const filesHTML = projSources.length === 0 ?
                `<tr><td colspan="5" class="px-8 py-10 text-center text-slate-400 font-bold text-sm">ไม่มีไฟล์เอกสารในโปรเจกต์นี้</td></tr>` :
                projSources.map(paper => {
                    console.log("Data received for paper:", paper);
                    const meta = paper.metadata?.ai_metadata || {};
                    const displayTitle = paper.ai_title || paper.filename;

                    let authors = '-';
                    // The 'authors' from the DB is a JSON string, e.g., '["Author A", "Author B"]'
                    if (paper.ai_authors) {
                        try {
                            // We need to parse the JSON string first
                            const authorList = JSON.parse(paper.ai_authors);
                            if (Array.isArray(authorList) && authorList.length > 0) {
                                authors = authorList.join(', ');
                            }
                        } catch (e) {
                            // If it's not a valid JSON string, display it as is
                            authors = paper.ai_authors;
                        }
                    }
                    const year = paper.ai_year || '';
                    const abstract = paper.ai_summary || '-';
                    const pct = paper.total_chunks > 0 ? Math.round((paper.processed_chunks / paper.total_chunks) * 100) : (paper.status === 'completed' ? 100 : 0);
                    const isComplete = paper.status === 'completed';

                    return `
                    <tr class="border-b border-black/5 hover:bg-slate-50 transition-colors group">
                        <!-- ชื่อบทความและไฟล์ -->
                        <td class="px-6 py-6 align-top">
                            <div class="flex flex-col">
                                <span class="text-[14px] font-bold text-slate-900 leading-tight mb-2" title="${displayTitle.replace(/"/g, '&quot;')}">${displayTitle}</span>
                                <span class="text-[11px] text-slate-500 flex items-center bg-slate-100 px-2 py-1 rounded w-max"><i data-feather="file" class="w-3 h-3 mr-1.5"></i><span class="truncate max-w-[200px]" title="${paper.filename}">${paper.filename}</span></span>
                            </div>
                        </td>
                        
                        <!-- ผู้แต่ง / ปีที่พิมพ์ -->
                        <td class="px-6 py-6 align-top text-[12px] text-slate-700">
                            <div class="font-bold flex items-center mb-1.5 text-slate-800"><i data-feather="user" class="w-3.5 h-3.5 mr-1.5 text-brand-indigo"></i> <span class="line-clamp-2">${authors || '-'}</span></div>
                            <div class="flex items-center text-slate-500 font-medium"><i data-feather="calendar" class="w-3.5 h-3.5 mr-1.5"></i> ${year || '-'}</div>
                        </td>
                        
                        <!-- Abstract -->
                        <td class="px-6 py-6 align-top">
                            <p class="text-[12px] text-slate-600 leading-relaxed line-clamp-3 bg-white p-3 rounded-xl border border-slate-100 shadow-sm" title="${abstract.replace(/"/g, '&quot;')}">${abstract}</p>
                        </td>
                        
                        <!-- สถานะการสกัด -->
                        <td class="px-6 py-6 align-top">
                            <div class="flex flex-col space-y-2.5">
                                <div class="flex items-center space-x-2 bg-white px-3 py-1.5 rounded-lg border border-slate-100 shadow-sm w-max">
                                    <span class="w-2.5 h-2.5 rounded-full ${isComplete ? 'bg-emerald-500 shadow-[0_0_10px_rgba(16,185,129,0.3)]' : 'bg-amber-500 animate-pulse'}"></span>
                                    <span class="text-[11px] font-black uppercase tracking-widest ${isComplete ? 'text-emerald-600' : 'text-amber-600'}">${statusThai[paper.status] || paper.status}</span>
                                </div>
                                <div class="flex items-center space-x-3">
                                    <div class="flex-1 bg-slate-100 rounded-full h-2 w-full overflow-hidden border border-black/5">
                                        <div class="bg-${isComplete ? 'emerald-500' : 'amber-500'} h-full rounded-full transition-all duration-700 shadow-sm" style="width: ${pct}%"></div>
                                    </div>
                                    <span class="text-[11px] text-slate-500 font-black">${pct}%</span>
                                </div>
                            </div>
                        </td>
                        
                        <!-- ปุ่มกดดูรายละเอียด / แก้ไข -->
                        <td class="px-6 py-6 align-top text-right w-36">
                            <div class="flex flex-col gap-2">
                                <button onclick="viewPaperDetail(${paper.id})" class="px-3 py-2 bg-indigo-50 hover:bg-brand-indigo rounded-xl text-brand-indigo hover:text-white transition-all shadow-sm flex items-center justify-center font-bold text-xs" title="ดูรายละเอียด">
                                    <i data-feather="eye" class="w-3.5 h-3.5 mr-1.5"></i> ดูแบบเต็ม
                                </button>
                                <button onclick="deletePaper(${paper.id})" class="px-3 py-2 bg-white hover:bg-rose-500 rounded-xl text-rose-500 hover:text-white transition-all shadow-sm border border-rose-100 flex items-center justify-center font-bold text-xs" title="ลบเอกสาร">
                                    <i data-feather="trash-2" class="w-3.5 h-3.5 mr-1.5"></i> ลบข้อมูล
                                </button>
                            </div>
                        </td>
                    </tr>`;
                }).join('');

            return `
            <div class="project-vault-card glass rounded-[2.5rem] mb-6 overflow-hidden border border-black/5 shadow-sm transition-all duration-300">
                <!-- Header -->
                <div class="flex flex-col lg:flex-row justify-between p-6 lg:p-8 bg-slate-50/80 cursor-pointer group hover:bg-slate-100 transition-colors" onclick="toggleVaultAccordion(${proj.id})">
                    <div class="flex-1 pr-4">
                        <div class="flex items-center space-x-4 mb-2">
                            <h3 class="font-bold text-2xl lg:text-3xl text-slate-900 group-hover:text-brand-indigo transition-colors flex items-center">
                                <span id="v-proj-name-${proj.id}">${proj.project_name}</span>
                                
                                <button onclick="event.stopPropagation(); goToUploadForProject(${proj.id})" 
                                        class="ml-3 p-2 bg-emerald-50 text-emerald-600 rounded-full hover:bg-emerald-500 hover:text-white transition-all shadow-sm flex items-center justify-center" 
                                        title="เพิ่มเอกสารใหม่เข้าโปรเจกต์นี้">
                                    <i data-feather="plus" class="w-4 h-4"></i>
                                </button>
                            </h3>
                            <button onclick="event.stopPropagation(); editProjectModal(${proj.id}, '${proj.project_name.replace(/'/g, "\\'")}', '${(proj.objective || '').replace(/'/g, "\\'")}')" 
                                    class="px-4 py-2 rounded-xl bg-white border-2 border-slate-200 text-brand-indigo hover:text-white hover:bg-brand-indigo hover:border-brand-indigo transition-all shadow-sm flex items-center" title="แก้ไขโปรเจกต์">
                                <i data-feather="edit-2" class="w-4 h-4 mr-2"></i>
                                <span class="text-sm font-bold">แก้ไขโปรเจกต์</span>
                            </button>
                        </div>
                        <p class="text-base text-slate-500 max-w-3xl line-clamp-2 mt-2" id="v-proj-obj-${proj.id}">
                            ${proj.objective ? `เป้าหมาย: ${proj.objective}` : '<span class="italic opacity-50">ไม่มีจุดประสงค์การวิจัยระบุไว้ (กดแก้ไขเพื่อเพิ่มเป้าหมาย)</span>'}
                        </p>
                    </div>
                    <div class="flex items-center gap-6 mt-6 lg:mt-0 ml-auto">
                        <div class="text-right">
                            <span class="block text-3xl font-black text-brand-indigo leading-none mb-1">${totalFiles}</span>
                            <span class="text-[10px] uppercase font-bold tracking-widest text-slate-400">ไฟล์เอกสาร</span>
                        </div>
                        <div class="w-px h-10 bg-slate-200"></div>
                        <div class="text-right">
                            <span class="block text-3xl font-black ${projPct === 100 ? 'text-emerald-500' : 'text-amber-500'} leading-none mb-1">${projPct}%</span>
                            <span class="text-[10px] uppercase font-bold tracking-widest text-slate-400">ภาพรวมสกัดสำเร็จ</span>
                        </div>
                        <div class="ml-4 w-12 h-12 rounded-full bg-white flex items-center justify-center shadow-md text-brand-indigo transition-transform">
                            <i data-feather="chevron-down" class="w-6 h-6 transform transition-transform duration-300" id="v-icon-${proj.id}"></i>
                        </div>
                    </div>
                </div>
                
                <!-- Body -->
                <div class="p-0 border-t border-black/5 hide" id="v-body-${proj.id}">
                    <div class="overflow-x-auto">
                        <table class="w-full text-left min-w-[900px]">
                            <thead class="bg-indigo-50/50 border-b border-indigo-100 text-sm font-black text-slate-700">
                                <tr>
                                    <th class="px-6 py-5 w-[25%]"><i data-feather="book-open" class="w-4 h-4 inline mr-2 text-indigo-400"></i>ชื่อบทความ / ไฟล์</th>
                                    <th class="px-6 py-5 w-[15%]"><i data-feather="users" class="w-4 h-4 inline mr-2 text-indigo-400"></i>ผู้แต่ง / ปีที่พิมพ์</th>
                                    <th class="px-6 py-5 w-[35%]"><i data-feather="align-left" class="w-4 h-4 inline mr-2 text-indigo-400"></i>สรุปประเด็นสำคัญ (AI Summary)</th>
                                    <th class="px-6 py-5 w-[15%]"><i data-feather="activity" class="w-4 h-4 inline mr-2 text-indigo-400"></i>สถานะการสกัด</th>
                                    <th class="px-6 py-5 text-right"><i data-feather="settings" class="w-4 h-4 inline mr-2 text-indigo-400"></i>จัดการ</th>
                                </tr>
                            </thead>
                            <tbody class="divide-y divide-black/5 bg-white">
                                ${filesHTML}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>`;
        }).join('');

        if (window.feather) feather.replace();
        injectEditModalHTML(); // Ensure the edit modal is injected
    } catch (err) {
        console.error('[Papers] Load error:', err);
        vaultContainer.innerHTML = `<div class="p-10 text-center text-rose-600 font-bold glass rounded-2xl">เกิดข้อผิดพลาดในการเชื่อมต่อคลังข้อมูล</div>`;
    }
}

export async function viewPaperDetail(id) {
    try {
        const uid = state.currentUser?.id || 1;
        const res = await fetch(`/api/sources/${id}?user_id=${uid}`);
        const result = await res.json();

        if (result.status === 'success') {
            const d = result.data.data;
            const meta = (typeof d.metadata_json === 'string' ? JSON.parse(d.metadata_json) : d.metadata_json)?.ai_metadata || {};

            document.getElementById('modal-title').textContent = d.filename;
            document.getElementById('detail-status').textContent = d.status.toUpperCase();
            document.getElementById('detail-sro').textContent = `${d.sro_count ?? 0} ข้อมูลความสัมพันธ์ (SRO)`;
            document.getElementById('detail-chunks').textContent = `${d.processed_chunks} / ${d.total_chunks} ส่วนที่ประมวลผลแล้ว`;
            document.getElementById('detail-date').textContent = new Date(d.created_at).toLocaleDateString('th-TH');

            const aiSection = document.getElementById('detail-ai-metadata');
            if (aiSection) {
                if (meta.title || meta.abstract) {
                    aiSection.classList.remove('hide');
                    document.getElementById('detail-ai-title').textContent = meta.title || 'ไม่ระบุชื่อเรื่อง';
                    document.getElementById('detail-authors').textContent = Array.isArray(meta.authors) ? meta.authors.join(', ') : (meta.authors || 'ไม่ระบุผู้แต่ง');
                    document.getElementById('detail-year').textContent = meta.publication_year || 'ไม่ระบุปี';
                    document.getElementById('detail-abstract').textContent = meta.abstract || meta.key_findings_summary || 'ไม่มีบทคัดย่อในระบบ';
                } else {
                    aiSection.classList.add('hide');
                }
            }

            const delBtn = document.getElementById('detail-delete-btn');
            if (delBtn) {
                delBtn.onclick = () => {
                    closeModal('modal-detail');
                    deletePaper(id);
                };
            }

            const modal = document.getElementById('modal-detail');
            if (modal) modal.classList.remove('hide');
            if (window.feather) feather.replace();
        }
    } catch (err) {
        console.error('[Papers] Detail error:', err);
    }
}

export async function deletePaper(id) {
    if (!confirm('ยืนยันหน้าการลบเอกสารนี้และข้อมูลความสัมพันธ์ (SRO) ทั้งหมดหรือไม่? การลบนี้ไม่สามารถย้อนคืนได้ครับ')) return;
    try {
        const uid = state.currentUser?.id || 1;
        const res = await fetch(`/api/sources/${id}?user_id=${uid}`, { method: 'DELETE' });
        if (res.ok) loadPapers();
    } catch (err) {
        console.error('[Papers] Delete error:', err);
    }
}

function buildPaperListHTML() {
    return `
    <div class="flex flex-col md:flex-row justify-between items-start md:items-end mb-10 space-y-4 md:space-y-0">
        <div>
            <h3 class="text-4xl font-bold tracking-tight text-slate-900">คลังเอกสารงานวิจัย (Intelligence Vault)</h3>
            <p class="text-slate-500 mt-2 text-lg font-medium">จัดการโปรเจกต์และติดตามสถานะการวิเคราะห์ข้อมูลความสัมพันธ์รายเอกสาร</p>
        </div>
        </div>
    
    <div id="vault-projects-container" class="space-y-6"></div>`;
}

// Global UI functions for Papers/Vault
window.toggleVaultAccordion = function (pid) {
    const body = document.getElementById(`v-body-${pid}`);
    const icon = document.getElementById(`v-icon-${pid}`);
    if (body) {
        body.classList.toggle('hide');
        if (icon) {
            icon.style.transform = body.classList.contains('hide') ? 'rotate(0deg)' : 'rotate(180deg)';
        }
    }
};

window.editProjectModal = function (pid, name, obj) {
    let modal = document.getElementById('modal-edit-project');
    if (modal) {
        document.getElementById('edit-project-id').value = pid;
        document.getElementById('edit-project-name').value = name;
        document.getElementById('edit-project-objective').value = obj || '';
        if (window.openModal) openModal('modal-edit-project');
    }
};

window.saveProjectDetails = async function () {
    const pid = document.getElementById('edit-project-id').value;
    const nameInput = document.getElementById('edit-project-name').value.trim();
    const objInput = document.getElementById('edit-project-objective').value.trim();

    if (!nameInput) {
        alert('กรุณาระบุชื่อโปรเจกต์');
        return;
    }

    try {
        const uid = state.currentUser?.id || 1;
        const res = await fetch(`/api/projects/${pid}?user_id=${uid}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ project_name: nameInput, objective: objInput })
        });
        const json = await res.json();

        if (json.status === 'success') {
            if (window.closeModal) closeModal('modal-edit-project');
            // Refresh Vault
            loadPapers();
            // Refresh Sidebar and Top Header via global event
            document.dispatchEvent(new CustomEvent('sro:project-changed'));
        } else {
            alert('อัปเดตล้มเหลว: ' + (json.detail || 'ไม่ทราบสาเหตุ'));
        }
    } catch (err) {
        console.error('[Papers] Save project error:', err);
        alert('เกิดข้อผิดพลาดในการเชื่อมต่อเซิร์ฟเวอร์');
    }
};

function injectEditModalHTML() {
    if (document.getElementById('modal-edit-project')) return;

    const html = `
    <div id="modal-edit-project" class="modal-overlay fixed inset-0 bg-slate-900/60 backdrop-blur-md z-50 flex items-center justify-center hide transition-all duration-300">
        <div class="glass rounded-[2rem] shadow-2xl w-[90%] max-w-lg overflow-hidden border border-white/20 transform transition-all relative">
            
            <div class="absolute top-0 left-0 w-full h-2 bg-gradient-to-r from-emerald-400 to-teal-500"></div>
            
            <!-- Header -->
            <div class="flex justify-between items-center p-8 pb-6 border-b border-black/5 relative">
                <div class="w-16 h-16 bg-emerald-50 text-emerald-500 rounded-2xl flex items-center justify-center absolute -top-8 right-8 shadow-sm">
                    <i data-feather="edit-2" class="w-8 h-8"></i>
                </div>
                <div>
                    <h2 class="text-3xl font-black text-slate-900 tracking-tight">แก้ไขข้อมูลโปรเจกต์</h2>
                    <p class="text-sm text-slate-500 mt-1 font-medium">ปรับปรุงชื่อและเป้าหมายการวิจัย</p>
                </div>
            </div>

            <!-- Body -->
            <div class="p-8 space-y-6 bg-slate-50/50">
                <input type="hidden" id="edit-project-id" />
                
                <div>
                    <label class="block text-xs font-black uppercase tracking-widest text-slate-400 mb-2">ชื่อโปรเจกต์</label>
                    <input type="text" id="edit-project-name" class="w-full px-5 py-4 rounded-xl border border-slate-200 focus:border-emerald-500 focus:ring-4 focus:ring-emerald-500/10 transition-all font-bold text-slate-700 bg-white placeholder-slate-300" placeholder="ระบุชื่อหัวข้อวิจัยที่เข้าใจง่าย">
                </div>
                <div>
                    <label class="block text-xs font-black uppercase tracking-widest text-slate-400 mb-2">จุดประสงค์ (ไม่บังคับ)</label>
                    <textarea id="edit-project-objective" rows="3" class="w-full px-5 py-4 rounded-xl border border-slate-200 focus:border-emerald-500 focus:ring-4 focus:ring-emerald-500/10 transition-all text-sm text-slate-600 bg-white placeholder-slate-300 resize-none" placeholder="อธิบายสั้นๆ ว่าการวิเคราะห์รอบนี้ต้องการศึกษาพฤติกรรมหรือปัจจัยใด..."></textarea>
                </div>
            </div>

            <!-- Footer -->
            <div class="flex justify-end p-8 pt-6 space-x-4 border-t border-black/5 bg-white">
                <button onclick="closeModal('modal-edit-project')" class="px-8 py-3 rounded-xl font-bold text-slate-500 hover:bg-slate-100 transition-colors">ย้อนกลับ</button>
                <button onclick="saveProjectDetails()" class="px-8 py-3 rounded-xl font-bold text-white bg-emerald-500 hover:bg-emerald-600 shadow-lg shadow-emerald-500/30 transition-all active:scale-95 flex items-center">
                    <i data-feather="save" class="w-4 h-4 mr-2"></i> บันทึกข้อมูล
                </button>
            </div>
        </div>
    </div>`;

    document.body.insertAdjacentHTML('beforeend', html);
    if (window.feather) feather.replace();
}

window.viewPaperDetail = viewPaperDetail;
window.deletePaper = deletePaper;

window.goToUploadForProject = function (projectId) {
    console.log(`[Vault] Switching to upload for project: ${projectId}`);

    // 1. ตั้งค่าโปรเจกต์ปัจจุบันใน state (เพื่อให้ระบบจำได้ว่ากำลังทำงานกับโปรเจกต์นี้)
    state.selectedProjects = [projectId];

    // 2. สลับหน้าไปยังหน้าอัปโหลด (ฟังก์ชันจาก router.js)
    if (window.switchSubView) {
        switchSubView('upload');
    }

    // 3. ปรับค่า Dropdown ในหน้าอัปโหลดให้เลือกโปรเจกต์นี้ทันที
    setTimeout(() => {
        const dropdown = document.getElementById('upload-project-select');
        if (dropdown) {
            dropdown.value = projectId;
            // สั่งให้ dropdown ทำงาน (trigger change event) เพื่อให้ UI อัปเดตชื่อโปรเจกต์ที่เลือก
            dropdown.dispatchEvent(new Event('change'));
        }
    }, 150);
};
