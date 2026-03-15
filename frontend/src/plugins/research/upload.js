/**
 * plugins/research/upload.js
 * Research Hub - Upload Studio: Drag-and-drop PDF upload with live progress.
 */

import { state } from '../../core/state.js';

let initialized = false;

/**
 * Initializes the upload dropzone. Safe to call multiple times.
 */
export async function initUpload() {
    const container = document.getElementById('sub-upload');
    if (!container) return;

    // Build upload UI on first load
    if (!document.getElementById('dropzone')) {
        container.innerHTML = buildUploadHTML();
        if (window.feather) feather.replace();
        initialized = false;
    }

    // Populate project dropdown
    await refreshProjectDropdown();

    if (initialized) return;
    initialized = true;

    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('file-input');
    if (!dropzone || !fileInput) return;

    dropzone.onclick = () => fileInput.click();
    dropzone.ondragover = (e) => { 
        e.preventDefault(); 
        dropzone.classList.add('border-brand-indigo', 'bg-indigo-50/50'); 
    };
    dropzone.ondragleave = () => { 
        dropzone.classList.remove('border-brand-indigo', 'bg-indigo-50/50'); 
    };
    dropzone.ondrop = (e) => {
        e.preventDefault();
        dropzone.classList.remove('border-brand-indigo', 'bg-indigo-50/50');
        handleFiles(e.dataTransfer.files);
    };
    fileInput.onchange = (e) => handleFiles(e.target.files);
}

/**
 * Fetches projects and populates the dropdown
 */
export async function refreshProjectDropdown() {
    const projSelect = document.getElementById('upload-target-project');
    if (!projSelect) return;
    
    try {
        const uid = state.currentUser?.id || 1;
        const res = await fetch(`/api/projects?user_id=${uid}`);
        const json = await res.json();
        if (json.status === 'success' && json.data) {
            projSelect.innerHTML = json.data.map(p => `<option value="${p.id}">${p.project_name}</option>`).join('');
            if (state.selectedProjects && state.selectedProjects.length > 0) {
                projSelect.value = state.selectedProjects[0];
            }
        }
    } catch (err) {
        console.error('[Upload] Failed to load projects for dropdown:', err);
    }
}

async function handleFiles(files) {
    const list = document.getElementById('upload-list');
    if (!list) return;

    const projSelect = document.getElementById('upload-target-project');
    const targetProjectId = projSelect ? projSelect.value : null;

    if (!targetProjectId) {
        alert('กรุณาเลือกหรือสร้างโปรเจกต์ก่อนอัปโหลดไฟล์');
        return;
    }

    for (const file of files) {
        if (!file.name.toLowerCase().endsWith('.pdf')) {
            alert(`"${file.name}" ไม่ใช่ไฟล์ PDF ระบบรองรับเฉพาะไฟล์ PDF เท่านั้นครับ`);
            continue;
        }

        const safeId = file.name.replace(/[^a-zA-Z0-9]/g, '_') + '_' + Date.now();
        const item = document.createElement('div');
        item.className = 'glass p-6 rounded-3xl border border-black/5 flex items-center mb-4 anim-float';
        item.innerHTML = `
            <div class="w-12 h-12 bg-indigo-50 text-brand-indigo rounded-xl flex items-center justify-center mr-5 flex-shrink-0">
                <i data-feather="file-text" class="w-6 h-6"></i>
            </div>
            <div class="flex-1 min-w-0">
                <div class="flex justify-between items-center mb-3">
                    <p class="text-base font-bold text-slate-900 truncate pr-4">${file.name}</p>
                    <p id="ptext-${safeId}" class="text-[10px] font-black text-brand-indigo uppercase tracking-widest flex-shrink-0">กำลังเตรียมไฟล์...</p>
                </div>
                <div class="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                    <div id="pbar-${safeId}" class="bg-brand-indigo h-full rounded-full transition-all duration-500" style="width:5%"></div>
                </div>
                <p id="pstatus-${safeId}" class="text-[11px] text-slate-500 mt-2 font-bold">ระบบกำลังประเมินขนาดข้อมูล...</p>
            </div>
        `;
        list.insertBefore(item, list.firstChild);
        if (window.feather) feather.replace();

        await uploadFile(file, safeId, targetProjectId);
    }
}

async function uploadFile(file, safeId, projectId) {
    return new Promise((resolve) => {
        const formData = new FormData();
        formData.append('files', file);
        formData.append('project_id', projectId);
        formData.append('user_id', state.currentUser?.id || 1);

        const xhr = new XMLHttpRequest();
        xhr.open('POST', '/api/upload');

        xhr.upload.onprogress = (e) => {
            if (e.lengthComputable) {
                const pct = Math.round((e.loaded / e.total) * 100);
                const bar = document.getElementById(`pbar-${safeId}`);
                const txt = document.getElementById(`ptext-${safeId}`);
                const status = document.getElementById(`pstatus-${safeId}`);
                
                if (bar) bar.style.width = pct + '%';
                if (txt) txt.textContent = pct + '%';
                
                if (status) {
                    if (pct < 30) status.textContent = 'กำลังเริ่มอัปโหลดไฟล์เข้าสู่คลังอัจฉริยะ...';
                    else if (pct < 70) status.textContent = 'กำลังส่งข้อมูลเข้าสู่ระบบสกัดความสัมพันธ์ (SRO)...';
                    else if (pct < 99) status.textContent = 'เกือบเสร็จแล้ว กำลังบันทึกลงฐานข้อมูลวิจัย...';
                }
            }
        };

        xhr.onload = () => {
            const txt = document.getElementById(`ptext-${safeId}`);
            const bar = document.getElementById(`pbar-${safeId}`);
            const status = document.getElementById(`pstatus-${safeId}`);
            
            if (xhr.status === 200) {
                if (txt) { 
                    txt.textContent = 'เสร็จสมบูรณ์'; 
                    txt.className = 'text-[10px] font-black text-emerald-600 uppercase tracking-widest flex-shrink-0'; 
                }
                if (bar) {
                    bar.style.width = '100%';
                    bar.className = 'bg-emerald-500 h-full rounded-full transition-all';
                }
                if (status) status.textContent = 'สกัดข้อมูลและรวบรวมเข้าสู่คลังโปรเจกต์เรียบร้อยแล้วครับ';
            } else {
                if (txt) { 
                    txt.textContent = 'ผิดพลาด'; 
                    txt.className = 'text-[10px] font-black text-rose-600 uppercase tracking-widest flex-shrink-0'; 
                }
                if (bar) bar.className = 'bg-rose-500 h-full rounded-full transition-all';
                if (status) status.textContent = 'เกิดข้อผิดพลาดในการประมวลผลไฟล์นี้ กรุณาลองใหม่ภายหลัง';
            }
            resolve();
            if (window.refreshContextTree) window.refreshContextTree();
        };

        xhr.onerror = () => {
            const txt = document.getElementById(`ptext-${safeId}`);
            if (txt) txt.textContent = 'การเชื่อมต่อผิดพลาด';
            resolve();
        };

        xhr.send(formData);
    });
}

function buildUploadHTML() {
    return `
    <div class="max-w-4xl mx-auto py-10">
        <div class="text-center mb-12">
            <h3 class="text-4xl font-bold mb-4 tracking-tight text-slate-900">ศูนย์อัปโหลดเอกสารวิจัย</h3>
            <p class="text-slate-600 text-lg">เพิ่มเอกสาร PDF เข้าสู่ระบบเพื่อสกัดเป็นฐานความรู้ (Knowledge Vault) สำหรับโปรเจกต์ของคุณ</p>
        </div>
        
        <div class="mb-10 glass p-10 rounded-[2.5rem] border border-black/5 text-center">
            <label class="block text-xs font-black text-slate-500 uppercase tracking-widest mb-4">โปรเจกต์เป้าหมาย (Target Workspace)</label>
            
            <div class="flex flex-col md:flex-row items-center justify-center space-y-4 md:space-y-0 md:space-x-4">
                <select id="upload-target-project" class="w-full max-w-sm bg-slate-50 border border-slate-200 rounded-2xl px-6 py-4 focus:ring-2 focus:ring-brand-indigo/50 outline-none transition-all text-base font-bold appearance-none cursor-pointer hover:bg-slate-100">
                    <option value="">กำลังโหลดรายชื่อโปรเจกต์...</option>
                </select>
                
                <button onclick="document.getElementById('modal-new-project').classList.remove('hide')" class="w-full md:w-auto flex items-center justify-center space-x-2 px-8 py-4 bg-white border-2 border-brand-indigo text-brand-indigo rounded-2xl font-bold hover:bg-indigo-50 transition-all shadow-sm">
                    <i data-feather="plus-circle" class="w-5 h-5"></i>
                    <span>สร้างโปรเจกต์ใหม่</span>
                </button>
            </div>
            
            <p class="text-xs text-slate-400 mt-5 font-bold italic">* เอกสารทั้งหมดที่อัปโหลดจะถูกรวบรวมไว้ในโปรเจกต์ที่เลือกด้านบน</p>
        </div>

        <div id="dropzone" class="glass rounded-[3rem] border-4 border-dashed border-slate-200 p-20 flex flex-col items-center justify-center hover:bg-indigo-50/30 hover:border-brand-indigo/50 transition-all cursor-pointer group shadow-sm">
            <input type="file" id="file-input" class="hidden" multiple accept=".pdf">
            <div class="w-24 h-24 bg-brand-indigo/10 text-brand-indigo rounded-[2rem] flex items-center justify-center mb-8 group-hover:scale-110 transition-transform shadow-inner">
                <i data-feather="upload-cloud" class="w-12 h-12"></i>
            </div>
            <h4 class="text-2xl font-bold mb-2 text-slate-900">ลากและวางไฟล์งานวิจัยที่นี่</h4>
            <p class="text-slate-500 mb-10 text-lg font-medium">หรือคลิกเพื่อเลือกไฟล์จากคอมพิวเตอร์ของคุณ</p>
            <div class="flex items-center space-x-4 px-6 py-3 bg-white border border-slate-200 rounded-2xl shadow-sm text-sm font-black text-slate-500 uppercase tracking-widest">
                <i data-feather="info" class="w-4 h-4 text-brand-indigo"></i>
                <span>รองรับไฟล์ PDF ขนาดสูงสุด 100MB</span>
            </div>
        </div>
        
        <div class="mt-12">
            <h4 class="text-xs font-black text-slate-400 uppercase tracking-[0.2em] mb-6 flex items-center">
                <span class="mr-4">รายการคิวอัปโหลดปัจจุบัน</span>
                <div class="h-px flex-1 bg-slate-100"></div>
            </h4>
            <div id="upload-list" class="space-y-4">
                <div class="text-center py-10 opacity-30">
                    <i data-feather="activity" class="w-8 h-8 mx-auto mb-2"></i>
                    <p class="text-xs uppercase tracking-widest font-black">ยังไม่มีการอัปโหลดไฟล์ในเซสชันนี้</p>
                </div>
            </div>
        </div>
    </div>`;
}
