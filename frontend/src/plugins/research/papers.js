/**
 * plugins/research/papers.js
 * Research Hub - Paper Vault: List, detail modal, and delete actions.
 */

import { state } from '../../core/state.js';

/**
 * Fetches and renders the list of uploaded papers.
 */
export async function loadPapers() {
    const listBody = document.getElementById('paper-list-body');
    const container = document.getElementById('sub-papers');
    if (!container) return;

    // Build table skeleton if missing
    if (!listBody) {
        container.innerHTML = buildPaperListHTML();
        if (window.feather) feather.replace();
    }

    const tbody = document.getElementById('paper-list-body');
    if (!tbody) return;
    
    tbody.innerHTML = `<tr><td colspan="4" class="px-8 py-10 text-center text-slate-400 text-[11px] uppercase tracking-widest font-black">กำลังเชื่อมต่อคลังข้อมูล...</td></tr>`;

    try {
        const uid = state.currentUser?.id || 1;
        
        if (!state.selectedProjects || state.selectedProjects.length === 0) {
            tbody.innerHTML = `<tr><td colspan="4" class="px-8 py-20 text-center text-slate-500 font-bold">กรุณาเลือกโปรเจกต์งานวิจัยจากแถบเมนู "คลังข้อมูล" ทางซ้ายก่อนครับ</td></tr>`;
            return;
        }

        const queryStr = state.selectedProjects.map(id => `project_id=${id}`).join('&');
        const res = await fetch(`/api/sources?${queryStr}&user_id=${uid}`);
        const json = await res.json();

        let sources = json.data || [];
        
        if (state.selectedSources && state.selectedSources.length > 0) {
            sources = sources.filter(s => state.selectedSources.includes(s.id));
        }

        if (sources.length === 0) {
            tbody.innerHTML = `<tr><td colspan="4" class="px-8 py-20 text-center text-slate-400 font-bold">ไม่พบเอกสารในโปรเจกต์ที่เลือกครับ</td></tr>`;
            return;
        }

        tbody.innerHTML = sources.map(paper => {
            const meta = paper.metadata?.ai_metadata || {};
            const displayTitle = meta.title || paper.filename;
            const authors = Array.isArray(meta.authors) ? meta.authors.join(', ') : (meta.authors || '');
            const year = meta.publication_year || '';
            const pct = paper.total_chunks > 0 ? Math.min(100, Math.round((paper.processed_chunks / paper.total_chunks) * 100)) : 0;
            const isComplete = paper.status === 'completed';

            const statusThai = {
                completed: 'วิเคราะห์เสร็จสิ้น',
                processing: 'กำลังวิเคราะห์',
                pending: 'รอคอย',
                failed: 'ผิดพลาด'
            };

            return `
            <tr class="border-b border-black/5 hover:bg-slate-50 transition-colors group">
                <td class="px-8 py-6">
                    <div class="flex flex-col max-w-xl">
                        <span class="text-[17px] font-bold text-slate-900 leading-tight group-hover:text-brand-indigo transition-colors" title="${displayTitle}">${displayTitle}</span>
                        <div class="flex items-center mt-1.5 space-x-3 text-[10px] font-black uppercase tracking-wider text-slate-400">
                            ${authors ? `<span><i data-feather="users" class="w-3 h-3 inline mr-1 opacity-50"></i>${authors}</span>` : ''}
                            ${year ? `<span><i data-feather="calendar" class="w-3 h-3 inline mr-1 opacity-50"></i>${year}</span>` : ''}
                            <span class="opacity-40"><i data-feather="file" class="w-2.5 h-2.5 inline mr-1"></i>${paper.filename}</span>
                        </div>
                    </div>
                </td>
                <td class="px-8 py-6">
                    <div class="flex items-center space-x-3">
                        <span class="w-2 h-2 rounded-full ${isComplete ? 'bg-emerald-500 shadow-[0_0_10px_rgba(16,185,129,0.3)]' : 'bg-amber-500 animate-pulse'}"></span>
                        <span class="text-[11px] font-black uppercase tracking-widest ${isComplete ? 'text-emerald-600' : 'text-amber-600'}">${statusThai[paper.status] || paper.status}</span>
                    </div>
                </td>
                <td class="px-8 py-6">
                    <div class="flex items-center space-x-4">
                        <div class="flex-1 bg-slate-100 rounded-full h-2 w-24 overflow-hidden border border-black/5">
                            <div class="bg-brand-indigo h-full rounded-full transition-all duration-700 shadow-sm" style="width: ${pct}%"></div>
                        </div>
                        <span class="text-[11px] text-brand-indigo font-black w-14 text-right">${paper.sro_count || 0} SROs</span>
                    </div>
                </td>
                <td class="px-8 py-6 text-right">
                    <div class="flex items-center justify-end space-x-2 opacity-0 group-hover:opacity-100 transition-opacity">
                        <button onclick="viewPaperDetail(${paper.id})" class="p-2.5 bg-white hover:bg-indigo-50 rounded-xl text-slate-400 hover:text-brand-indigo transition-all border border-slate-100 shadow-sm" title="ดูรายละเอียด">
                            <i data-feather="eye" class="w-4 h-4"></i>
                        </button>
                        <button onclick="deletePaper(${paper.id})" class="p-2.5 bg-white hover:bg-rose-50 rounded-xl text-slate-400 hover:text-rose-600 transition-all border border-slate-100 shadow-sm" title="ลบเอกสาร">
                            <i data-feather="trash-2" class="w-4 h-4"></i>
                        </button>
                    </div>
                </td>
            </tr>`;
        }).join('');
        if (window.feather) feather.replace();
    } catch (err) {
        console.error('[Papers] Load error:', err);
        tbody.innerHTML = `<tr><td colspan="4" class="px-8 py-10 text-center text-rose-600 font-bold">เกิดข้อผิดพลาดในการเชื่อมต่อคลังข้อมูล</td></tr>`;
    }
}

export async function viewPaperDetail(id) {
    try {
        const uid = state.currentUser?.id || 1;
        const res = await fetch(`/api/sources/${id}?user_id=${uid}`);
        const result = await res.json();

        if (result.status === 'success') {
            const d = result.data;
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

export function closeModal(id) {
    const modal = document.getElementById(id);
    if (modal) modal.classList.add('hide');
}

function buildPaperListHTML() {
    return `
    <div class="flex flex-col md:flex-row justify-between items-start md:items-end mb-10 space-y-4 md:space-y-0">
        <div>
            <h3 class="text-4xl font-bold tracking-tight text-slate-900">คลังเอกสารงานวิจัย (Intelligence Vault)</h3>
            <p class="text-slate-500 mt-2 text-lg font-medium">รายการเอกสารที่ถูกประมวลผลและนำเข้าสู่ระบบสถิติเชิงลึก</p>
        </div>
        <button onclick="switchSubView('upload')" class="bg-brand-indigo hover:bg-indigo-700 text-white px-8 py-4 rounded-2xl font-bold flex items-center shadow-lg shadow-indigo-500/20 transition-all active:scale-95">
            <i data-feather="plus-circle" class="w-5 h-5 mr-3"></i> เพิ่มเอกสารใหม่
        </button>
    </div>
    <div class="glass rounded-[2.5rem] overflow-hidden border border-black/5 shadow-sm">
        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead class="bg-slate-50/50 border-b border-black/5 uppercase text-[10px] font-black tracking-[0.2em] text-slate-600">
                    <tr>
                        <th class="px-8 py-5">ชื่อเรื่องและไฟล์เอกสาร</th>
                        <th class="px-8 py-5">สถานะ</th>
                        <th class="px-8 py-5">ข้อมูลที่สกัดได้</th>
                        <th class="px-8 py-5 text-right">ดำเนินการ</th>
                    </tr>
                </thead>
                <tbody id="paper-list-body" class="divide-y divide-black/5"></tbody>
            </table>
        </div>
    </div>`;
}

window.viewPaperDetail = viewPaperDetail;
window.deletePaper = deletePaper;
window.closeModal = closeModal;
