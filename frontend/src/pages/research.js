import { API } from '../core/api.js';
import { activateResearchPlugin } from '../plugins/research/index.js';

export class ResearchPage {
    constructor(app) {
        this.app = app;
    }

    async render() {
        console.log("ResearchPage: Rendering started...");
        const container = document.createElement('div');
        container.className = 'flex flex-col h-screen bg-gray-50 overflow-hidden';
        
        const username = this.app.user?.username || 'User';
        const userInitial = username[0].toUpperCase();

        container.innerHTML = `
            <!-- Standard App Header -->
            <header class="h-14 border-b flex items-center justify-between px-4 bg-white z-20 shrink-0">
                <div class="flex items-center gap-3">
                    <button id="back-to-plugins" class="p-2 hover:bg-slate-100 rounded-lg text-slate-400 transition-all">
                        <i data-lucide="chevron-left" class="w-5 h-5"></i>
                    </button>
                    <div class="h-6 w-[1px] bg-slate-200"></div>
                    <div class="flex items-center gap-2">
                        <i data-lucide="book-open" class="w-5 h-5 text-indigo-600"></i>
                        <div class="flex flex-col">
                            <span class="font-bold text-slate-700 leading-none">งานวิจัย (Intelligence Vault)</span>
                            <span id="current-project-name" class="text-[10px] text-slate-400 font-medium mt-1">กำลังโหลดโปรเจกต์...</span>
                        </div>
                    </div>
                </div>

                <div class="flex items-center gap-4">
                    <div class="text-right hidden sm:block">
                        <p class="text-xs text-slate-400">นักวิจัย</p>
                        <p class="text-sm font-bold">${this.app.user?.full_name || username}</p>
                    </div>
                    <div class="w-8 h-8 rounded-full bg-slate-200 flex items-center justify-center text-xs font-bold text-slate-500">
                        ${userInitial}
                    </div>
                </div>
            </header>

            <div class="flex-1 flex overflow-hidden relative">
                <div id="sidebar-wrapper" class="relative flex flex-row h-full transition-[width] duration-300 ease-in-out bg-white border-r" style="width: 320px; min-width: 64px; max-width: 600px;">
                    <div id="app-sidebar" class="flex-1 overflow-hidden"></div>
                    <div id="sidebar-resizer" class="w-1 hover:w-1.5 bg-slate-200 hover:bg-indigo-400 cursor-col-resize transition-all shrink-0 z-10"></div>
                    
                    <!-- Collapse Toggle Button (Floating) -->
                    <button id="sidebar-toggle" class="absolute -right-3 top-6 w-6 h-6 bg-white border border-slate-200 rounded-full flex items-center justify-center shadow-sm hover:bg-slate-50 z-20 transition-transform">
                        <i data-lucide="chevron-left" class="w-4 h-4 text-slate-500"></i>
                    </button>
                </div>

                <div class="flex-1 flex flex-col min-w-0 overflow-hidden">
                    <div id="research-tabs" class="bg-white"></div>
                    <div class="flex-1 flex overflow-hidden">
                        <div id="files-area" class="flex-1 p-6 overflow-y-auto">
                            <div class="max-w-4xl mx-auto">
                                <h1 class="text-2xl font-bold mb-6 text-slate-800">Research Files</h1>
                                <div class="bg-white rounded-xl shadow-sm border border-slate-200 p-8 text-center">
                                    <div class="w-16 h-16 bg-indigo-50 text-indigo-600 rounded-full flex items-center justify-center mx-auto mb-4">
                                        <i data-lucide="files" class="w-8 h-8"></i>
                                    </div>
                                    <h2 class="text-lg font-semibold text-slate-700 mb-2">Ready to Analyze</h2>
                                    <p class="text-slate-500 max-w-sm mx-auto">Select files from the sidebar to get started with cross-document research analysis.</p>
                                </div>
                            </div>
                        </div>
                        <div id="chat-container" class="flex-1 overflow-hidden" style="display: none;"></div>
                        <div id="insights-container" class="flex-1 overflow-y-auto" style="display: none;"></div>
                        <div id="bibliography-container" class="shrink-0 border-l bg-white overflow-y-auto" style="width: 300px; display: none;"></div>
                    </div>
                </div>
            </div>
        `;

        // Bind header events
        container.querySelector('#back-to-plugins').onclick = () => this.app.navigate('plugins');

        // Listen for project changes to update header
        window.addEventListener('projectChanged', (e) => {
            this.updateProjectHeader(e.detail.projectId);
        });

        setTimeout(async () => {
            console.log("ResearchPage: Activating plugin components...");
            await activateResearchPlugin();
            if (window.lucide) window.lucide.createIcons();
            
            // Auto-select first project if none selected
            if (!this.app.selectedProjectId) {
                console.log("ResearchPage: No project selected, fetching projects...");
                try {
                    const result = await API.get(`/projects?user_id=${this.app.user.id}`);
                    if (result.status === 'success' && result.data.length > 0) {
                        const firstProject = result.data[0];
                        console.log("ResearchPage: Auto-selecting first project:", firstProject);
                        this.app.setSelectedProject(firstProject.id);
                    } else {
                        console.log("ResearchPage: No projects found");
                        document.getElementById('current-project-name').textContent = 'ไม่พบโปรเจกต์';
                    }
                } catch (err) {
                    console.error("ResearchPage: Error fetching projects:", err);
                    document.getElementById('current-project-name').textContent = 'เกิดข้อผิดพลาด';
                }
            } else {
                // Initial header update if project already selected
                this.updateProjectHeader(this.app.selectedProjectId);
            }
        }, 100);

        return container;
    }

    async updateProjectHeader(projectId) {
        const nameElement = document.getElementById('current-project-name');
        if (!nameElement) return;

        if (!projectId) {
            nameElement.textContent = 'กรุณาเลือกโปรเจกต์';
            return;
        }

        try {
            // We can get project list and find the name, or just use tree
            const result = await API.get(`/projects?user_id=${this.app.user.id}`);
            if (result.status === 'success') {
                const project = result.data.find(p => p.id == projectId);
                if (project) {
                    nameElement.textContent = `โปรเจกต์: ${project.project_name}`;
                } else {
                    nameElement.textContent = 'ไม่พบข้อมูลโปรเจกต์';
                }
            }
        } catch (err) {
            console.error("Error updating project header:", err);
            nameElement.textContent = 'Error loading project';
        }
    }
}
