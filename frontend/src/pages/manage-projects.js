import { API } from '../core/api.js';

export class ManageProjectsPage {
    constructor(app) {
        this.app = app;
        this.projects = [];
        this.selectedProject = null;
        this.isProcessing = false;
        this.statusPollingInterval = null;
    }

    async render() {
        const container = document.createElement('div');
        container.className = "flex-1 flex flex-col bg-slate-50 overflow-hidden";
        
        container.innerHTML = `
            <header class="h-16 border-b bg-white flex items-center justify-between px-8 shadow-sm">
                <div class="flex items-center gap-4">
                    <button id="back-btn" class="p-2 hover:bg-slate-100 rounded-lg text-slate-500 transition-all">
                        <i data-lucide="chevron-left" class="w-6 h-6"></i>
                    </button>
                    <div class="flex items-center gap-2">
                        <i data-lucide="settings-2" class="w-6 h-6 text-indigo-600"></i>
                        <span class="font-outfit font-bold text-xl tracking-tight">จัดการโปรเจกต์ (Project Management)</span>
                    </div>
                </div>
                <button id="new-project-btn" class="flex items-center gap-2 px-6 py-2.5 bg-indigo-600 text-white rounded-xl hover:bg-indigo-700 transition-all font-bold shadow-lg shadow-indigo-200">
                    <i data-lucide="plus" class="w-5 h-5"></i>
                    <span>สร้างโปรเจกต์ใหม่</span>
                </button>
            </header>

            <div class="flex-1 overflow-y-auto p-8">
                <div id="project-grid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 max-w-7xl mx-auto">
                    
                    <div class="p-12 text-center col-span-full">
                        <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600 mx-auto mb-4"></div>
                        <p class="text-slate-500">กำลังโหลดโปรเจกต์ของคุณ...</p>
                    </div>
                </div>
            </div>

            
            <div id="modals" class="fixed inset-0 z-[100] pointer-events-none flex items-center justify-center"></div>
        `;

        this.initEventListeners(container);
        this.loadProjects(container);
        
        if (window.initIcons) window.initIcons();
        return container;
    }

    initEventListeners(container) {
        container.querySelector('#back-btn').onclick = () => this.app.navigate('research');
        container.querySelector('#new-project-btn').onclick = () => this.showCreateProjectModal(container);
    }

    async loadProjects(container) {
        const grid = container.querySelector('#project-grid');
        try {
            const result = await API.get(`/projects?user_id=${this.app.user.id}`);
            if (result.status === 'success') {
                this.projects = result.data;
                this.renderProjectGrid(container);
            }
        } catch (err) {
            grid.innerHTML = `<div class="p-12 text-center col-span-full text-red-500">Error: ${err.message}</div>`;
        }
    }

    renderProjectGrid(container) {
        const grid = container.querySelector('#project-grid');
        grid.innerHTML = '';

        if (this.projects.length === 0) {
            grid.innerHTML = `
                <div class="p-12 text-center col-span-full">
                    <div class="w-20 h-20 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-6 text-slate-300">
                        <i data-lucide="folder-plus" class="w-10 h-10"></i>
                    </div>
                    <h3 class="text-xl font-bold text-slate-700 mb-2">ยังไม่มีโปรเจกต์</h3>
                    <p class="text-slate-500">สร้างโปรเจกต์แรกของคุณเพื่อเริ่มต้นวิเคราะห์งานวิจัย</p>
                </div>
            `;
            if (window.initIcons) window.initIcons();
            return;
        }

        this.projects.forEach(project => {
            const card = document.createElement('div');
            card.className = "group bg-white p-6 rounded-3xl border border-slate-200 shadow-xl shadow-slate-200/50 hover:border-indigo-500 transition-all hover:scale-[1.01] cursor-pointer flex flex-col";
            
            card.innerHTML = `
                <div class="flex items-start justify-between mb-4">
                    <div class="w-12 h-12 bg-indigo-50 text-indigo-600 rounded-xl flex items-center justify-center">
                        <i data-lucide="folder" class="w-6 h-6"></i>
                    </div>
                    <div class="flex gap-1">
                        <button class="edit-project-btn p-2 text-slate-300 hover:text-indigo-500 rounded-lg transition-all" title="Edit Project">
                            <i data-lucide="edit-3" class="w-4 h-4"></i>
                        </button>
                        <button class="delete-project-btn p-2 text-slate-300 hover:text-red-500 rounded-lg transition-all" title="Delete Project">
                            <i data-lucide="trash-2" class="w-4 h-4"></i>
                        </button>
                    </div>
                </div>
                <h3 class="text-xl font-bold font-outfit text-slate-900 group-hover:text-indigo-600 transition-all truncate">${project.project_name}</h3>
                <p class="text-slate-500 text-sm mt-1 line-clamp-2 min-h-[2.5rem]">${project.objective || 'ไม่มีรายละเอียดวัตถุประสงค์'}</p>
                
                <div class="mt-6 pt-6 border-t border-slate-100 flex items-center justify-between">
                    <div class="flex items-center gap-2">
                        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-50 text-emerald-700">
                            ${project.status === 'active' ? 'กำลังใช้งาน' : project.status || 'ปกติ'}
                        </span>
                        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold bg-blue-50 text-blue-700">
                            <i data-lucide="file-text" class="w-3 h-3 mr-1"></i>
                            ${project.document_count || 0} ไฟล์
                        </span>
                    </div>
                    <span class="text-xs font-bold text-slate-400">สร้างเมื่อ ${new Date(project.created_at).toLocaleDateString('th-TH')}</span>
                </div>
            `;

            card.onclick = (e) => {
                if (e.target.closest('.delete-project-btn')) {
                    this.handleDeleteProject(project.id, container);
                } else if (e.target.closest('.edit-project-btn')) {
                    this.showEditProjectModal(project, container);
                } else {
                    this.showProjectDetailsModal(project, container);
                }
            };

            grid.appendChild(card);
        });
        
        if (window.initIcons) window.initIcons();
    }

    showCreateProjectModal(container) {
        const modals = container.querySelector('#modals');
        modals.classList.remove('pointer-events-none');
        
        const modal = document.createElement('div');
        modal.className = "absolute inset-0 flex items-center justify-center p-6 bg-slate-900/40 backdrop-blur-sm pointer-events-auto animate-in fade-in duration-200";
        modal.innerHTML = `
            <div class="bg-white w-full max-w-lg rounded-3xl shadow-2xl p-8 animate-in slide-in-from-bottom-4 duration-300">
                <div class="flex items-center justify-between mb-6">
                    <h3 class="text-2xl font-bold font-outfit text-slate-900">สร้างโปรเจกต์ใหม่</h3>
                    <button class="close-modal p-2 hover:bg-slate-100 rounded-lg text-slate-400 transition-all">
                        <i data-lucide="x" class="w-6 h-6"></i>
                    </button>
                </div>

                <form id="create-project-form" class="space-y-4">
                    <div>
                        <label class="block text-sm font-semibold text-slate-700 mb-1">ชื่อโปรเจกต์</label>
                        <input type="text" name="project_name" required placeholder="เช่น ผลกระทบของการศึกษาดิจิทัล" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500 transition-all">
                    </div>
                    <div>
                        <label class="block text-sm font-semibold text-slate-700 mb-1">วัตถุประสงค์ / รายละเอียด</label>
                        <textarea name="objective" rows="3" placeholder="อธิบายสิ่งที่คุณต้องการวิเคราะห์..." class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500 transition-all"></textarea>
                    </div>

                    <button type="submit" class="w-full py-4 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-bold shadow-lg shadow-indigo-200 transition-all mt-4">
                        สร้างโปรเจกต์
                    </button>
                </form>
            </div>
        `;

        const closeModal = () => {
            modal.classList.add('fade-out');
            setTimeout(() => {
                modal.remove();
                if (modals.children.length === 0) modals.classList.add('pointer-events-none');
            }, 200);
        };

        modal.querySelector('.close-modal').onclick = closeModal;
        modal.onclick = (e) => { if (e.target === modal) closeModal(); };

        modal.querySelector('form').onsubmit = async (e) => {
            e.preventDefault();
            const data = Object.fromEntries(new FormData(e.target).entries());
            data.user_id = this.app.user.id;

            try {
                // Backend registers POST on /api/projects/ (trailing slash); without it, POST can 405 via StaticFiles.
                await API.post('/projects/', data);
                closeModal();
                this.loadProjects(container);
            } catch (err) {
                alert("Failed to create project: " + err.message);
            }
        };

        modals.appendChild(modal);
        if (window.initIcons) window.initIcons();
    }

    async showProjectDetailsModal(project, container) {
        const modals = container.querySelector('#modals');
        modals.classList.remove('pointer-events-none');
        
        const modal = document.createElement('div');
        modal.className = "absolute inset-0 flex items-center justify-center p-6 bg-slate-900/40 backdrop-blur-sm pointer-events-auto animate-in fade-in duration-200";
        modal.innerHTML = `
            <div class="bg-white w-full max-w-4xl max-h-[90vh] rounded-3xl shadow-2xl overflow-hidden flex flex-col animate-in slide-in-from-bottom-4 duration-300">
                <div class="p-8 border-b bg-slate-50/50 flex items-center justify-between">
                    <div class="flex items-center gap-4">
                        <div class="w-12 h-12 bg-indigo-600 text-white rounded-xl flex items-center justify-center shadow-lg shadow-indigo-200">
                            <i data-lucide="folder" class="w-6 h-6"></i>
                        </div>
                        <div>
                            <h3 class="text-2xl font-bold font-outfit text-slate-900">${project.project_name}</h3>
                            <p class="text-slate-500 text-sm">${project.objective || 'จัดการเอกสารและการสกัดข้อมูล'}</p>
                        </div>
                    </div>
                    <div class="flex items-center gap-2">
                        <button id="extract-btn" class="flex items-center gap-2 px-6 py-2.5 bg-indigo-600 text-white rounded-xl hover:bg-indigo-700 transition-all font-bold shadow-lg shadow-indigo-200">
                            <i data-lucide="sparkles" class="w-5 h-5"></i>
                            <span>เริ่มสกัดข้อมูล (Start Extraction)</span>
                        </button>
                        <button class="close-modal p-2 hover:bg-slate-100 rounded-lg text-slate-400 transition-all">
                            <i data-lucide="x" class="w-6 h-6"></i>
                        </button>
                    </div>
                </div>

                
                <div id="processing-progress" class="hidden px-8 py-4 bg-blue-50 border-b border-blue-200">
                    <div class="flex items-center gap-3">
                        <div class="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
                            <i data-lucide="loader-2" class="w-4 h-4 text-white animate-spin"></i>
                        </div>
                        <div class="flex-1">
                            <p class="text-blue-900 font-semibold">กำลังประมวลผลเอกสาร...</p>
                            <p class="text-blue-600 text-sm">กำลังสกัดข้อมูลเมตาและวิเคราะห์เนื้อหา</p>
                        </div>
                    </div>
                </div>

                <div class="flex-1 overflow-y-auto p-8">
                    <div class="flex items-center justify-between mb-6">
                        <h4 class="text-sm font-bold text-slate-400 uppercase tracking-widest">เอกสารในโปรเจกต์ (Project Documents)</h4>
                        <div class="relative">
                            <input type="file" id="file-upload" multiple accept=".pdf" class="hidden">
                            <button id="upload-trigger" class="flex items-center gap-2 px-4 py-2 bg-white border border-slate-200 rounded-lg hover:border-indigo-500 text-slate-600 transition-all font-bold shadow-sm">
                                <i data-lucide="upload-cloud" class="w-4 h-4 text-indigo-500"></i>
                                <span>อัปโหลด PDF</span>
                            </button>
                        </div>
                    </div>
                    <div id="drop-zone" class="mb-6 rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50/70 p-6 text-center transition-all">
                        <div class="flex items-center justify-center gap-2 text-slate-500 font-semibold">
                            <i data-lucide="file-up" class="w-5 h-5 text-indigo-500"></i>
                            <span>ลากและวางไฟล์ PDF ที่นี่</span>
                        </div>
                        <p class="mt-2 text-xs text-slate-400">หรือคลิก "อัปโหลด PDF" เพื่อเลือกไฟล์</p>
                    </div>

                    <div class="bg-slate-50 rounded-2xl border border-slate-200 overflow-hidden">
                        <table class="w-full text-left border-collapse">
                            <thead class="bg-white/50 text-xs font-bold text-slate-400 uppercase tracking-widest border-b border-slate-200">
                                <tr>
                                    <th class="px-6 py-4 text-left">ข้อมูลงานวิจัย (Paper Information)</th>
                                    <th class="px-6 py-4 text-left">สถานะ (Status)</th>
                                    <th class="px-6 py-4 text-right">จัดการ (Actions)</th>
                                </tr>
                            </thead>
                            <tbody id="source-list" class="divide-y divide-slate-100">
                                <tr>
                                    <td colspan="3" class="px-6 py-12 text-center text-slate-400 text-sm italic">กำลังโหลดเอกสาร...</td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        `;

        const closeModal = () => {
            modal.remove();
            if (modals.children.length === 0) modals.classList.add('pointer-events-none');
        };

        modal.querySelector('.close-modal').onclick = closeModal;
        
        // Load sources
        const loadSources = async () => {
            const list = modal.querySelector('#source-list');
            try {
                const result = await API.get(`/projects/tree?user_id=${this.app.user.id}`);
                const projData = result.data.find(p => p.id == project.id);
                const sources = projData?.sources || [];
                
                list.innerHTML = sources.length ? '' : '<tr><td colspan="3" class="px-6 py-12 text-center text-slate-400 text-sm italic">No documents uploaded yet</td></tr>';
                
                sources.forEach(src => {
                    const sourceId = src.id ?? src.source_id;
                    
                    // Parse metadata for paper information
                    let paperTitle = src.filename;
                    let authors = [];
                    let year = null;
                    let abstract = '';
                    let hasMetadata = false;
                    
                    if (src.metadata_json) {
                        try {
                            const metadata = typeof src.metadata_json === 'string' ? JSON.parse(src.metadata_json) : src.metadata_json;
                            const aiMeta = metadata.ai_metadata || {};
                            
                            if (aiMeta.title) {
                                paperTitle = aiMeta.title;
                                hasMetadata = true;
                            }
                            authors = aiMeta.authors || [];
                            year = aiMeta.publication_year || null;
                            abstract = aiMeta.abstract || aiMeta.summary || '';
                        } catch (e) {
                            console.warn('Failed to parse metadata:', e);
                        }
                    }
                    
                    // Status styling
                    const getStatusStyle = (status) => {
                        switch(status) {
                            case 'processed':
                                return 'bg-emerald-50 text-emerald-700 border-emerald-200';
                            case 'processing':
                                return 'bg-blue-50 text-blue-700 border-blue-200';
                            case 'failed':
                                return 'bg-red-50 text-red-700 border-red-200';
                            case 'pending':
                                return 'bg-amber-50 text-amber-700 border-amber-200';
                            default:
                                return 'bg-slate-50 text-slate-700 border-slate-200';
                        }
                    };
                    
                    const tr = document.createElement('tr');
                    tr.className = "bg-white hover:bg-indigo-50/30 transition-all group";
                    tr.innerHTML = `
                        <td class="px-6 py-4">
                            <div class="space-y-2">
                                
                                <div class="flex items-start gap-3">
                                    <div class="p-2 bg-slate-100 rounded-lg text-slate-400 group-hover:bg-indigo-100 group-hover:text-indigo-600 transition-all mt-1">
                                        <i data-lucide="file-text" class="w-4 h-4"></i>
                                    </div>
                                    <div class="flex-1 min-w-0">
                                        <h4 class="font-semibold text-slate-900 text-sm leading-tight line-clamp-2">${paperTitle}</h4>
                                        <p class="text-xs text-slate-500 mt-1 font-mono">${src.filename}</p>
                                    </div>
                                </div>
                                
                                
                                <div class="ml-11 flex items-center gap-4 text-xs text-slate-600">
                                    ${authors.length > 0 ? `
                                        <div class="flex items-center gap-1">
                                            <i data-lucide="users" class="w-3 h-3"></i>
                                            <span class="truncate max-w-[200px]">${authors.slice(0, 3).join(', ')}${authors.length > 3 ? ' et al.' : ''}</span>
                                        </div>
                                    ` : hasMetadata ? '' : `
                                        <div class="flex items-center gap-1 text-amber-600">
                                            <i data-lucide="alert-circle" class="w-3 h-3"></i>
                                            <span>No authors extracted</span>
                                        </div>
                                    `}
                                    ${year ? `
                                        <div class="flex items-center gap-1">
                                            <i data-lucide="calendar" class="w-3 h-3"></i>
                                            <span>${year}</span>
                                        </div>
                                    ` : hasMetadata ? '' : `
                                        <div class="flex items-center gap-1 text-amber-600">
                                            <i data-lucide="alert-circle" class="w-3 h-3"></i>
                                            <span>No year extracted</span>
                                        </div>
                                    `}
                                </div>
                                
                                
                                ${abstract ? `
                                    <div class="ml-11">
                                        <p class="text-xs text-slate-600 line-clamp-3 leading-relaxed">${abstract}</p>
                                    </div>
                                ` : hasMetadata ? '' : `
                                    <div class="ml-11">
                                        <p class="text-xs text-amber-600 italic line-clamp-2">
                                            <i data-lucide="info" class="w-3 h-3 inline mr-1"></i>
                                            No abstract available. Run extraction to extract paper metadata.
                                        </p>
                                    </div>
                                `}
                            </div>
                        </td>
                        <td class="px-6 py-4">
                            <span class="inline-flex items-center px-3 py-1 rounded-full text-[10px] font-bold border ${getStatusStyle(src.status)}">
                                <span class="w-2 h-2 rounded-full mr-1.5 ${
                                    src.status === 'processed' ? 'bg-emerald-500' :
                                    src.status === 'processing' ? 'bg-blue-500' :
                                    src.status === 'failed' ? 'bg-red-500' :
                                    'bg-amber-500'
                                }"></span>
                                ${src.status ? src.status.toUpperCase() : 'PENDING'}
                            </span>
                        </td>
                        <td class="px-6 py-4 text-right">
                             <button class="delete-source-btn p-2 text-slate-300 hover:text-red-500 rounded-lg transition-all" src-id="${sourceId}">
                                <i data-lucide="trash-2" class="w-4 h-4"></i>
                             </button>
                        </td>
                    `;
                    tr.querySelector('.delete-source-btn').onclick = () => this.handleDeleteSource(sourceId, project.id, loadSources);
                    list.appendChild(tr);
                });
                if (window.initIcons) window.initIcons();
            } catch (err) {
                list.innerHTML = `<tr><td colspan="3" class="px-6 py-12 text-center text-red-500">Error loading sources</td></tr>`;
            }
        };

        loadSources();

        const fileInput = modal.querySelector('#file-upload');
        const uploadTrigger = modal.querySelector('#upload-trigger');
        const dropZone = modal.querySelector('#drop-zone');

        const uploadFiles = async (files) => {
            if (!files.length) return;
            const pdfFiles = files.filter((f) => f.name.toLowerCase().endsWith('.pdf'));
            if (!pdfFiles.length) {
                alert("Please upload PDF files only.");
                return;
            }

            const formData = new FormData();
            pdfFiles.forEach(f => formData.append('files', f));
            formData.append('project_id', project.id);
            formData.append('user_id', this.app.user.id);

            try {
                await API.upload('/upload', formData);
                loadSources();
            } catch (err) {
                alert("Upload failed: " + err.message);
            }
        };

        // Handle Upload (file picker)
        uploadTrigger.onclick = () => fileInput.click();
        fileInput.onchange = async (e) => {
            const files = Array.from(e.target.files);
            await uploadFiles(files);
            fileInput.value = '';
        };

        // Handle Upload (drag & drop)
        const preventDefaults = (e) => {
            e.preventDefault();
            e.stopPropagation();
        };
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach((eventName) => {
            dropZone.addEventListener(eventName, preventDefaults, false);
        });
        ['dragenter', 'dragover'].forEach((eventName) => {
            dropZone.addEventListener(eventName, () => {
                dropZone.classList.add('border-indigo-500', 'bg-indigo-50');
            });
        });
        ['dragleave', 'drop'].forEach((eventName) => {
            dropZone.addEventListener(eventName, () => {
                dropZone.classList.remove('border-indigo-500', 'bg-indigo-50');
            });
        });
        dropZone.addEventListener('drop', async (e) => {
            const files = Array.from(e.dataTransfer?.files || []);
            await uploadFiles(files);
        });

        // Handle Extraction
        modal.querySelector('#extract-btn').onclick = async () => {
            try {
                const result = await API.post(`/process/start?project_id=${project.id}&user_id=${this.app.user.id}`, {});
                
                // Start status polling
                this.isProcessing = true;
                this.startStatusPolling();
                
                // Show success message
                this.showProcessingNotification('Extraction started successfully!');
                
                // Load sources to update status
                loadSources();
            } catch (err) {
                alert("Extraction failed: " + err.message);
                this.isProcessing = false;
                this.updateProcessingUI();
            }
        };

        modals.appendChild(modal);
        if (window.initIcons) window.initIcons();
    }

    async handleDeleteProject(projectId, container) {
        if (!confirm("Are you sure you want to delete this project and all its data?")) return;
        try {
            await API.delete(`/projects/${projectId}?user_id=${this.app.user.id}`);
            this.loadProjects(container);
        } catch (err) {
            alert("Delete failed: " + err.message);
        }
    }

    async handleDeleteSource(sourceId, projectId, reload) {
        if (!confirm("Remove this document?")) return;
        try {
            await API.delete(`/sources/${sourceId}?user_id=${this.app.user.id}`);
            reload();
        } catch (err) {
            alert("Delete failed: " + err.message);
        }
    }

    showProcessingNotification(message) {
        // Create or update notification
        let notification = document.querySelector('#processing-notification');
        if (!notification) {
            notification = document.createElement('div');
            notification.id = 'processing-notification';
            notification.className = 'fixed top-4 right-4 bg-blue-500 text-white px-4 py-3 rounded-lg shadow-lg z-50 flex items-center gap-2';
            document.body.appendChild(notification);
        }
        
        notification.innerHTML = `
            <i data-lucide="info" class="w-4 h-4"></i>
            <span>${message}</span>
        `;
        
        if (window.initIcons) window.initIcons();
        
        // Auto hide after 3 seconds
        setTimeout(() => {
            if (notification && notification.parentNode) {
                notification.remove();
            }
        }, 3000);
    }

    showEditProjectModal(project, container) {
        const modals = container.querySelector('#modals');
        const modal = document.createElement('div');
        modal.className = "fixed inset-0 bg-black/50 flex items-center justify-center p-4 pointer-events-auto";
        modal.style.zIndex = "1000";
        
        modal.innerHTML = `
            <div class="bg-white rounded-3xl p-8 max-w-2xl w-full max-h-[90vh] overflow-y-auto shadow-2xl">
                <div class="flex items-center justify-between mb-8">
                    <div class="flex items-center gap-3">
                        <div class="w-12 h-12 bg-indigo-50 text-indigo-600 rounded-xl flex items-center justify-center">
                            <i data-lucide="edit-3" class="w-6 h-6"></i>
                        </div>
                        <div>
                            <h2 class="text-2xl font-bold font-outfit text-slate-900">แก้ไขโปรเจกต์</h2>
                            <p class="text-slate-500 text-sm">อัปเดตข้อมูลโปรเจกต์ของคุณ</p>
                        </div>
                    </div>
                    <button id="close-modal-btn" class="p-2 hover:bg-slate-100 rounded-xl text-slate-400 transition-all">
                        <i data-lucide="x" class="w-6 h-6"></i>
                    </button>
                </div>

                <form id="edit-project-form" class="space-y-6">
                    <input type="hidden" id="project-id" name="project-id" value="${project.id}">
                    
                    <div>
                        <label for="project-name" class="block text-sm font-bold font-outfit text-slate-700 mb-2">
                            ชื่อโปรเจกต์ <span class="text-red-500">*</span>
                        </label>
                        <input 
                            type="text" 
                            id="project-name" 
                            name="project_name"
                            value="${project.project_name}"
                            class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-200 transition-all font-sans"
                            placeholder="ใส่ชื่อโปรเจกต์"
                            required
                        >
                    </div>

                    <div>
                        <label for="objective" class="block text-sm font-bold font-outfit text-slate-700 mb-2">
                            วัตถุประสงค์ / รายละเอียด
                        </label>
                        <textarea 
                            id="objective" 
                            name="objective"
                            rows="4"
                            class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-200 transition-all font-sans resize-none"
                            placeholder="วัตถุประสงค์หลักของโปรเจกต์นี้คืออะไร?"
                        >${project.objective || ''}</textarea>
                    </div>

                    <div class="flex gap-3 pt-4">
                        <button 
                            type="submit" 
                            class="flex-1 bg-indigo-600 text-white py-3 px-6 rounded-xl hover:bg-indigo-700 transition-all font-bold font-outfit shadow-lg shadow-indigo-200 flex items-center justify-center gap-2"
                        >
                            <i data-lucide="save" class="w-5 h-5"></i>
                            <span>บันทึกการเปลี่ยนแปลง</span>
                        </button>
                        <button 
                            type="button" 
                            id="cancel-btn" 
                            class="flex-1 bg-slate-100 text-slate-700 py-3 px-6 rounded-xl hover:bg-slate-200 transition-all font-bold font-outfit flex items-center justify-center gap-2"
                        >
                            <i data-lucide="x" class="w-5 h-5"></i>
                            <span>ยกเลิก</span>
                        </button>
                    </div>
                </form>
            </div>
        `;

        // Event handlers
        modal.querySelector('#close-modal-btn').onclick = () => modal.remove();
        modal.querySelector('#cancel-btn').onclick = () => modal.remove();
        modal.onclick = (e) => {
            if (e.target === modal) modal.remove();
        };

        modal.querySelector('#edit-project-form').onsubmit = async (e) => {
            e.preventDefault();
            const formData = new FormData(e.target);
            const projectData = {
                project_name: formData.get('project_name'),
                objective: formData.get('objective') || ''
            };

            try {
                const projectId = formData.get('project-id');
                await API.put(`/projects/${projectId}?user_id=${this.app.user.id}`, projectData);
                
                modal.remove();
                this.loadProjects(container); // Reload projects
                this.showProcessingNotification('Project updated successfully!');
                
            } catch (err) {
                alert("Update failed: " + err.message);
            }
        };

        modals.appendChild(modal);
        if (window.initIcons) window.initIcons();
    }

    // Status Polling Functions
    async startStatusPolling() {
        if (this.statusPollingInterval) return;
        
        this.statusPollingInterval = setInterval(async () => {
            try {
                const status = await API.get('/process/status');
                this.isProcessing = status.is_running;
                
                // Update UI based on processing status
                this.updateProcessingUI();
                
                // Stop polling when processing is complete
                if (!status.is_running) {
                    this.stopStatusPolling();
                }
            } catch (err) {
                console.error('Status polling error:', err);
            }
        }, 2000); // Poll every 2 seconds
    }

    stopStatusPolling() {
        if (this.statusPollingInterval) {
            clearInterval(this.statusPollingInterval);
            this.statusPollingInterval = null;
            this.isProcessing = false;
            this.updateProcessingUI();
        }
    }

    updateProcessingUI() {
        // Update extract button and progress indicators
        const extractBtn = document.querySelector('#extract-btn');
        const progressIndicator = document.querySelector('#processing-progress');
        
        if (extractBtn) {
            if (this.isProcessing) {
                extractBtn.disabled = true;
                extractBtn.innerHTML = `
                    <i data-lucide="loader-2" class="w-4 h-4 animate-spin"></i>
                    <span>กำลังประมวลผล...</span>
                `;
                extractBtn.classList.add('opacity-50', 'cursor-not-allowed');
            } else {
                extractBtn.disabled = false;
                extractBtn.innerHTML = `
                    <i data-lucide="play" class="w-4 h-4"></i>
                    <span>เริ่มสกัดข้อมูล (Start Extraction)</span>
                `;
                extractBtn.classList.remove('opacity-50', 'cursor-not-allowed');
            }
        }
        
        if (progressIndicator) {
            if (this.isProcessing) {
                progressIndicator.style.display = 'block';
            } else {
                progressIndicator.style.display = 'none';
            }
        }
    }
}

