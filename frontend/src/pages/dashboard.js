import { API } from '../core/api.js';

export class DashboardPage {
    constructor(app) {
        this.app = app;
        this.dashboardData = null;
        this.selectedProjects = [];
        this.isLoading = false;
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
                        <i data-lucide="bar-chart-3" class="w-6 h-6 text-indigo-600"></i>
                        <span class="font-outfit font-bold text-xl tracking-tight">Dashboard</span>
                    </div>
                </div>
                <div class="flex items-center gap-4">
                    <div class="text-right">
                        <p class="text-xs text-slate-400">เข้าใช้งานในชื่อ</p>
                        <p class="text-sm font-bold">${this.app.user.full_name || this.app.user.username}</p>
                    </div>
                    <button onclick="window.app.logout()" class="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-all">
                        <i data-lucide="log-out" class="w-5 h-5"></i>
                    </button>
                </div>
            </header>

            <div class="flex-1 overflow-y-auto p-8">
                <!-- Project Filter -->
                <div class="mb-8">
                    <h3 class="text-lg font-bold text-slate-800 mb-4">เลือกโปรเจคที่ต้องการดู</h3>
                    <div id="project-filters" class="flex flex-wrap gap-2">
                        <!-- Project filters will be loaded here -->
                    </div>
                </div>

                <!-- Dashboard Content -->
                <div id="dashboard-content" class="space-y-8">
                    <!-- Loading State -->
                    <div class="text-center py-12">
                        <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600 mx-auto mb-4"></div>
                        <p class="text-slate-500">กำลังโหลดข้อมูล...</p>
                    </div>
                </div>
            </div>
        `;

        this.initEventListeners(container);
        this.loadProjects(container);
        this.loadDashboardData(container);
        
        if (window.initIcons) window.initIcons();
        return container;
    }

    initEventListeners(container) {
        container.querySelector('#back-btn').onclick = () => {
            this.app.navigate('plugins');
        };
    }

    async loadProjects(container) {
        try {
            const response = await API.get('/projects/tree?user_id=1');
            const projects = response.data || [];
            
            const filtersContainer = container.querySelector('#project-filters');
            
            if (projects.length === 0) {
                filtersContainer.innerHTML = `
                    <div class="text-slate-500">
                        <i data-lucide="info" class="w-4 h-4 inline mr-2"></i>
                        ไม่พบโปรเจค กรุณาสร้างโปรเจคก่อน
                    </div>
                `;
                return;
            }

            // Select all projects by default
            this.selectedProjects = projects.map(p => p.id);
            
            filtersContainer.innerHTML = `
                <button class="project-filter px-4 py-2 rounded-lg border-2 border-indigo-500 bg-indigo-500 text-white font-medium transition-all" data-project-id="all">
                    ทุกโปรเจค (${projects.length})
                </button>
                ${projects.map(project => `
                    <button class="project-filter px-4 py-2 rounded-lg border border-slate-200 hover:border-indigo-500 transition-all" data-project-id="${project.id}">
                        ${project.project_name}
                    </button>
                `).join('')}
            `;

            // Add event listeners
            filtersContainer.querySelectorAll('.project-filter').forEach(btn => {
                btn.onclick = () => this.toggleProject(btn, projects);
            });

            if (window.initIcons) window.initIcons();
            
        } catch (error) {
            console.error('Error loading projects:', error);
            container.querySelector('#project-filters').innerHTML = `
                <div class="text-red-500">
                    <i data-lucide="alert-circle" class="w-4 h-4 inline mr-2"></i>
                    โหลดข้อมูลโปรเจคไม่สำเร็จ
                </div>
            `;
        }
    }

    toggleProject(button, projects) {
        const projectId = button.dataset.projectId;
        
        if (projectId === 'all') {
            // Toggle all projects
            const allButtons = button.parentElement.querySelectorAll('.project-filter');
            const isAllSelected = this.selectedProjects.length === projects.length;
            
            if (isAllSelected) {
                this.selectedProjects = [];
                allButtons.forEach(btn => {
                    if (btn.dataset.projectId !== 'all') {
                        btn.classList.remove('border-indigo-500', 'bg-indigo-500', 'text-white');
                        btn.classList.add('border-slate-200');
                    }
                });
                button.classList.remove('border-indigo-500', 'bg-indigo-500', 'text-white');
                button.classList.add('border-slate-200');
            } else {
                this.selectedProjects = projects.map(p => p.id);
                allButtons.forEach(btn => {
                    btn.classList.remove('border-slate-200');
                    btn.classList.add('border-indigo-500', 'bg-indigo-500', 'text-white');
                });
            }
        } else {
            // Toggle individual project
            const index = this.selectedProjects.indexOf(parseInt(projectId));
            
            if (index > -1) {
                this.selectedProjects.splice(index, 1);
                button.classList.remove('border-indigo-500', 'bg-indigo-500', 'text-white');
                button.classList.add('border-slate-200');
            } else {
                this.selectedProjects.push(parseInt(projectId));
                button.classList.remove('border-slate-200');
                button.classList.add('border-indigo-500', 'bg-indigo-500', 'text-white');
            }
            
            // Update "All" button state
            const allButton = button.parentElement.querySelector('[data-project-id="all"]');
            if (this.selectedProjects.length === projects.length) {
                allButton.classList.remove('border-slate-200');
                allButton.classList.add('border-indigo-500', 'bg-indigo-500', 'text-white');
            } else {
                allButton.classList.remove('border-indigo-500', 'bg-indigo-500', 'text-white');
                allButton.classList.add('border-slate-200');
            }
        }
        
        // Reload dashboard data with new selection
        this.loadDashboardData(button.closest('.flex-1'));
    }

    async loadDashboardData(container) {
        if (this.selectedProjects.length === 0) {
            container.querySelector('#dashboard-content').innerHTML = `
                <div class="text-center py-12">
                    <i data-lucide="bar-chart-3" class="w-16 h-16 text-slate-300 mx-auto mb-4"></i>
                    <h3 class="text-xl font-bold text-slate-600 mb-2">ไม่ได้เลือกโปรเจค</h3>
                    <p class="text-slate-500">กรุณาเลือกโปรเจคที่ต้องการดูข้อมูล</p>
                </div>
            `;
            if (window.initIcons) window.initIcons();
            return;
        }

        const contentContainer = container.querySelector('#dashboard-content');
        contentContainer.innerHTML = `
            <div class="text-center py-12">
                <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600 mx-auto mb-4"></div>
                <p class="text-slate-500">กำลังโหลดข้อมูล...</p>
            </div>
        `;

        try {
            const response = await API.get(`/metrics?project_id=${this.selectedProjects.join('&project_id=')}&user_id=1`);
            this.dashboardData = response.data;
            this.renderDashboard(contentContainer);
        } catch (error) {
            console.error('Error loading dashboard data:', error);
            contentContainer.innerHTML = `
                <div class="text-center py-12">
                    <i data-lucide="alert-circle" class="w-16 h-16 text-red-300 mx-auto mb-4"></i>
                    <h3 class="text-xl font-bold text-red-600 mb-2">โหลดข้อมูลไม่สำเร็จ</h3>
                    <p class="text-slate-500">กรุณาลองใหม่อีกครั้ง</p>
                </div>
            `;
            if (window.initIcons) window.initIcons();
        }
    }

    renderDashboard(container) {
        const data = this.dashboardData;
        
        container.innerHTML = `
            <!-- Stats Cards -->
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                <div class="bg-white p-6 rounded-2xl border border-slate-200 shadow-lg">
                    <div class="flex items-center justify-between mb-4">
                        <div class="w-12 h-12 bg-blue-50 text-blue-600 rounded-xl flex items-center justify-center">
                            <i data-lucide="file-text" class="w-6 h-6"></i>
                        </div>
                        <span class="text-2xl font-bold text-slate-800">${data.sources_by_status.reduce((sum, s) => sum + s.count, 0)}</span>
                    </div>
                    <h3 class="text-sm font-medium text-slate-600">เอกสารทั้งหมด</h3>
                </div>

                <div class="bg-white p-6 rounded-2xl border border-slate-200 shadow-lg">
                    <div class="flex items-center justify-between mb-4">
                        <div class="w-12 h-12 bg-green-50 text-green-600 rounded-xl flex items-center justify-center">
                            <i data-lucide="check-circle" class="w-6 h-6"></i>
                        </div>
                        <span class="text-2xl font-bold text-slate-800">${data.sources_by_status.find(s => s.status === 'completed')?.count || 0}</span>
                    </div>
                    <h3 class="text-sm font-medium text-slate-600">ดำเนินการเสร็จ</h3>
                </div>

                <div class="bg-white p-6 rounded-2xl border border-slate-200 shadow-lg">
                    <div class="flex items-center justify-between mb-4">
                        <div class="w-12 h-12 bg-indigo-50 text-indigo-600 rounded-xl flex items-center justify-center">
                            <i data-lucide="network" class="w-6 h-6"></i>
                        </div>
                        <span class="text-2xl font-bold text-slate-800">${data.entities_by_category.reduce((sum, e) => sum + e.count, 0)}</span>
                    </div>
                    <h3 class="text-sm font-medium text-slate-600">Entities</h3>
                </div>

                <div class="bg-white p-6 rounded-2xl border border-slate-200 shadow-lg">
                    <div class="flex items-center justify-between mb-4">
                        <div class="w-12 h-12 bg-purple-50 text-purple-600 rounded-xl flex items-center justify-center">
                            <i data-lucide="git-branch" class="w-6 h-6"></i>
                        </div>
                        <span class="text-2xl font-bold text-slate-800">${data.top_relations.reduce((sum, r) => sum + r.count, 0)}</span>
                    </div>
                    <h3 class="text-sm font-medium text-slate-600">Relations</h3>
                </div>
            </div>

            <!-- Progress Section -->
            <div class="bg-white p-6 rounded-2xl border border-slate-200 shadow-lg mb-8">
                <h3 class="text-lg font-bold text-slate-800 mb-4">ความคืบหน้าการประมวลผล</h3>
                <div class="space-y-4">
                    <div>
                        <div class="flex justify-between text-sm mb-2">
                            <span class="text-slate-600">Chunks ที่ประมวลผล</span>
                            <span class="font-medium">${data.chunks_progress.processed} / ${data.chunks_progress.total}</span>
                        </div>
                        <div class="w-full bg-slate-200 rounded-full h-3">
                            <div class="bg-indigo-600 h-3 rounded-full transition-all duration-500" style="width: ${data.chunks_progress.total > 0 ? (data.chunks_progress.processed / data.chunks_progress.total * 100) : 0}%"></div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Recent Files -->
            <div class="bg-white p-6 rounded-2xl border border-slate-200 shadow-lg">
                <h3 class="text-lg font-bold text-slate-800 mb-4">ไฟล์ล่าสุด</h3>
                <div class="space-y-3">
                    ${data.pipeline_sources.length > 0 ? data.pipeline_sources.map(source => `
                        <div class="flex items-center justify-between p-4 bg-slate-50 rounded-xl">
                            <div class="flex items-center gap-3">
                                <div class="w-10 h-10 bg-indigo-50 text-indigo-600 rounded-lg flex items-center justify-center">
                                    <i data-lucide="file-text" class="w-5 h-5"></i>
                                </div>
                                <div>
                                    <h4 class="font-medium text-slate-800">${source.filename}</h4>
                                    <p class="text-sm text-slate-500">${source.processed_chunks} / ${source.total_chunks} chunks</p>
                                </div>
                            </div>
                            <span class="px-3 py-1 rounded-full text-xs font-medium ${
                                source.status === 'completed' ? 'bg-green-50 text-green-700' :
                                source.status === 'processing' ? 'bg-blue-50 text-blue-700' :
                                'bg-slate-50 text-slate-700'
                            }">
                                ${source.status}
                            </span>
                        </div>
                    `).join('') : `
                        <div class="text-center py-8">
                            <i data-lucide="file-text" class="w-12 h-12 text-slate-300 mx-auto mb-3"></i>
                            <p class="text-slate-500">ยังไม่มีไฟล์ที่ประมวลผล</p>
                        </div>
                    `}
                </div>
            </div>
        `;

        if (window.initIcons) window.initIcons();
    }
}
