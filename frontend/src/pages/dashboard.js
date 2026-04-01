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
        
        if (this.isLoading) {
            container.innerHTML = `
                <div class="flex-1 flex items-center justify-center">
                    <div class="text-center">
                        <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600 mx-auto mb-4"></div>
                        <p class="text-gray-600">กำลังโหลดแดชบอร์ด...</p>
                    </div>
                </div>
            `;
            return container;
        }

        if (!this.dashboardData) {
            await this.loadDashboardData();
        }

        const stats = this.dashboardData.stats || {
            totalProjects: 0,
            totalPapers: 0,
            totalChats: 0,
            activeTasks: 0
        };

        const projects = this.dashboardData.projects || [];

        container.innerHTML = `
            <div class="p-6 h-full overflow-y-auto">
                <div class="mb-6">
                    <h1 class="text-2xl font-bold text-gray-900">แผงควบคุม (Dashboard)</h1>
                    <p class="text-gray-600">ภาพรวมโครงการวิจัยและกิจกรรมของคุณ</p>
                </div>

                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                    <div class="bg-white rounded-lg shadow-sm p-6 border border-slate-100">
                        <div class="flex items-center">
                            <div class="flex-shrink-0">
                                <div class="w-10 h-10 bg-indigo-50 rounded-lg flex items-center justify-center">
                                    <i data-lucide="folder" class="w-5 h-5 text-indigo-600"></i>
                                </div>
                            </div>
                            <div class="ml-4">
                                <p class="text-sm font-medium text-gray-500">โปรเจกต์ทั้งหมด</p>
                                <p class="text-2xl font-bold text-gray-900">${stats.totalProjects}</p>
                            </div>
                        </div>
                    </div>

                    <div class="bg-white rounded-lg shadow-sm p-6 border border-slate-100">
                        <div class="flex items-center">
                            <div class="flex-shrink-0">
                                <div class="w-10 h-10 bg-green-50 rounded-lg flex items-center justify-center">
                                    <i data-lucide="file-text" class="w-5 h-5 text-green-600"></i>
                                </div>
                            </div>
                            <div class="ml-4">
                                <p class="text-sm font-medium text-gray-500">เอกสารทั้งหมด</p>
                                <p class="text-2xl font-bold text-gray-900">${stats.totalPapers}</p>
                            </div>
                        </div>
                    </div>

                    <div class="bg-white rounded-lg shadow-sm p-6 border border-slate-100">
                        <div class="flex items-center">
                            <div class="flex-shrink-0">
                                <div class="w-10 h-10 bg-yellow-50 rounded-lg flex items-center justify-center">
                                    <i data-lucide="message-circle" class="w-5 h-5 text-yellow-600"></i>
                                </div>
                            </div>
                            <div class="ml-4">
                                <p class="text-sm font-medium text-gray-500">เซสชันการแชท</p>
                                <p class="text-2xl font-bold text-gray-900">${stats.totalChats}</p>
                            </div>
                        </div>
                    </div>

                    <div class="bg-white rounded-lg shadow-sm p-6 border border-slate-100">
                        <div class="flex items-center">
                            <div class="flex-shrink-0">
                                <div class="w-10 h-10 bg-purple-50 rounded-lg flex items-center justify-center">
                                    <i data-lucide="activity" class="w-5 h-5 text-purple-600"></i>
                                </div>
                            </div>
                            <div class="ml-4">
                                <p class="text-sm font-medium text-gray-500">งานที่กำลังทำ</p>
                                <p class="text-2xl font-bold text-gray-900">${stats.activeTasks}</p>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
                    <div class="lg:col-span-2">
                        <div class="bg-white rounded-xl shadow-sm border border-slate-100 overflow-hidden">
                            <div class="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
                                <h2 class="text-lg font-bold text-gray-900">โปรเจกต์ของคุณ</h2>
                                <button onclick="window.app.navigate('manage')" class="text-indigo-600 hover:text-indigo-800 text-sm font-semibold flex items-center gap-1">
                                    <i data-lucide="plus" class="w-4 h-4"></i> สร้างโปรเจกต์ใหม่
                                </button>
                            </div>
                            <div class="p-0">
                                <div class="divide-y divide-slate-50" id="project-list">
                                    ${projects.length === 0 ? `
                                        <div class="p-12 text-center text-gray-500">
                                            <i data-lucide="folder-open" class="w-12 h-12 mx-auto mb-4 opacity-20"></i>
                                            <p>ไม่พบโปรเจกต์ สร้างโปรเจกต์แรกของคุณเพื่อเริ่มต้น!</p>
                                        </div>
                                    ` : projects.map(project => `
                                        <div class="px-6 py-4 hover:bg-slate-50 transition-colors flex items-center justify-between">
                                            <div class="flex items-center gap-4">
                                                <div class="w-10 h-10 bg-slate-100 rounded-lg flex items-center justify-center text-slate-500">
                                                    <i data-lucide="folder" class="w-5 h-5"></i>
                                                </div>
                                                <div>
                                                    <h3 class="font-semibold text-gray-900">${project.project_name}</h3>
                                                    <p class="text-xs text-gray-500">${project.document_count || 0} ไฟล์ • สร้างเมื่อ ${new Date(project.created_at).toLocaleDateString('th-TH')}</p>
                                                </div>
                                            </div>
                                            <button onclick="window.app.setSelectedProject(${project.id}); window.app.navigate('research')" class="px-4 py-2 bg-indigo-50 text-indigo-600 rounded-lg hover:bg-indigo-100 transition-colors text-sm font-semibold flex items-center gap-2">
                                                ไปที่การวิจัย <i data-lucide="arrow-right" class="w-4 h-4"></i>
                                            </button>
                                        </div>
                                    `).join('')}
                                </div>
                            </div>
                        </div>
                    </div>

                    <div class="lg:col-span-1 space-y-8">
                        <div class="bg-white rounded-xl shadow-sm border border-slate-100 overflow-hidden">
                            <div class="px-6 py-4 border-b border-slate-100">
                                <h2 class="text-lg font-bold text-gray-900">ทางลัด (Quick Actions)</h2>
                            </div>
                            <div class="p-6">
                                <div class="grid grid-cols-1 gap-3">
                                    <button onclick="window.app.navigate('manage')" class="flex items-center gap-3 px-4 py-3 bg-white border border-slate-200 text-slate-700 rounded-xl hover:border-indigo-500 hover:text-indigo-600 transition-all text-sm font-medium group">
                                        <div class="w-8 h-8 bg-indigo-50 text-indigo-600 rounded-lg flex items-center justify-center group-hover:bg-indigo-600 group-hover:text-white transition-colors">
                                            <i data-lucide="plus" class="w-4 h-4"></i>
                                        </div>
                                        สร้างโปรเจกต์ใหม่
                                    </button>
                                    <button onclick="window.app.navigate('research')" class="flex items-center gap-3 px-4 py-3 bg-white border border-slate-200 text-slate-700 rounded-xl hover:border-green-500 hover:text-green-600 transition-all text-sm font-medium group">
                                        <div class="w-8 h-8 bg-green-50 text-green-600 rounded-lg flex items-center justify-center group-hover:bg-green-600 group-hover:text-white transition-colors">
                                            <i data-lucide="search" class="w-4 h-4"></i>
                                        </div>
                                        เริ่มการวิจัย AI
                                    </button>
                                    <button onclick="window.app.navigate('research')" class="flex items-center gap-3 px-4 py-3 bg-white border border-slate-200 text-slate-700 rounded-xl hover:border-blue-500 hover:text-blue-600 transition-all text-sm font-medium group">
                                        <div class="w-8 h-8 bg-blue-50 text-blue-600 rounded-lg flex items-center justify-center group-hover:bg-blue-600 group-hover:text-white transition-colors">
                                            <i data-lucide="file-text" class="w-4 h-4"></i>
                                        </div>
                                        ดูเอกสารทั้งหมด
                                    </button>
                                    <button onclick="window.app.navigate('admin')" class="flex items-center gap-3 px-4 py-3 bg-white border border-slate-200 text-slate-700 rounded-xl hover:border-purple-500 hover:text-purple-600 transition-all text-sm font-medium group">
                                        <div class="w-8 h-8 bg-purple-50 text-purple-600 rounded-lg flex items-center justify-center group-hover:bg-purple-600 group-hover:text-white transition-colors">
                                            <i data-lucide="settings" class="w-4 h-4"></i>
                                        </div>
                                        ตั้งค่าผู้ดูแลระบบ
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;

        if (window.initIcons) {
            setTimeout(() => window.initIcons(), 100);
        }

        return container;
    }

    async loadDashboardData() {
        this.isLoading = true;
        try {
            const userId = this.app.user?.id || 1;
            const projectsResult = await API.get(`/projects?user_id=${userId}`);
            
            // For now, calculating stats from the project list
            const projects = projectsResult.data || [];
            const totalProjects = projects.length;
            const totalPapers = projects.reduce((sum, p) => sum + (p.document_count || 0), 0);
            
            this.dashboardData = {
                projects: projects,
                stats: {
                    totalProjects: totalProjects,
                    totalPapers: totalPapers,
                    totalChats: 0, // Need API for this
                    activeTasks: 0  // Need API for this
                }
            };
        } catch (error) {
            console.error('Failed to load dashboard data:', error);
            this.dashboardData = { projects: [], stats: { totalProjects: 0, totalPapers: 0, totalChats: 0, activeTasks: 0 } };
        } finally {
            this.isLoading = false;
        }
    }
}
