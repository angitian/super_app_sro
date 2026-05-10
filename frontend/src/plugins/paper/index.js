import { API } from '../../core/api.js';

export class PaperPlugin {
    constructor(app) {
        this.app = app;
        // Tree of projects, each with sources[]
        this.projectTree = [];
        // Set of expanded project IDs
        this.expandedProjects = new Set();
        // Set of selected source IDs (across all projects)
        this.selectedSourceIds = new Set();
        // Lookup: source_id -> { filename, project_name, project_id }
        this.sourceMap = new Map();
        // Latest citations from the last response (ref_id -> citation object)
        this.lastCitations = new Map();

        this.sessionId = null;
        this.leftWidth = 320;
        this.rightWidth = 360;
    }

    async render() {
        const container = document.createElement('div');
        container.className = "flex-1 flex flex-col overflow-hidden bg-white";

        // Inject CSS for citations
        if (!document.getElementById('paper-plugin-styles')) {
            const style = document.createElement('style');
            style.id = 'paper-plugin-styles';
            style.textContent = `
                .citation-ref {
                    display: inline-block;
                    padding: 0 4px;
                    margin: 0 1px;
                    background: #e0e7ff;
                    color: #4f46e5;
                    border-radius: 4px;
                    font-size: 0.85em;
                    font-weight: 600;
                    cursor: pointer;
                    transition: all 0.15s ease;
                }
                .citation-ref:hover {
                    background: #4f46e5;
                    color: white;
                }
                .citation-ref:focus {
                    outline: 2px solid #4f46e5;
                    outline-offset: 2px;
                }
                .citation-tooltip {
                    position: absolute;
                    z-index: 1000;
                    background: #1e293b;
                    color: #f8fafc;
                    padding: 12px 16px;
                    border-radius: 8px;
                    font-size: 12px;
                    line-height: 1.5;
                    max-width: 360px;
                    box-shadow: 0 10px 25px rgba(0, 0, 0, 0.2);
                    pointer-events: none;
                    white-space: pre-wrap;
                    word-break: break-word;
                }
                .citation-card {
                    transition: all 0.2s ease;
                }
                .citation-card:hover {
                    transform: translateY(-1px);
                    box-shadow: 0 4px 12px rgba(79, 70, 229, 0.15);
                }
                .citation-flash {
                    animation: flash 1.5s ease-out;
                }
                @keyframes flash {
                    0%, 100% { background-color: white; }
                    50% { background-color: #e0e7ff; }
                }
            `;
            document.head.appendChild(style);
        }

        container.innerHTML = `
            <!-- Paper Header -->
            <header class="h-14 border-b flex items-center justify-between px-4 bg-white z-20">
                <div class="flex items-center gap-3">
                    <button onclick="window.app.navigate('plugins')" class="p-2 hover:bg-slate-100 rounded-lg text-slate-400 transition-all">
                        <i data-lucide="chevron-left" class="w-5 h-5"></i>
                    </button>
                    <div class="h-6 w-[1px] bg-slate-200"></div>
                    <div class="flex items-center gap-2">
                        <i data-lucide="book-open" class="w-5 h-5 text-indigo-600"></i>
                        <span class="font-outfit font-bold text-slate-700">Intelligence Vault</span>
                    </div>
                </div>

                <div class="flex items-center gap-2">
                    <button id="manage-btn" class="flex items-center gap-2 px-4 py-1.5 bg-indigo-50 text-indigo-600 rounded-lg hover:bg-indigo-100 transition-all font-semibold text-sm">
                        <i data-lucide="settings-2" class="w-4 h-4"></i>
                        <span>Manage Projects</span>
                    </button>
                    <div class="h-6 w-[1px] bg-slate-200 mx-2"></div>
                    <div class="flex items-center gap-2">
                         <div class="w-8 h-8 rounded-full bg-slate-200 flex items-center justify-center text-xs font-bold text-slate-500">
                            ${this.app.user.username[0].toUpperCase()}
                         </div>
                    </div>
                </div>
            </header>

            <!-- 3-Column Workspace -->
            <div class="flex-1 flex overflow-hidden">
                <!-- Left Sidebar: Project Tree -->
                <aside id="left-sidebar" class="bg-slate-50 border-r flex flex-col overflow-hidden relative" style="width: ${this.leftWidth}px">
                    <div class="p-4 border-b bg-white/50 flex items-center justify-between">
                        <h3 class="text-xs font-bold text-slate-400 uppercase tracking-wider">Projects &amp; Files</h3>
                        <div class="flex items-center gap-1">
                            <button id="expand-all-btn" class="p-1 hover:bg-slate-200 rounded text-slate-500" title="Expand all">
                                <i data-lucide="chevrons-down" class="w-4 h-4"></i>
                            </button>
                            <button id="collapse-all-btn" class="p-1 hover:bg-slate-200 rounded text-slate-500" title="Collapse all">
                                <i data-lucide="chevrons-up" class="w-4 h-4"></i>
                            </button>
                            <button id="clear-selection-btn" class="p-1 hover:bg-slate-200 rounded text-slate-500" title="Clear selection">
                                <i data-lucide="x-circle" class="w-4 h-4"></i>
                            </button>
                        </div>
                    </div>

                    <div class="px-4 py-2 border-b text-[11px] text-slate-500 bg-white/30 flex items-center justify-between">
                        <span id="selection-count">0 file selected</span>
                        <button id="refresh-tree-btn" class="text-indigo-500 hover:text-indigo-700 font-semibold" title="Reload tree">
                            Reload
                        </button>
                    </div>

                    <div id="project-tree" class="flex-1 overflow-y-auto p-2 space-y-1">
                        <div class="p-4 text-center text-slate-400 text-xs italic">Loading projects...</div>
                    </div>
                </aside>

                <!-- Left Resizer -->
                <div id="left-resizer" class="resizer"></div>

                <!-- Center: Chat -->
                <section id="chat-workspace" class="flex-1 flex flex-col overflow-hidden relative bg-white">
                    <div id="chat-messages" class="flex-1 overflow-y-auto p-6 space-y-6">
                        <!-- Welcome Message -->
                        <div class="max-w-3xl mx-auto flex gap-4">
                            <div class="w-10 h-10 rounded-xl bg-indigo-600 flex-shrink-0 flex items-center justify-center text-white shadow-lg">
                                <i data-lucide="sparkles" class="w-6 h-6"></i>
                            </div>
                            <div class="flex-1">
                                <h2 class="text-2xl font-bold font-outfit text-slate-800 mb-2">Hello, ${this.app.user.full_name || this.app.user.username}!</h2>
                                <p class="text-slate-600 leading-relaxed">
                                    I am your SRO Research Assistant. Select a project and some papers to start a conversation. You can ask me to summarize research, extract key findings, or find specific evidence.
                                </p>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Chat Input Area -->
                    <div class="p-6 pt-2 bg-gradient-to-t from-white via-white to-transparent">
                        <div class="max-w-3xl mx-auto relative group">
                            <div class="absolute inset-0 bg-indigo-500/5 blur-xl group-focus-within:bg-indigo-500/10 transition-all"></div>
                            <div class="relative bg-white border border-slate-200 rounded-2xl shadow-xl shadow-slate-200/50 flex flex-col overflow-hidden focus-within:ring-2 focus-within:ring-indigo-500/20 transition-all">
                                <textarea id="chat-input" rows="1" placeholder="Ask about your research..." class="w-full p-4 pr-16 bg-transparent resize-none border-none focus:outline-none text-slate-700" style="max-height: 200px"></textarea>
                                <div class="flex items-center justify-between p-2 px-4 border-t bg-slate-50/50">
                                    <div class="flex items-center gap-2">
                                        <button class="p-2 text-slate-400 hover:text-indigo-600 transition-all rounded-lg" title="Voice input">
                                            <i data-lucide="mic" class="w-4 h-4"></i>
                                        </button>
                                        <button class="p-2 text-slate-400 hover:text-indigo-600 transition-all rounded-lg" title="Attach file">
                                            <i data-lucide="paperclip" class="w-4 h-4"></i>
                                        </button>
                                    </div>
                                    <button id="send-btn" class="p-2 bg-indigo-600 text-white rounded-xl shadow-lg shadow-indigo-200 hover:bg-indigo-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed">
                                        <i data-lucide="send-horizontal" class="w-5 h-5"></i>
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </section>

                <!-- Right Resizer -->
                <div id="right-resizer" class="resizer"></div>

                <!-- Right Sidebar: Insights & Notebook -->
                <aside id="right-sidebar" class="bg-slate-50 border-l flex flex-col overflow-hidden" style="width: ${this.rightWidth}px">
                    <div class="flex border-b bg-white">
                        <button class="flex-1 py-3 text-xs font-bold uppercase tracking-widest text-indigo-600 border-b-2 border-indigo-600">AI Insights</button>
                        <button class="flex-1 py-3 text-xs font-bold uppercase tracking-widest text-slate-400 hover:text-slate-600">Notebook</button>
                    </div>

                    <div class="flex-1 flex flex-col overflow-hidden">
                        <!-- Analysis Presets -->
                        <div class="p-4 bg-white/50 border-b">
                            <h3 class="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">Quick Analysis</h3>
                            <div class="grid grid-cols-2 gap-2">
                                <button class="p-2 text-[10px] font-bold bg-white border border-slate-200 rounded-lg text-slate-600 hover:border-indigo-500 transition-all flex flex-col items-center gap-1 shadow-sm">
                                    <i data-lucide="file-text" class="w-4 h-4 text-indigo-500"></i>
                                    <span>Summary</span>
                                </button>
                                <button class="p-2 text-[10px] font-bold bg-white border border-slate-200 rounded-lg text-slate-600 hover:border-indigo-500 transition-all flex flex-col items-center gap-1 shadow-sm">
                                    <i data-lucide="list-checks" class="w-4 h-4 text-emerald-500"></i>
                                    <span>Key Findings</span>
                                </button>
                                <button class="p-2 text-[10px] font-bold bg-white border border-slate-200 rounded-lg text-slate-600 hover:border-indigo-500 transition-all flex flex-col items-center gap-1 shadow-sm">
                                    <i data-lucide="layers" class="w-4 h-4 text-purple-500"></i>
                                    <span>Literature Review</span>
                                </button>
                                <button class="p-2 text-[10px] font-bold bg-white border border-slate-200 rounded-lg text-slate-600 hover:border-indigo-500 transition-all flex flex-col items-center gap-1 shadow-sm">
                                    <i data-lucide="search" class="w-4 h-4 text-amber-500"></i>
                                    <span>Gap Analysis</span>
                                </button>
                            </div>
                        </div>

                        <!-- Sources & Citations -->
                        <div class="flex-1 flex flex-col overflow-hidden">
                             <div class="p-4 flex items-center justify-between">
                                <h3 class="text-xs font-bold text-slate-400 uppercase tracking-wider">Citations</h3>
                                <div id="citation-count" class="text-[10px] font-bold text-slate-300">0 Items</div>
                             </div>
                             <div id="citation-list" class="flex-1 overflow-y-auto px-4 pb-4 space-y-3">
                                <div class="p-8 text-center text-slate-300">
                                    <i data-lucide="quote" class="w-8 h-8 mx-auto mb-2 opacity-20"></i>
                                    <p class="text-[10px]">Citations from AI responses will appear here</p>
                                </div>
                             </div>
                        </div>
                    </div>
                </aside>
            </div>
        `;

        this.initEventListeners(container);
        this.loadProjects(container);
        
        if (window.initIcons) window.initIcons();
        return container;
    }

    initEventListeners(container) {
        container.querySelector('#manage-btn').onclick = () => this.app.navigate('manage');

        // Tree controls
        container.querySelector('#expand-all-btn').onclick = () => {
            this.projectTree.forEach(p => this.expandedProjects.add(p.id));
            this.renderProjectTree(container);
        };
        container.querySelector('#collapse-all-btn').onclick = () => {
            this.expandedProjects.clear();
            this.renderProjectTree(container);
        };
        container.querySelector('#clear-selection-btn').onclick = () => {
            this.selectedSourceIds.clear();
            this.renderProjectTree(container);
        };
        container.querySelector('#refresh-tree-btn').onclick = () => this.loadProjectTree(container);

        // Resizing Logic
        this.setupResizer(container, '#left-resizer', '#left-sidebar', 'left');
        this.setupResizer(container, '#right-resizer', '#right-sidebar', 'right');

        // Textarea auto-resize
        const textarea = container.querySelector('#chat-input');
        textarea.oninput = () => {
            textarea.style.height = 'auto';
            textarea.style.height = textarea.scrollHeight + 'px';
        };

        // Send message
        container.querySelector('#send-btn').onclick = () => this.handleSendMessage(container);
        textarea.onkeydown = (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.handleSendMessage(container);
            }
        };
    }

    setupResizer(container, resizerSelector, sidebarSelector, type) {
        const resizer = container.querySelector(resizerSelector);
        const sidebar = container.querySelector(sidebarSelector);
        let isResizing = false;

        resizer.onmousedown = (e) => {
            isResizing = true;
            resizer.classList.add('resizing');
            document.body.style.cursor = 'col-resize';
            document.body.style.userSelect = 'none';
        };

        window.addEventListener('mousemove', (e) => {
            if (!isResizing) return;
            
            if (type === 'left') {
                const newWidth = e.clientX;
                if (newWidth > 150 && newWidth < 500) {
                    sidebar.style.width = newWidth + 'px';
                    this.leftWidth = newWidth;
                }
            } else {
                const newWidth = window.innerWidth - e.clientX;
                if (newWidth > 200 && newWidth < 600) {
                    sidebar.style.width = newWidth + 'px';
                    this.rightWidth = newWidth;
                }
            }
        });

        window.addEventListener('mouseup', () => {
            if (isResizing) {
                isResizing = false;
                resizer.classList.remove('resizing');
                document.body.style.cursor = 'default';
                document.body.style.userSelect = 'auto';
            }
        });
    }

    // ============================================================
    // PROJECT TREE: load + render with checkboxes (multi-project, multi-file)
    // ============================================================

    async loadProjects(container) {
        return this.loadProjectTree(container);
    }

    async loadProjectTree(container) {
        const treeEl = container.querySelector('#project-tree');
        treeEl.innerHTML = '<div class="p-4 text-center text-slate-400 text-xs italic">Loading projects...</div>';
        try {
            const result = await API.get(`/projects/tree?user_id=${this.app.user.id}`);
            console.log('Project tree response:', result);
            if (result.status === 'success') {
                this.projectTree = (result.data || []).map(p => ({
                    id: p.id,
                    project_name: p.project_name || p.name || `Project ${p.id}`,
                    sources: p.sources || []
                }));
                console.log('Parsed projectTree:', this.projectTree);

                // Build sourceMap
                this.sourceMap.clear();
                this.projectTree.forEach(proj => {
                    proj.sources.forEach(src => {
                        this.sourceMap.set(src.id, {
                            filename: src.filename || `source_${src.id}`,
                            project_id: proj.id,
                            project_name: proj.project_name
                        });
                    });
                });
                console.log('sourceMap size:', this.sourceMap.size);

                // Auto-expand if only one project
                if (this.projectTree.length === 1) {
                    this.expandedProjects.add(this.projectTree[0].id);
                }

                this.renderProjectTree(container);
            }
        } catch (err) {
            console.error('Failed to load project tree', err);
            treeEl.innerHTML = `<div class="p-4 text-center text-rose-500 text-xs">Failed to load: ${err.message}</div>`;
        }
    }

    renderProjectTree(container) {
        const treeEl = container.querySelector('#project-tree');
        treeEl.innerHTML = '';

        if (!this.projectTree.length) {
            treeEl.innerHTML = '<div class="p-4 text-center text-slate-400 text-xs italic">No projects found</div>';
            this.updateSelectionCount(container);
            return;
        }

        this.projectTree.forEach(proj => {
            const sources = proj.sources || [];
            console.log('Project:', proj.project_name, 'sources:', sources);
            const isExpanded = this.expandedProjects.has(proj.id);
            const sourceIds = sources.map(s => s.id);
            console.log('sourceIds from sources:', sourceIds);
            const selectedInProj = sourceIds.filter(id => this.selectedSourceIds.has(id));
            const allSelected = sourceIds.length > 0 && selectedInProj.length === sourceIds.length;
            const someSelected = selectedInProj.length > 0 && !allSelected;

            const projWrapper = document.createElement('div');
            projWrapper.className = 'rounded-lg overflow-hidden border border-slate-200 bg-white';

            const header = document.createElement('div');
            header.className = 'flex items-center gap-2 px-2 py-2 hover:bg-slate-50 cursor-pointer';
            header.innerHTML = `
                <button class="toggle-btn p-1 rounded hover:bg-slate-200 text-slate-500 flex-shrink-0" title="Toggle">
                    <i data-lucide="${isExpanded ? 'chevron-down' : 'chevron-right'}" class="w-4 h-4"></i>
                </button>
                <input type="checkbox" class="proj-cb w-4 h-4 accent-indigo-600 cursor-pointer flex-shrink-0" ${allSelected ? 'checked' : ''} />
                <i data-lucide="folder" class="w-4 h-4 text-indigo-500 flex-shrink-0"></i>
                <span class="flex-1 text-sm font-semibold text-slate-700 truncate">${this.escapeHtml(proj.project_name)}</span>
                <span class="text-[10px] text-slate-400 font-bold">${selectedInProj.length}/${sourceIds.length}</span>
            `;

            const projCb = header.querySelector('.proj-cb');
            projCb.indeterminate = someSelected;
            projCb.onclick = (e) => {
                e.stopPropagation();
                if (e.target.checked) {
                    sourceIds.forEach(id => this.selectedSourceIds.add(id));
                } else {
                    sourceIds.forEach(id => this.selectedSourceIds.delete(id));
                }
                console.log('Project checkbox clicked, selectedSourceIds now:', Array.from(this.selectedSourceIds));
                this.renderProjectTree(container);
            };

            const toggleBtn = header.querySelector('.toggle-btn');
            const toggleFn = (e) => {
                e.stopPropagation();
                if (this.expandedProjects.has(proj.id)) {
                    this.expandedProjects.delete(proj.id);
                } else {
                    this.expandedProjects.add(proj.id);
                }
                this.renderProjectTree(container);
            };
            toggleBtn.onclick = toggleFn;
            header.onclick = (e) => {
                if (e.target.tagName === 'INPUT') return;
                toggleFn(e);
            };

            projWrapper.appendChild(header);

            if (isExpanded) {
                const list = document.createElement('div');
                list.className = 'border-t border-slate-100 bg-slate-50/50';
                if (sources.length === 0) {
                    list.innerHTML = '<div class="p-2 pl-10 text-[11px] text-slate-400 italic">No files in this project</div>';
                } else {
                    sources.forEach(src => {
                        console.log('Rendering source:', src);
                        const checked = this.selectedSourceIds.has(src.id);
                        const row = document.createElement('label');
                        row.className = `flex items-center gap-2 px-2 py-1.5 pl-9 hover:bg-indigo-50/50 cursor-pointer ${checked ? 'bg-indigo-50/40' : ''}`;
                        row.innerHTML = `
                            <input type="checkbox" class="src-cb w-4 h-4 accent-indigo-600 cursor-pointer flex-shrink-0" ${checked ? 'checked' : ''} />
                            <i data-lucide="file-text" class="w-3.5 h-3.5 ${checked ? 'text-indigo-600' : 'text-slate-400'} flex-shrink-0"></i>
                            <span class="text-xs ${checked ? 'text-indigo-700 font-semibold' : 'text-slate-600'} truncate" title="${this.escapeHtml(src.filename || '')}">${this.escapeHtml(src.filename || `source_${src.id}`)}</span>
                        `;
                        const cb = row.querySelector('.src-cb');
                        cb.onclick = (e) => {
                            e.stopPropagation();
                            console.log('Source checkbox clicked, src.id:', src.id, 'checked:', e.target.checked);
                            if (e.target.checked) this.selectedSourceIds.add(src.id);
                            else this.selectedSourceIds.delete(src.id);
                            console.log('selectedSourceIds after click:', Array.from(this.selectedSourceIds));
                            this.renderProjectTree(container);
                        };
                        list.appendChild(row);
                    });
                }
                projWrapper.appendChild(list);
            }

            treeEl.appendChild(projWrapper);
        });

        this.updateSelectionCount(container);
        if (window.initIcons) window.initIcons();
    }

    updateSelectionCount(container) {
        const el = container.querySelector('#selection-count');
        if (!el) return;
        const n = this.selectedSourceIds.size;
        el.textContent = `${n} file${n === 1 ? '' : 's'} selected`;
        el.className = n > 0
            ? 'text-indigo-600 font-bold'
            : 'text-slate-500';
    }

    // ============================================================
    // CHAT: real API call with citations
    // ============================================================

    async handleSendMessage(container) {
        const input = container.querySelector('#chat-input');
        const text = input.value.trim();
        if (!text) return;

        console.log('selectedSourceIds before check:', this.selectedSourceIds, 'size:', this.selectedSourceIds.size);
        if (this.selectedSourceIds.size === 0) {
            this.addChatMessage('assistant',
                'กรุณาเลือกไฟล์อย่างน้อย 1 ไฟล์ทางด้านซ้ายก่อนเริ่มสนทนา', container);
            return;
        }

        this.addChatMessage('user', text, container);
        input.value = '';
        input.style.height = 'auto';

        const loadingMsg = this.addChatMessage('assistant', 'กำลังคิด...', container, true);

        try {
            const sourceIdsArray = Array.from(this.selectedSourceIds).filter(id => id != null && id !== undefined);
            console.log('sourceIdsArray after filter:', sourceIdsArray, 'length:', sourceIdsArray.length);
            if (sourceIdsArray.length === 0) {
                this.updateChatMessage(loadingMsg, '❌ ไม่พบ source_ids ที่ถูกต้องหลังจาก filter null', container);
                return;
            }
            const payload = {
                query: text,
                user_id: this.app.user.id || 1,
                source_ids: sourceIdsArray,
                session_id: this.sessionId || null
            };
            console.log('Sending payload:', payload);
            const res = await API.post('/chat/query', payload);
            console.log('Received response:', res);

            if (res.session_id) this.sessionId = res.session_id;

            const citations = res.citations || [];
            this.lastCitations.clear();
            citations.forEach(c => this.lastCitations.set(c.ref_id, c));

            this.updateChatMessageWithCitations(loadingMsg, res.answer || '(empty)', citations, container);
            this.renderCitationPanel(citations, container);
        } catch (err) {
            console.error('Chat error', err);
            this.updateChatMessage(loadingMsg, '❌ เกิดข้อผิดพลาด: ' + (err.message || err), container);
        }
    }

    // Render answer text and convert [N] markers into hoverable/clickable spans
    renderAnswerHtml(answer, citations) {
        const map = new Map();
        (citations || []).forEach(c => map.set(c.ref_id, c));

        // Escape, then re-inject citation spans
        const escaped = this.escapeHtml(answer);
        return escaped.replace(/\[(\d+)\]/g, (full, num) => {
            const n = parseInt(num, 10);
            const c = map.get(n);
            if (!c) return full;
            const tip = `${c.filename}${c.page_number ? ' · p.' + c.page_number : ''}\n\n${(c.chunk_text || '').slice(0, 240)}${(c.chunk_text || '').length > 240 ? '…' : ''}`;
            const tipAttr = this.escapeHtml(tip);
            return `<span class="citation-ref" data-ref="${n}" data-tip="${tipAttr}" tabindex="0">[${n}]</span>`;
        });
    }

    attachCitationHandlers(rootEl, container) {
        const refs = rootEl.querySelectorAll('.citation-ref');
        refs.forEach(el => {
            el.onmouseenter = (e) => this.showTooltip(e.currentTarget, container);
            el.onmouseleave = () => this.hideTooltip(container);
            el.onfocus = (e) => this.showTooltip(e.currentTarget, container);
            el.onblur = () => this.hideTooltip(container);
            el.onclick = (e) => {
                const n = parseInt(e.currentTarget.dataset.ref, 10);
                const target = container.querySelector(`#citation-card-${n}`);
                if (target) {
                    target.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    target.classList.add('citation-flash');
                    setTimeout(() => target.classList.remove('citation-flash'), 1500);
                }
            };
        });
    }

    showTooltip(refEl, container) {
        let tip = container.querySelector('#citation-tooltip');
        if (!tip) {
            tip = document.createElement('div');
            tip.id = 'citation-tooltip';
            tip.className = 'citation-tooltip';
            container.appendChild(tip);
        }
        const text = refEl.dataset.tip || '';
        tip.textContent = text;
        tip.style.display = 'block';
        const rect = refEl.getBoundingClientRect();
        const containerRect = container.getBoundingClientRect();
        const top = rect.bottom - containerRect.top + 6;
        let left = rect.left - containerRect.left;
        // Clamp to container width
        const maxLeft = containerRect.width - 380;
        if (left > maxLeft) left = maxLeft;
        if (left < 8) left = 8;
        tip.style.top = top + 'px';
        tip.style.left = left + 'px';
    }

    hideTooltip(container) {
        const tip = container.querySelector('#citation-tooltip');
        if (tip) tip.style.display = 'none';
    }

    renderCitationPanel(citations, container) {
        const list = container.querySelector('#citation-list');
        const counter = container.querySelector('#citation-count');
        if (counter) counter.textContent = `${citations.length} Item${citations.length === 1 ? '' : 's'}`;
        list.innerHTML = '';

        if (!citations.length) {
            list.innerHTML = `
                <div class="p-8 text-center text-slate-300">
                    <i data-lucide="quote" class="w-8 h-8 mx-auto mb-2 opacity-20"></i>
                    <p class="text-[10px]">No citations in this answer</p>
                </div>`;
            if (window.initIcons) window.initIcons();
            return;
        }

        citations.forEach(cit => {
            const div = document.createElement('div');
            div.id = `citation-card-${cit.ref_id}`;
            div.className = 'citation-card p-3 bg-white border border-slate-200 rounded-xl shadow-sm hover:border-indigo-400 transition-all cursor-pointer group';
            const pageStr = cit.page_number ? `p.${cit.page_number}` : (cit.chunk_index != null ? `chunk #${cit.chunk_index}` : '');
            const projStr = cit.project_name ? `<span class="text-[10px] text-slate-400">${this.escapeHtml(cit.project_name)}</span>` : '';
            div.innerHTML = `
                <div class="flex items-start justify-between mb-2 gap-2">
                    <div class="flex items-center gap-2 min-w-0">
                        <span class="text-[10px] font-bold text-white bg-indigo-600 px-2 py-0.5 rounded-full flex-shrink-0">[${cit.ref_id}]</span>
                        <span class="text-[11px] font-semibold text-slate-700 truncate" title="${this.escapeHtml(cit.filename || '')}">${this.escapeHtml(cit.filename || '')}</span>
                    </div>
                    ${pageStr ? `<span class="text-[10px] text-slate-400 flex-shrink-0">${pageStr}</span>` : ''}
                </div>
                ${projStr}
                <p class="text-[11px] text-slate-600 mt-2 leading-relaxed line-clamp-4">${this.escapeHtml(cit.chunk_text || '')}</p>
            `;
            list.appendChild(div);
        });
        if (window.initIcons) window.initIcons();
    }

    // ============================================================
    // Message rendering
    // ============================================================

    addChatMessage(role, text, container, isLoading = false) {
        const chatMessages = container.querySelector('#chat-messages');
        const div = document.createElement('div');
        div.className = `max-w-3xl mx-auto flex gap-4 ${role === 'user' ? 'flex-row-reverse' : ''}`;

        div.innerHTML = `
            <div class="w-10 h-10 rounded-xl flex-shrink-0 flex items-center justify-center text-white shadow-lg ${role === 'user' ? 'bg-slate-800' : 'bg-indigo-600'}">
                <i data-lucide="${role === 'user' ? 'user' : 'sparkles'}" class="w-6 h-6"></i>
            </div>
            <div class="flex-1 min-w-0 ${role === 'user' ? 'text-right' : ''}">
                <div class="inline-block max-w-full p-4 rounded-2xl ${role === 'user' ? 'bg-indigo-50 text-indigo-900 rounded-tr-none' : 'bg-white border border-slate-200 text-slate-700 shadow-sm rounded-tl-none'}">
                    <div class="chat-body whitespace-pre-wrap break-words ${isLoading ? 'animate-pulse' : ''}">${this.escapeHtml(text)}</div>
                </div>
            </div>
        `;

        chatMessages.appendChild(div);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        if (window.initIcons) window.initIcons();
        return div;
    }

    updateChatMessage(msgElement, text, container) {
        const body = msgElement.querySelector('.chat-body');
        body.textContent = text;
        body.classList.remove('animate-pulse');
        const chatMessages = container.querySelector('#chat-messages');
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    updateChatMessageWithCitations(msgElement, answer, citations, container) {
        const body = msgElement.querySelector('.chat-body');
        body.classList.remove('animate-pulse');
        body.innerHTML = this.renderAnswerHtml(answer, citations);
        this.attachCitationHandlers(body, container);
        const chatMessages = container.querySelector('#chat-messages');
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    escapeHtml(s) {
        if (s == null) return '';
        return String(s)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }
}
