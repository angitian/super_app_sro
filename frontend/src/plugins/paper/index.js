import { API } from '../../core/api.js';

// Import interactive citation system
import { initChat } from './chat.js';
import { initBibliography } from './bibliography.js';

// Import TypeScript types for type safety
// Note: In TypeScript environment, this would be:
// import { SourceWithPaper, ProjectTree, PaperMetadata } from '../../types/schema.js';

export class PaperPlugin {
    constructor(app) {
        this.app = app;
        this.projects = [];
        this.selectedProject = null;
        this.selectedPaper = null;
        this.papers = [];
        
        // New multi-selection state
        this.selectedProjects = new Set();
        this.selectedFiles = new Set();
        this.expandedProjects = new Set();
        
        this.leftWidth = 280;
        this.rightWidth = 320;
        this.loadingInterval = null;
        
        // Add custom CSS for loading animation
        this.addLoadingStyles();
    }

    addLoadingStyles() {
        if (!document.getElementById('loading-styles')) {
            const style = document.createElement('style');
            style.id = 'loading-styles';
            style.textContent = `
                .thinking-dots {
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    width: 100%;
                    height: 100%;
                }
                
                .thinking-dots i {
                    animation: pulse 1.5s cubic-bezier(0.4, 0, 0.6, 1) infinite;
                }
                
                @keyframes pulse {
                    0%, 100% {
                        opacity: 1;
                    }
                    50% {
                        opacity: 0.5;
                    }
                }
                
                .loading-message {
                    background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
                    background-size: 200% 100%;
                    animation: loading 1.5s infinite;
                }
                
                @keyframes loading {
                    0% {
                        background-position: 200% 0;
                    }
                    100% {
                        background-position: -200% 0;
                    }
                }
            `;
            document.head.appendChild(style);
        }
    }

    async render() {
        const container = document.createElement('div');
        container.className = "flex-1 flex flex-col overflow-hidden bg-white";
        container.id = "paper-plugin-container";
        
        container.innerHTML = `
            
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

            
            <div class="flex-1 flex overflow-hidden">
                
                <aside id="left-sidebar" class="bg-slate-50 border-r flex flex-col overflow-hidden relative" style="width: ${this.leftWidth}px">
                    <div class="p-4 border-b bg-white/50">
                        <div class="flex items-center justify-between mb-3">
                            <h3 class="text-xs font-bold text-slate-400 uppercase tracking-wider">งานวิจัย</h3>
                            <div class="flex items-center gap-2">
                                <label class="flex items-center gap-2 text-xs text-slate-600 cursor-pointer hover:text-slate-800">
                                    <input type="checkbox" id="select-all-projects" class="w-3 h-3 text-indigo-600 rounded focus:ring-indigo-500">
                                    <span>เลือกทั้งหมด</span>
                                </label>
                            </div>
                        </div>
                        <div id="selected-counter" class="text-xs text-slate-600 bg-slate-100 px-2 py-1 rounded">
                            เลือกแล้ว: <span id="selected-count">0 โปรเจกต์, 0 ไฟล์</span>
                        </div>
                    </div>
                    
                    <div id="project-accordion" class="flex-1 overflow-y-auto">
                        <div class="p-4 text-center text-slate-400 text-xs italic">
                            <i data-lucide="loader-2" class="w-4 h-4 animate-spin inline-block mr-2"></i>
                            กำลังโหลดโปรเจกต์...
                        </div>
                    </div>
                </aside>

                
                <div id="left-resizer" class="resizer"></div>

                
                <section id="chat-workspace" class="flex-1 flex flex-col overflow-hidden relative bg-white">
                    <div id="chat-messages" class="flex-1 overflow-y-auto p-6 space-y-6">
                        
                        <div class="text-center py-12">
                            <i data-lucide="book-open" class="w-12 h-12 text-slate-300 mx-auto mb-4"></i>
                            <h3 class="text-lg font-semibold text-slate-700 mb-2">ยินดีต้อนรับสู่ SRO Research Assistant</h3>
                            <p class="text-slate-500 max-w-md mx-auto leading-relaxed">
                                ฉันคือผู้ช่วยวิจัย SRO ของคุณ เลือกโปรเจกต์และงานวิจัยหลายชิ้นโดยใช้ช่องทำเครื่องหมายในแถบด้านข้างเพื่อเริ่มการสนทนา คุณสามารถถามฉันเกี่ยวกับการสรุปงานวิจัย ดึงข้อมูลสำคัญ หรือหาหลักฐานเฉพาะเจาะจงจากเอกสารที่คุณเลือกได้
                            </p>
                        </div>
                    </div>
                    
                    
                    <div class="p-6 pt-2 bg-gradient-to-t from-white via-white to-transparent">
                        <div class="max-w-3xl mx-auto relative group">
                            <div class="absolute inset-0 bg-indigo-500/5 blur-xl group-focus-within:bg-indigo-500/10 transition-all"></div>
                            <div class="relative bg-white border border-slate-200 rounded-2xl shadow-xl shadow-slate-200/50 flex flex-col overflow-hidden focus-within:ring-2 focus-within:ring-indigo-500/20 transition-all">
                                <textarea id="chat-input" rows="1" placeholder="ถามเกี่ยวกับงานวิจัยของคุณ..." class="w-full p-4 pr-16 bg-transparent resize-none border-none focus:outline-none text-slate-700" style="max-height: 200px"></textarea>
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

                
                <div id="right-resizer" class="resizer"></div>

                
                <aside id="right-sidebar" class="bg-slate-50 border-l flex flex-col overflow-hidden" style="width: ${this.rightWidth}px">
                    <div class="flex border-b bg-white">
                        <button class="flex-1 py-3 text-xs font-bold uppercase tracking-widest text-indigo-600 border-b-2 border-indigo-600">AI Insights</button>
                        <button class="flex-1 py-3 text-xs font-bold uppercase tracking-widest text-slate-400 hover:text-slate-600">Notebook</button>
                    </div>

                    <div class="flex-1 flex flex-col overflow-hidden">
                        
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
        
        // Make plugin globally accessible for modal handlers
        window.paperPlugin = this;
        
        if (window.initIcons) window.initIcons();
        // Initialize interactive citation system
        setTimeout(async () => {
            await initChat();
            await initBibliography();
        }, 100);

        return container;
    }

    initEventListeners(container) {
        container.querySelector('#manage-btn').onclick = () => this.app.navigate('manage');
        
        // Select All Projects functionality
        const selectAllCheckbox = container.querySelector('#select-all-projects');
        selectAllCheckbox.onchange = (e) => this.handleSelectAllProjects(e.target.checked, container);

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
            const result = await API.get(`/projects/tree?user_id=${this.app.user.id}`);
            if (result.status === 'success') {
                this.projects = result.data;
                this.renderProjectAccordion(container);
            }
        } catch (err) {
            console.error("Failed to load projects", err);
            const accordion = container.querySelector('#project-accordion');
            accordion.innerHTML = `
                <div class="p-4 text-center text-red-400 text-xs italic">
                    <i data-lucide="alert-circle" class="w-4 h-4 inline-block mr-2"></i>
                    Failed to load projects
                </div>
            `;
        }
    }

    renderProjectAccordion(container) {
        const accordion = container.querySelector('#project-accordion');
        
        if (!this.projects || this.projects.length === 0) {
            accordion.innerHTML = `
                <div class="p-4 text-center text-slate-400 text-xs italic">
                    <i data-lucide="folder-open" class="w-4 h-4 inline-block mr-2"></i>
                    No projects found
                </div>
            `;
            return;
        }

        accordion.innerHTML = this.projects.map(project => {
            const isExpanded = this.expandedProjects.has(project.id);
            const projectFiles = project.sources || [];
            const selectedFilesInProject = projectFiles.filter(file => this.selectedFiles.has(file.id));
            const isProjectSelected = this.selectedProjects.has(project.id);
            const isIndeterminate = selectedFilesInProject.length > 0 && selectedFilesInProject.length < projectFiles.length;

            return `
                <div class="accordion-item border-b border-slate-200" data-project-id="${project.id}">
                    <div class="accordion-header flex items-center gap-3 p-3 hover:bg-slate-50 cursor-pointer">
                        <input type="checkbox" 
                               class="project-checkbox w-4 h-4 text-indigo-600 rounded focus:ring-indigo-500" 
                               data-project-id="${project.id}"
                               ${isProjectSelected ? 'checked' : ''}
                               ${isIndeterminate ? 'indeterminate' : ''}>
                        
                        <button class="accordion-toggle flex-1 text-left flex items-center gap-2" onclick="window.paperPlugin.toggleAccordion(${project.id})">
                            <i data-lucide="chevron-right" class="w-4 h-4 transition-transform ${isExpanded ? 'rotate-90' : ''}"></i>
                            <span class="font-medium text-sm text-slate-800">${project.project_name}</span>
                            <span class="text-xs text-slate-500">(${projectFiles.length} files)</span>
                        </button>
                    </div>
                    
                    <div class="accordion-content ${isExpanded ? '' : 'hidden'}">
                        <div class="pl-8 pr-3 pb-3 space-y-1">
                            ${projectFiles.map(file => {
                                const paperTitle = file.metadata?.title || file.ai_title || file.display_name || file.filename || 'Untitled';
                                const displayName = file.filename || file.display_name || 'Untitled';
                                
                                return `
                                    <div class="flex items-center gap-3 p-2 rounded hover:bg-slate-100 transition-colors group">
                                        <input type="checkbox" 
                                               class="file-checkbox w-3 h-3 text-indigo-500 rounded focus:ring-indigo-500" 
                                               data-project-id="${project.id}"
                                               data-file-id="${file.id}"
                                               ${this.selectedFiles.has(file.id) ? 'checked' : ''}>
                                        <label class="flex items-center gap-2 flex-1 cursor-pointer min-w-0" for="file-${file.id}">
                                            <i data-lucide="file-text" class="w-3 h-3 text-slate-400 flex-shrink-0"></i>
                                            <div class="flex-1 min-w-0">
                                                <div class="text-xs font-medium text-slate-800 truncate" title="${paperTitle}">${paperTitle}</div>
                                                <div class="text-[10px] text-slate-500 truncate" title="${displayName}">${displayName}</div>
                                            </div>
                                        </label>
                                        <button onclick="event.stopPropagation(); window.paperPlugin.showPaperDetails(${file.id})" 
                                                class="p-1.5 hover:bg-indigo-100 rounded-lg text-indigo-600 transition-all flex-shrink-0 opacity-0 group-hover:opacity-100" 
                                                title="ดูรายละเอียด">
                                            <i data-lucide="eye" class="w-3 h-3"></i>
                                        </button>
                                    </div>
                                `;
                            }).join('')}
                        </div>
                    </div>
                </div>
            `;
        }).join('');

        // Add event listeners for checkboxes
        this.addCheckboxListeners(container);
        this.updateSelectedCounter(container);
        
        if (window.initIcons) window.initIcons();
    }

    toggleAccordion(projectId) {
        if (this.expandedProjects.has(projectId)) {
            this.expandedProjects.delete(projectId);
        } else {
            this.expandedProjects.add(projectId);
        }
        
        const container = document.querySelector('#paper-plugin-container');
        this.renderProjectAccordion(container);
    }

    addCheckboxListeners(container) {
        // Project checkbox listeners
        container.querySelectorAll('.project-checkbox').forEach(checkbox => {
            checkbox.onchange = (e) => {
                const projectId = parseInt(e.target.dataset.projectId);
                this.handleProjectCheckbox(projectId, e.target.checked, container);
            };
        });

        // File checkbox listeners
        container.querySelectorAll('.file-checkbox').forEach(checkbox => {
            checkbox.onchange = (e) => {
                const projectId = parseInt(e.target.dataset.projectId);
                const fileId = parseInt(e.target.dataset.fileId);
                this.handleFileCheckbox(projectId, fileId, e.target.checked, container);
            };
        });
    }

    handleProjectCheckbox(projectId, isChecked, container) {
        const project = this.projects.find(p => p.id === projectId);
        const projectFiles = project.sources || [];

        if (isChecked) {
            // Select all files in this project
            this.selectedProjects.add(projectId);
            projectFiles.forEach(file => {
                this.selectedFiles.add(file.id);
            });
        } else {
            // Deselect all files in this project
            this.selectedProjects.delete(projectId);
            projectFiles.forEach(file => {
                this.selectedFiles.delete(file.id);
            });
        }

        this.renderProjectAccordion(container);
        this.updateSelectAllCheckbox(container);
    }

    handleFileCheckbox(projectId, fileId, isChecked, container) {
        const project = this.projects.find(p => p.id === projectId);
        const projectFiles = project.sources || [];

        if (isChecked) {
            this.selectedFiles.add(fileId);
        } else {
            this.selectedFiles.delete(fileId);
        }

        // Update project checkbox state
        const selectedFilesInProject = projectFiles.filter(file => this.selectedFiles.has(file.id));
        
        if (selectedFilesInProject.length === 0) {
            this.selectedProjects.delete(projectId);
        } else if (selectedFilesInProject.length === projectFiles.length) {
            this.selectedProjects.add(projectId);
        } else {
            // Mixed state - remove from selectedProjects but don't update checkbox yet
            this.selectedProjects.delete(projectId);
        }

        this.renderProjectAccordion(container);
        this.updateSelectAllCheckbox(container);
    }

    handleSelectAllProjects(isChecked, container) {
        if (isChecked) {
            // Select all projects and all files
            this.projects.forEach(project => {
                this.selectedProjects.add(project.id);
                const projectFiles = project.sources || [];
                projectFiles.forEach(file => {
                    this.selectedFiles.add(file.id);
                });
            });
        } else {
            // Deselect everything
            this.selectedProjects.clear();
            this.selectedFiles.clear();
        }

        this.renderProjectAccordion(container);
        container.querySelector('#select-all-projects').checked = isChecked;
    }

    updateSelectAllCheckbox(container) {
        const selectAllCheckbox = container.querySelector('#select-all-projects');
        
        if (this.selectedProjects.size === 0 && this.selectedFiles.size === 0) {
            selectAllCheckbox.checked = false;
            selectAllCheckbox.indeterminate = false;
        } else if (this.selectedProjects.size === this.projects.length) {
            // Check if all files are selected
            const totalFiles = this.projects.reduce((sum, project) => sum + (project.sources?.length || 0), 0);
            if (this.selectedFiles.size === totalFiles) {
                selectAllCheckbox.checked = true;
                selectAllCheckbox.indeterminate = false;
            } else {
                selectAllCheckbox.checked = false;
                selectAllCheckbox.indeterminate = true;
            }
        } else {
            selectAllCheckbox.checked = false;
            selectAllCheckbox.indeterminate = true;
        }
    }

    updateSelectedCounter(container) {
        const counter = container.querySelector('#selected-count');
        const selectedProjectCount = this.selectedProjects.size;
        const selectedFileCount = this.selectedFiles.size;
        counter.textContent = `${selectedProjectCount} project${selectedProjectCount !== 1 ? 's' : ''}, ${selectedFileCount} file${selectedFileCount !== 1 ? 's' : ''}`;
    }

    async handleSendMessage(container) {
        const input = container.querySelector('#chat-input');
        const text = input.value.trim();
        if (!text) return;

        // Get selected context
        const selectedFiles = Array.from(this.selectedFiles);
        if (selectedFiles.length === 0) {
            this.addChatMessage('system', "กรุณาเลือกอย่างน้อยหนึ่งงานวิจัยจากแถบด้านข้างเพื่อเริ่มการสนทนาวิจัย", container, false);
            return;
        }

        // Add user message to UI
        this.addChatMessage('user', text, container);
        input.value = '';
        input.style.height = 'auto';

        // Show loading message with animation
        const loadingMsg = this.addChatMessage('assistant', 'กำลังคิด', container, true);
        this.startLoadingAnimation(loadingMsg);

        try {
            // Call the real Research Chat API
            const response = await API.post('/research/chat/ask', {
                message: text,
                source_ids: selectedFiles,
                depth: "balanced", // Default to balanced as per backend recommendation
                project_id: this.projects.length > 0 ? this.projects[0].id : 1, // Fallback if no projects
                user_id: this.app.user.id
            });
            
            if (response.answer) {
                this.stopLoadingAnimation();
                // Remove all loading animation classes and effects
                const p = loadingMsg.querySelector('p');
                const iconDiv = loadingMsg.querySelector('.thinking-dots');
                const messageDiv = loadingMsg.querySelector('.inline-block');
                
                if (p) {
                    p.classList.remove('animate-pulse');
                    p.style.animation = 'none';
                }
                if (messageDiv) {
                    messageDiv.classList.remove('loading-message');
                    messageDiv.style.animation = 'none';
                }
                if (iconDiv) {
                    iconDiv.innerHTML = '<i data-lucide="sparkles" class="w-6 h-6"></i>';
                    if (window.initIcons) window.initIcons();
                }
                
                this.updateChatMessage(loadingMsg, response.answer, container);
                
                // Handle citations if present
                if (response.citations && response.citations.length > 0) {
                    this.addCitations(response.citations, container);
                }
            } else {
                throw new Error("No response from AI");
            }

        } catch (err) {
            this.stopLoadingAnimation();
            console.error("Chat Error:", err);
            
            // Remove all loading animation classes for error
            const p = loadingMsg.querySelector('p');
            const iconDiv = loadingMsg.querySelector('.thinking-dots');
            const messageDiv = loadingMsg.querySelector('.inline-block');
            
            if (p) {
                p.classList.remove('animate-pulse');
                p.style.animation = 'none';
            }
            if (messageDiv) {
                messageDiv.classList.remove('loading-message');
                messageDiv.style.animation = 'none';
            }
            if (iconDiv) {
                iconDiv.innerHTML = '<i data-lucide="alert-circle" class="w-6 h-6"></i>';
                if (window.initIcons) window.initIcons();
            }
            
            this.updateChatMessage(loadingMsg, "ข้อผิดพลาด: " + (err.message || "ไม่สามารถรับการตอบกลับจากผู้ช่วยวิจัยได้"), container);
        }
    }

    // ✅ Method for handling experimental data from citations
    handleExperimentalData(citation) {
        // Safe p_value access with default from backend data
        const pValue = citation.p_value ?? null;
        const significance = pValue !== null ? (pValue < 0.05 ? 'significant' : 'not significant') : 'unknown';
        
        return {
            ...citation,
            p_value: pValue,
            significance_level: significance
        };
    }

    addCitations(citations, container) {
        const list = container.querySelector('#citation-list');
        list.innerHTML = '';
        
        const countDisplay = container.querySelector('#right-sidebar .text-slate-300');
        if (countDisplay) countDisplay.textContent = `${citations.length} Items`;

        citations.forEach(cit => {
            const div = document.createElement('div');
            div.className = "p-4 bg-white border border-slate-200 rounded-2xl shadow-sm hover:border-indigo-500 transition-all cursor-pointer group";
            
            // Backend returns ref_id, source_id, chunk_id, preview_text
            // It might also return p_value if it's an experimental chunk
            const pValueDisplay = cit.p_value !== undefined && cit.p_value !== null ? 
                `<span class="text-[10px] font-bold ${cit.p_value < 0.05 ? 'text-emerald-600' : 'text-slate-400'}">
                    p=${cit.p_value.toFixed(3)}
                </span>` : '';
            
            const sourceName = cit.source_name || `Paper ${cit.source_id}`;
            
            div.innerHTML = `
                <div class="flex items-center justify-between mb-2">
                    <span class="text-[10px] font-bold text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded-full">[${cit.ref_id}] ${sourceName}</span>
                    <div class="flex items-center gap-2">
                        ${pValueDisplay}
                    </div>
                </div>
                <p class="text-xs text-slate-600 italic line-clamp-3">"${cit.preview_text || cit.snippet || ''}"</p>
                <div class="mt-2 flex items-center gap-1 text-[10px] font-bold text-slate-400 group-hover:text-indigo-600">
                    <i data-lucide="external-link" class="w-3 h-3"></i>
                    <span>View passage</span>
                </div>
            `;
            
            div.onclick = () => {
                // Future: implementation to scroll to or highlight the chunk
                console.log("Citation clicked:", cit);
            };
            
            list.appendChild(div);
        });
        if (window.initIcons) window.initIcons();
    }

    addChatMessage(role, text, container, isLoading = false) {
        const chatMessages = container.querySelector('#chat-messages');
        const div = document.createElement('div');
        div.className = `max-w-3xl mx-auto flex gap-4 ${role === 'user' ? 'flex-row-reverse' : ''}`;
        
        const iconHtml = isLoading ? 
            '<div class="thinking-dots"><i data-lucide="loader-2" class="w-6 h-6 animate-spin"></i></div>' :
            `<i data-lucide="${role === 'user' ? 'user' : 'sparkles'}" class="w-6 h-6"></i>`;
        
        // Remove loading animation classes to prevent blinking
        const messageClass = ''; // Removed loading-message class
        
        div.innerHTML = `
            <div class="w-10 h-10 rounded-xl flex-shrink-0 flex items-center justify-center text-white shadow-lg ${role === 'user' ? 'bg-slate-800' : 'bg-indigo-600'}">
                ${iconHtml}
            </div>
            <div class="flex-1 ${role === 'user' ? 'text-right' : ''}">
                <div class="inline-block p-4 rounded-2xl ${role === 'user' ? 'bg-indigo-50 text-indigo-900 rounded-tr-none' : 'bg-white border border-slate-200 text-slate-700 shadow-sm rounded-tl-none'} ${messageClass}">
                    <p class="whitespace-pre-wrap">${text}</p>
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

    startLoadingAnimation(msgElement) {
        const p = msgElement.querySelector('p');
        const messages = ['กำลังคิด', 'กำลังคิด.', 'กำลังคิด..', 'กำลังคิด...'];
        let index = 0;
        
        this.loadingInterval = setInterval(() => {
            p.textContent = messages[index % messages.length];
            index++;
        }, 500);
    }

    stopLoadingAnimation() {
        if (this.loadingInterval) {
            clearInterval(this.loadingInterval);
            this.loadingInterval = null;
        }
    }

    async showPaperDetails(sourceId) {
        try {
            const result = await API.get(`/sources/${sourceId}/paper-details?user_id=${this.app.user.id}`);
            if (result.status === 'success') {
                this.renderPaperDetailsModal(result.data);
            }
        } catch (err) {
            console.error("Failed to load paper details:", err);
            alert("ไม่สามารถโหลดข้อมูลรายละเอียดได้");
        }
    }

    renderPaperDetailsModal(data) {
        // Remove existing modal if any
        const existingModal = document.querySelector('#paper-details-modal');
        if (existingModal) {
            existingModal.remove();
        }

        const modal = document.createElement('div');
        modal.id = 'paper-details-modal';
        modal.className = 'fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4';
        modal.onclick = (e) => {
            if (e.target === modal) {
                modal.remove();
            }
        };

        const paper = data.metadata;
        const experimental = data.experimental;
        const content = data.content;
        const references = data.references;

        modal.innerHTML = `
            <div class="bg-white rounded-2xl shadow-2xl max-w-6xl w-full max-h-[90vh] overflow-hidden flex flex-col">
                
                <div class="flex items-center justify-between p-6 border-b bg-gradient-to-r from-indigo-50 to-purple-50">
                    <div class="flex items-center gap-3">
                        <i data-lucide="book-open" class="w-6 h-6 text-indigo-600"></i>
                        <h2 class="text-xl font-bold font-outfit text-slate-800">${paper.title || data.source.filename || 'Untitled'}</h2>
                    </div>
                    <button onclick="this.closest('#paper-details-modal').remove()" class="p-2 hover:bg-white/80 rounded-lg transition-all">
                        <i data-lucide="x" class="w-5 h-5 text-slate-600"></i>
                    </button>
                </div>

                
                <div class="flex border-b bg-slate-50">
                    <button class="tab-btn flex-1 py-3 px-4 text-sm font-bold text-indigo-600 border-b-2 border-indigo-600 bg-white" data-tab="metadata">
                        <i data-lucide="info" class="w-4 h-4 inline mr-2"></i>Metadata
                    </button>
                    <button class="tab-btn flex-1 py-3 px-4 text-sm font-bold text-slate-500 hover:text-slate-700" data-tab="abstract">
                        <i data-lucide="file-text" class="w-4 h-4 inline mr-2"></i>บทคัดย่อ
                    </button>
                    <button class="tab-btn flex-1 py-3 px-4 text-sm font-bold text-slate-500 hover:text-slate-700" data-tab="content">
                        <i data-lucide="file" class="w-4 h-4 inline mr-2"></i>เนื้อหา
                    </button>
                    <button class="tab-btn flex-1 py-3 px-4 text-sm font-bold text-slate-500 hover:text-slate-700" data-tab="references">
                        <i data-lucide="bookmark" class="w-4 h-4 inline mr-2"></i>บรรณานุกรม
                    </button>
                </div>

                
                <div class="flex-1 overflow-y-auto">
                    
                    <div class="tab-content p-6" data-tab="metadata">
                        <div class="grid grid-cols-2 gap-6">
                            <div class="space-y-4">
                                <div>
                                    <h3 class="text-sm font-bold text-slate-400 uppercase tracking-wider mb-2">ข้อมูลพื้นฐาน</h3>
                                    <div class="space-y-2">
                                        <div class="flex justify-between py-2 border-b">
                                            <span class="text-sm text-slate-600">หัวข้อ:</span>
                                            <span class="text-sm font-semibold text-slate-800">${paper.title || 'ไม่ระบุ'}</span>
                                        </div>
                                        <div class="flex justify-between py-2 border-b">
                                            <span class="text-sm text-slate-600">ผู้แต่ง:</span>
                                            <span class="text-sm font-semibold text-slate-800">${Array.isArray(paper.authors) ? paper.authors.join(', ') : (paper.authors || 'ไม่ระบุ')}</span>
                                        </div>
                                        <div class="flex justify-between py-2 border-b">
                                            <span class="text-sm text-slate-600">ปีที่ตีพิมพ์:</span>
                                            <span class="text-sm font-semibold text-slate-800">${paper.publication_year || 'ไม่ระบุ'}</span>
                                        </div>
                                        <div class="flex justify-between py-2 border-b">
                                            <span class="text-sm text-slate-600">วารสาร:</span>
                                            <span class="text-sm font-semibold text-slate-800">${paper.journal || 'ไม่ระบุ'}</span>
                                        </div>
                                    </div>
                                </div>
                            </div>
                            <div class="space-y-4">
                                <div>
                                    <h3 class="text-sm font-bold text-slate-400 uppercase tracking-wider mb-2">ข้อมูลเพิ่มเติม</h3>
                                    <div class="space-y-2">
                                        <div class="flex justify-between py-2 border-b">
                                            <span class="text-sm text-slate-600">DOI:</span>
                                            <span class="text-sm font-semibold text-slate-800">${paper.doi || 'ไม่ระบุ'}</span>
                                        </div>
                                        <div class="flex justify-between py-2 border-b">
                                            <span class="text-sm text-slate-600">ประเภท:</span>
                                            <span class="text-sm font-semibold text-slate-800">${paper.paper_type || 'ไม่ระบุ'}</span>
                                        </div>
                                        <div class="flex justify-between py-2 border-b">
                                            <span class="text-sm text-slate-600">คะแนนคุณภาพ:</span>
                                            <span class="text-sm font-semibold text-slate-800">${paper.quality_score || 'ไม่ระบุ'}</span>
                                        </div>
                                        <div class="py-2">
                                            <span class="text-sm text-slate-600">คำสำคัญ:</span>
                                            <div class="mt-1 flex flex-wrap gap-1">
                                                ${Array.isArray(paper.keywords) ? paper.keywords.map(keyword => 
                                                    `<span class="px-2 py-1 bg-indigo-100 text-indigo-700 text-xs rounded-full">${keyword}</span>`
                                                ).join('') : '<span class="text-sm text-slate-500">ไม่ระบุ</span>'}
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                        ${experimental ? `
                        <div class="mt-6 p-4 bg-purple-50 rounded-xl">
                            <h3 class="text-sm font-bold text-purple-600 uppercase tracking-wider mb-3">ข้อมูลการทดลอง</h3>
                            <div class="grid grid-cols-3 gap-4">
                                <div>
                                    <span class="text-xs text-purple-600">ประเภทการทดลอง:</span>
                                    <p class="text-sm font-semibold text-slate-800">${experimental.experiment_type || 'ไม่ระบุ'}</p>
                                </div>
                                <div>
                                    <span class="text-xs text-purple-600">ขนาดกลุ่มตัวอย่าง:</span>
                                    <p class="text-sm font-semibold text-slate-800">${experimental.sample_size || 'ไม่ระบุ'}</p>
                                </div>
                                <div>
                                    <span class="text-xs text-purple-600">ระดับความเชื่อมั่น:</span>
                                    <p class="text-sm font-semibold text-slate-800">${experimental.confidence_level || 'ไม่ระบุ'}</p>
                                </div>
                            </div>
                        </div>
                        ` : ''}
                    </div>

                    
                    <div class="tab-content hidden p-6" data-tab="abstract">
                        <div class="max-w-4xl mx-auto">
                            <h3 class="text-lg font-bold text-slate-800 mb-4">บทคัดย่อ</h3>
                            <div class="p-6 bg-slate-50 rounded-xl">
                                <p class="text-slate-700 leading-relaxed whitespace-pre-wrap">${paper.abstract || 'ไม่มีบทคัดย่อ'}</p>
                            </div>
                            ${paper.methodology ? `
                            <div class="mt-6">
                                <h4 class="text-md font-bold text-slate-800 mb-3">วิธีการวิจัย</h4>
                                <div class="p-4 bg-blue-50 rounded-xl">
                                    <p class="text-slate-700 leading-relaxed whitespace-pre-wrap">${paper.methodology}</p>
                                </div>
                            </div>
                            ` : ''}
                            ${paper.findings ? `
                            <div class="mt-6">
                                <h4 class="text-md font-bold text-slate-800 mb-3">ผลการวิจัย</h4>
                                <div class="p-4 bg-green-50 rounded-xl">
                                    <p class="text-slate-700 leading-relaxed whitespace-pre-wrap">${paper.findings}</p>
                                </div>
                            </div>
                            ` : ''}
                        </div>
                    </div>

                    
                    <div class="tab-content hidden p-6" data-tab="content">
                        <div class="max-w-4xl mx-auto">
                            <div class="flex items-center justify-between mb-4">
                                <h3 class="text-lg font-bold text-slate-800">เนื้อหาทั้งหมด</h3>
                                <span class="text-sm text-slate-500">${content.chunks_count} ส่วนย่อย</span>
                            </div>
                            <div class="p-6 bg-white border rounded-xl max-h-96 overflow-y-auto">
                                <pre class="text-sm text-slate-700 leading-relaxed whitespace-pre-wrap font-sans">${content.full_text || 'ไม่มีเนื้อหา'}</pre>
                            </div>
                        </div>
                    </div>

                    
                    <div class="tab-content hidden p-6" data-tab="references">
                        <div class="max-w-4xl mx-auto">
                            <div class="flex items-center justify-between mb-4">
                                <h3 class="text-lg font-bold text-slate-800">บรรณานุกรมและเอนทิตี</h3>
                                <div class="flex gap-4 text-sm text-slate-500">
                                    <span>บรรณานุกรม: ${references.bibliography_count} รายการ</span>
                                    <span>เอนทิตี: ${references.entities_count} รายการ</span>
                                </div>
                            </div>
                            
                            
                            ${references.bibliography && references.bibliography.length > 0 ? `
                            <div class="mb-8">
                                <h4 class="text-md font-semibold text-slate-700 mb-4 flex items-center gap-2">
                                    <i data-lucide="book-open" class="w-4 h-4"></i>
                                    บรรณานุกรมท้ายเล่ม
                                </h4>
                                <div class="space-y-3">
                                    ${references.bibliography.map(bib => `
                                    <div class="p-4 bg-amber-50 border border-amber-200 rounded-lg">
                                        <div class="text-sm text-slate-700 leading-relaxed">${bib.raw_text || 'ไม่มีข้อความ'}</div>
                                        ${bib.parsed_metadata && Object.keys(bib.parsed_metadata).length > 0 ? `
                                        <div class="mt-2 flex flex-wrap gap-2">
                                            ${Object.entries(bib.parsed_metadata).map(([key, value]) => 
                                                `<span class="px-2 py-1 bg-amber-100 text-amber-700 text-xs rounded">${key}: ${value}</span>`
                                            ).join('')}
                                        </div>
                                        ` : ''}
                                    </div>
                                    `).join('')}
                                </div>
                            </div>
                            ` : ''}
                            
                            
                            ${references.entities && references.entities.length > 0 ? `
                            <div>
                                <h4 class="text-md font-semibold text-slate-700 mb-4 flex items-center gap-2">
                                    <i data-lucide="tag" class="w-4 h-4"></i>
                                    เอนทิตีที่สกัดได้
                                </h4>
                                <div class="grid grid-cols-2 gap-4">
                                    ${references.entities.map(entity => `
                                    <div class="p-4 bg-slate-50 rounded-lg border">
                                        <div class="flex items-center gap-2 mb-2">
                                            <i data-lucide="tag" class="w-4 h-4 text-indigo-500"></i>
                                            <span class="font-semibold text-slate-800">${entity.entity_name}</span>
                                        </div>
                                        <span class="px-2 py-1 bg-indigo-100 text-indigo-700 text-xs rounded-full">${entity.entity_type}</span>
                                    </div>
                                    `).join('')}
                                </div>
                            </div>
                            ` : ''}
                            
                            ${references.bibliography.length === 0 && references.entities.length === 0 ? 
                                '<p class="text-center text-slate-500 py-8">ไม่มีข้อมูลบรรณานุกรมและเอนทิตี</p>' : ''}
                        </div>
                    </div>
                </div>
            </div>
        `;

        document.body.appendChild(modal);

        // Initialize tab switching
        const tabButtons = modal.querySelectorAll('.tab-btn');
        const tabContents = modal.querySelectorAll('.tab-content');

        tabButtons.forEach(btn => {
            btn.onclick = () => {
                const targetTab = btn.dataset.tab;
                
                // Update button states
                tabButtons.forEach(b => {
                    b.classList.remove('text-indigo-600', 'border-b-2', 'border-indigo-600', 'bg-white');
                    b.classList.add('text-slate-500');
                });
                btn.classList.remove('text-slate-500');
                btn.classList.add('text-indigo-600', 'border-b-2', 'border-indigo-600', 'bg-white');
                
                // Update content visibility
                tabContents.forEach(content => {
                    if (content.dataset.tab === targetTab) {
                        content.classList.remove('hidden');
                    } else {
                        content.classList.add('hidden');
                    }
                });
            };
        });

        // Initialize icons
        if (window.initIcons) window.initIcons();
    }
}


