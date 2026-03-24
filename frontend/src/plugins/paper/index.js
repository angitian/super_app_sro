import { API } from '../../core/api.js';

export class PaperPlugin {
    constructor(app) {
        this.app = app;
        this.projects = [];
        this.selectedProject = null;
        this.selectedPaper = null;
        this.papers = [];
        
        this.leftWidth = 280;
        this.rightWidth = 320;
    }

    async render() {
        const container = document.createElement('div');
        container.className = "flex-1 flex flex-col overflow-hidden bg-white";
        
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
                <!-- Left Sidebar: Projects & Papers -->
                <aside id="left-sidebar" class="bg-slate-50 border-r flex flex-col overflow-hidden relative" style="width: ${this.leftWidth}px">
                    <div class="p-4 border-b bg-white/50">
                        <h3 class="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">Your Projects</h3>
                        <div class="relative">
                            <select id="project-select" class="w-full pl-3 pr-8 py-2 bg-white border border-slate-200 rounded-lg text-sm font-semibold appearance-none focus:outline-none focus:ring-2 focus:ring-indigo-500 transition-all shadow-sm">
                                <option value="">Select a project...</option>
                            </select>
                            <div class="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none">
                                <i data-lucide="chevron-down" class="w-4 h-4 text-slate-400"></i>
                            </div>
                        </div>
                    </div>
                    
                    <div class="flex-1 flex flex-col overflow-hidden">
                        <div class="p-4 flex items-center justify-between">
                             <h3 class="text-xs font-bold text-slate-400 uppercase tracking-wider">Papers</h3>
                             <button id="add-paper-btn" class="p-1 hover:bg-slate-200 rounded text-slate-500 transition-all" title="Add paper">
                                <i data-lucide="plus" class="w-4 h-4"></i>
                             </button>
                        </div>
                        <ul id="paper-list" class="flex-1 overflow-y-auto px-2 space-y-1">
                            <div class="p-4 text-center text-slate-400 text-xs italic">Select a project to see papers</div>
                        </ul>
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
                                <div class="text-[10px] font-bold text-slate-300">0 Items</div>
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
        
        const projectSelect = container.querySelector('#project-select');
        projectSelect.onchange = (e) => this.handleProjectChange(e.target.value, container);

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

    async loadProjects(container) {
        try {
            const result = await API.get(`/projects?user_id=${this.app.user.id}`);
            if (result.status === 'success') {
                this.projects = result.data;
                const select = container.querySelector('#project-select');
                this.projects.forEach(p => {
                    const opt = document.createElement('option');
                    opt.value = p.id;
                    opt.textContent = p.project_name;
                    select.appendChild(opt);
                });
            }
        } catch (err) {
            console.error("Failed to load projects", err);
        }
    }

    async handleProjectChange(projectId, container) {
        if (!projectId) {
            this.selectedProject = null;
            this.papers = [];
            this.renderPaperList(container);
            return;
        }

        this.selectedProject = this.projects.find(p => p.id == projectId);
        try {
            // Re-use source listing endpoint or project tree
            const result = await API.get(`/projects/tree?user_id=${this.app.user.id}`);
            if (result.status === 'success') {
                const projectData = result.data.find(p => p.id == projectId);
                this.papers = projectData?.sources || [];
                this.renderPaperList(container);
            }
        } catch (err) {
            console.error("Failed to load papers", err);
        }
    }

    renderPaperList(container) {
        const list = container.querySelector('#paper-list');
        list.innerHTML = '';
        
        if (this.papers.length === 0) {
            list.innerHTML = '<div class="p-4 text-center text-slate-400 text-xs italic">No papers found</div>';
            return;
        }

        this.papers.forEach(paper => {
            const li = document.createElement('li');
            li.className = `p-3 rounded-xl cursor-pointer transition-all flex flex-col gap-1 border border-transparent ${this.selectedPaper?.id === paper.id ? 'bg-indigo-50 border-indigo-100' : 'hover:bg-slate-100'}`;
            
            // เพิ่มการแสดงปี (Year) และชื่อคนเขียน (Authors) สั้นๆ ใต้ชื่อไฟล์
            const yearLabel = paper.publication_year ? `<span class="text-[10px] text-indigo-500 font-bold">${paper.publication_year}</span>` : '';
            const authorLabel = paper.authors ? `<span class="text-[10px] text-slate-400 truncate">${paper.authors}</span>` : '';

            li.innerHTML = `
                <div class="flex items-center gap-3">
                    <i data-lucide="file-text" class="w-4 h-4 flex-shrink-0 ${this.selectedPaper?.id === paper.id ? 'text-indigo-600' : 'text-slate-400'}"></i>
                    <span class="text-sm font-semibold truncate text-slate-700">${paper.filename}</span>
                    ${yearLabel}
                </div>
                ${authorLabel}
            `;
            li.onclick = () => {
                this.selectedPaper = paper;
                this.renderPaperList(container);
                // Potential future: Show paper preview or details
            };
            list.appendChild(li);
        });
        
        if (window.initIcons) window.initIcons();
    }

    async handleSendMessage(container) {
        const input = container.querySelector('#chat-input');
        const text = input.value.trim();
        if (!text) return;

        // Add user message to UI
        this.addChatMessage('user', text, container);
        input.value = '';
        input.style.height = 'auto';

        // Fake AI Response for now
        const loadingMsg = this.addChatMessage('assistant', '...', container, true);

        try {
            // Simulate a delay
            await new Promise(r => setTimeout(r, 1000));
            
            const responseText = "Based on the papers in this project, I found that " + text + " is a significant factor. Here is the evidence from your documents.";
            this.updateChatMessage(loadingMsg, responseText, container);
            
            // Add mock citations
            this.addCitations([
                { id: 1, source: 'Paper_A.pdf', snippet: '...this factor showed a 20% increase in productivity...', page: 12 },
                { id: 2, source: 'Study_B.pdf', snippet: '...correlation between X and Y was found to be strong...', page: 5 }
            ], container);

        } catch (err) {
            this.updateChatMessage(loadingMsg, "Error: " + err.message, container);
        }
    }

    addCitations(citations, container) {
        const list = container.querySelector('#citation-list');
        list.innerHTML = '';
        
        container.querySelector('.text-slate-300').textContent = `${citations.length} Items`;

        citations.forEach(cit => {
            const div = document.createElement('div');
            div.className = "p-4 bg-white border border-slate-200 rounded-2xl shadow-sm hover:border-indigo-500 transition-all cursor-pointer group";
            div.innerHTML = `
                <div class="flex items-center justify-between mb-2">
                    <span class="text-[10px] font-bold text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded-full">${cit.source}</span>
                    <span class="text-[10px] text-slate-400">Page ${cit.page}</span>
                </div>
                <p class="text-xs text-slate-600 italic line-clamp-3">"${cit.snippet}"</p>
                <div class="mt-2 flex items-center gap-1 text-[10px] font-bold text-slate-400 group-hover:text-indigo-600">
                    <i data-lucide="external-link" class="w-3 h-3"></i>
                    <span>View passage</span>
                </div>
            `;
            list.appendChild(div);
        });
        if (window.initIcons) window.initIcons();
    }

    addChatMessage(role, text, container, isLoading = false) {
        const chatMessages = container.querySelector('#chat-messages');
        const div = document.createElement('div');
        div.className = `max-w-3xl mx-auto flex gap-4 ${role === 'user' ? 'flex-row-reverse' : ''}`;
        
        div.innerHTML = `
            <div class="w-10 h-10 rounded-xl flex-shrink-0 flex items-center justify-center text-white shadow-lg ${role === 'user' ? 'bg-slate-800' : 'bg-indigo-600'}">
                <i data-lucide="${role === 'user' ? 'user' : 'sparkles'}" class="w-6 h-6"></i>
            </div>
            <div class="flex-1 ${role === 'user' ? 'text-right' : ''}">
                <div class="inline-block p-4 rounded-2xl ${role === 'user' ? 'bg-indigo-50 text-indigo-900 rounded-tr-none' : 'bg-white border border-slate-200 text-slate-700 shadow-sm rounded-tl-none'}">
                    <p class="whitespace-pre-wrap ${isLoading ? 'animate-pulse' : ''}">${text}</p>
                </div>
            </div>
        `;
        
        chatMessages.appendChild(div);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        if (window.initIcons) window.initIcons();
        return div;
    }

    updateChatMessage(msgElement, text, container) {
        const p = msgElement.querySelector('p');
        p.textContent = text;
        p.classList.remove('animate-pulse');
        const chatMessages = container.querySelector('#chat-messages');
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
}
