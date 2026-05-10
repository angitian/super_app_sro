import { API } from '../core/api.js';

export class AdminDashboardPage {
    constructor(app) {
        this.app = app;
        this.users = [];
        this.plugins = [];
        this.selectedUser = null;
        this.isEditing = false;
        this.currentTab = 'analytics';
        this.currentPage = 1;
        this.pageSize = 50;
    }

    async render() {
        if (this.app.user.role !== 'admin') {
            const container = document.createElement('div');
            container.className = "flex-1 flex items-center justify-center bg-slate-50";
            container.innerHTML = `
                <div class="text-center">
                    <i data-lucide="shield-alert" class="w-16 h-16 mx-auto text-rose-500 mb-4"></i>
                    <h2 class="text-xl font-semibold text-slate-700">Access Denied</h2>
                    <p class="text-slate-500 mt-2">Admin access required</p>
                </div>
            `;
            if (window.initIcons) window.initIcons();
            return container;
        }

        const container = document.createElement('div');
        container.className = "flex-1 flex flex-col bg-slate-50";

        container.innerHTML = `
            <!-- Admin Header -->
            <header class="h-16 border-b flex items-center justify-between px-6 bg-white">
                <div class="flex items-center gap-3">
                    <button onclick="window.app.navigate('plugins')" class="p-2 hover:bg-slate-100 rounded-lg text-slate-400 transition-all">
                        <i data-lucide="chevron-left" class="w-5 h-5"></i>
                    </button>
                    <div class="flex items-center gap-2">
                        <div class="w-8 h-8 bg-red-600 rounded-lg flex items-center justify-center text-white">
                            <i data-lucide="shield" class="w-5 h-5"></i>
                        </div>
                        <span class="font-outfit font-bold text-lg">Admin Dashboard</span>
                    </div>
                </div>
                <div class="flex items-center gap-4">
                    <div class="text-right">
                        <p class="text-xs text-slate-400">Logged in as</p>
                        <p class="text-sm font-bold text-red-600">${this.app.user.full_name || this.app.user.username}</p>
                    </div>
                    <button onclick="window.app.logout()" class="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-all">
                        <i data-lucide="log-out" class="w-5 h-5"></i>
                    </button>
                </div>
            </header>

            <!-- Admin Content -->
            <div class="flex-1 flex flex-col overflow-hidden">
                <!-- Tabs -->
                <div class="bg-white border-b px-6 flex-shrink-0">
                    <div class="flex gap-6">
                        <button data-tab="analytics" class="tab-btn px-4 py-3 text-sm font-medium border-b-2 border-indigo-600 text-indigo-600">SRO Analytics</button>
                        <button data-tab="users" class="tab-btn px-4 py-3 text-sm font-medium border-b-2 border-transparent text-slate-500 hover:text-slate-700">User Management</button>
                    </div>
                </div>

                <!-- Tab Content -->
                <div id="tab-content" class="flex-1 overflow-y-auto" style="max-height: calc(100vh - 128px)"></div>
            </div>
        `;

        // Tab handlers
        container.querySelectorAll('.tab-btn').forEach(btn => {
            btn.onclick = () => {
                this.currentTab = btn.dataset.tab;
                this.renderTabs(container);
                this.renderTabContent(container);
            };
        });

        this.renderTabs(container);
        this.renderTabContent(container);

        if (window.initIcons) window.initIcons();
        return container;
    }

    renderTabs(container) {
        container.querySelectorAll('.tab-btn').forEach(btn => {
            const isActive = btn.dataset.tab === this.currentTab;
            btn.className = isActive
                ? 'tab-btn px-4 py-3 text-sm font-medium border-b-2 border-indigo-600 text-indigo-600'
                : 'tab-btn px-4 py-3 text-sm font-medium border-b-2 border-transparent text-slate-500 hover:text-slate-700';
        });
    }

    renderTabContent(container) {
        const content = container.querySelector('#tab-content');
        content.innerHTML = '';

        if (this.currentTab === 'analytics') {
            this.renderAnalyticsTab(content);
        } else if (this.currentTab === 'users') {
            this.renderUsersTab(content);
        }
    }

    renderAnalyticsTab(container) {
        container.innerHTML = `
            <div class="p-6 overflow-y-auto">
                <!-- Overview Cards -->
                <div class="grid grid-cols-4 gap-4 mb-6">
                    <div class="bg-white rounded-xl p-4 shadow-sm border border-slate-200">
                        <div class="flex items-center justify-between mb-2">
                            <span class="text-slate-500 text-sm">Total SROs</span>
                            <i data-lucide="git-branch" class="w-5 h-5 text-indigo-500"></i>
                        </div>
                        <div id="stat-sros" class="text-2xl font-bold text-slate-800">-</div>
                    </div>
                    <div class="bg-white rounded-xl p-4 shadow-sm border border-slate-200">
                        <div class="flex items-center justify-between mb-2">
                            <span class="text-slate-500 text-sm">Papers</span>
                            <i data-lucide="file-text" class="w-5 h-5 text-emerald-500"></i>
                        </div>
                        <div id="stat-papers" class="text-2xl font-bold text-slate-800">-</div>
                    </div>
                    <div class="bg-white rounded-xl p-4 shadow-sm border border-slate-200">
                        <div class="flex items-center justify-between mb-2">
                            <span class="text-slate-500 text-sm">Experiments</span>
                            <i data-lucide="flask" class="w-5 h-5 text-amber-500"></i>
                        </div>
                        <div id="stat-experiments" class="text-2xl font-bold text-slate-800">-</div>
                    </div>
                    <div class="bg-white rounded-xl p-4 shadow-sm border border-slate-200">
                        <div class="flex items-center justify-between mb-2">
                            <span class="text-slate-500 text-sm">Avg Confidence</span>
                            <i data-lucide="bar-chart-2" class="w-5 h-5 text-rose-500"></i>
                        </div>
                        <div id="stat-confidence" class="text-2xl font-bold text-slate-800">-</div>
                    </div>
                </div>

                <!-- Charts Section -->
                <div class="grid grid-cols-2 gap-6 mb-6">
                    <div class="bg-white rounded-xl p-4 shadow-sm border border-slate-200">
                        <h3 class="font-semibold text-slate-700 mb-4">Confidence Score Distribution</h3>
                        <div id="confidence-chart" class="h-64"></div>
                    </div>
                    <div class="bg-white rounded-xl p-4 shadow-sm border border-slate-200">
                        <h3 class="font-semibold text-slate-700 mb-4">P-Value Distribution</h3>
                        <div id="pvalue-chart" class="h-64"></div>
                    </div>
                </div>

                <!-- Tables Section -->
                <div class="bg-white rounded-xl shadow-sm border border-slate-200">
                    <div class="border-b px-4">
                        <div class="flex gap-4">
                            <button data-table-tab="sros" class="table-tab-btn px-4 py-3 text-sm font-medium border-b-2 border-indigo-600 text-indigo-600">SROs</button>
                            <button data-table-tab="experiments" class="table-tab-btn px-4 py-3 text-sm font-medium border-b-2 border-transparent text-slate-500 hover:text-slate-700">Experiments</button>
                            <button data-table-tab="papers" class="table-tab-btn px-4 py-3 text-sm font-medium border-b-2 border-transparent text-slate-500 hover:text-slate-700">Papers</button>
                        </div>
                    </div>
                    <div class="p-4">
                        <div id="table-container"></div>
                        <div id="pagination" class="flex items-center justify-between mt-4 pt-4 border-t"></div>
                    </div>
                </div>
            </div>
        `;

        // Table tab handlers
        container.querySelectorAll('.table-tab-btn').forEach(btn => {
            btn.onclick = () => {
                this.currentTableTab = btn.dataset.tableTab;
                this.currentPage = 1;
                this.renderTableTabs(container);
                this.loadTableData(container);
            };
        });

        this.currentTableTab = 'sros';
        this.loadOverviewStats(container);
        this.loadCharts(container);
        this.loadTableData(container);
    }

    renderTableTabs(container) {
        container.querySelectorAll('.table-tab-btn').forEach(btn => {
            const isActive = btn.dataset.tableTab === this.currentTableTab;
            btn.className = isActive
                ? 'table-tab-btn px-4 py-3 text-sm font-medium border-b-2 border-indigo-600 text-indigo-600'
                : 'table-tab-btn px-4 py-3 text-sm font-medium border-b-2 border-transparent text-slate-500 hover:text-slate-700';
        });
    }

    async loadOverviewStats(container) {
        try {
            const res = await API.get(`/admin/stats/overview?user_id=${this.app.user.id}`);
            document.getElementById('stat-sros').textContent = res.total_sros.toLocaleString();
            document.getElementById('stat-papers').textContent = res.total_papers.toLocaleString();
            document.getElementById('stat-experiments').textContent = res.total_experiments.toLocaleString();
            document.getElementById('stat-confidence').textContent = res.avg_confidence.toFixed(3);
        } catch (err) {
            console.error('Failed to load overview stats:', err);
        }
    }

    async loadCharts(container) {
        try {
            const confRes = await API.get(`/admin/stats/confidence-distribution?user_id=${this.app.user.id}`);
            this.renderBarChart(container.querySelector('#confidence-chart'), confRes.distribution);

            const pvalRes = await API.get(`/admin/stats/p-value-distribution?user_id=${this.app.user.id}`);
            this.renderBarChart(container.querySelector('#pvalue-chart'), pvalRes.distribution);
        } catch (err) {
            console.error('Failed to load charts:', err);
        }
    }

    renderBarChart(container, data) {
        const maxCount = Math.max(...data.map(d => d.count), 1);
        const height = 200;
        const barWidth = 60;
        const gap = 20;

        let html = `<div class="flex items-end justify-center gap-4 h-full pb-8">`;
        data.forEach(d => {
            const barHeight = (d.count / maxCount) * (height - 40);
            html += `
                <div class="flex flex-col items-center">
                    <div class="text-xs text-slate-600 mb-1">${d.count}</div>
                    <div class="w-12 bg-indigo-500 rounded-t" style="height: ${barHeight}px"></div>
                    <div class="text-xs text-slate-500 mt-2">${d.label}</div>
                    <div class="text-xs text-slate-400">${d.percentage}%</div>
                </div>
            `;
        });
        html += `</div>`;
        container.innerHTML = html;
    }

    async loadTableData(container) {
        const tableContainer = container.querySelector('#table-container');
        tableContainer.innerHTML = '<div class="text-center text-slate-400 py-8">Loading...</div>';

        try {
            let data, total;
            if (this.currentTableTab === 'sros') {
                const res = await API.get(`/admin/stats/sros?user_id=${this.app.user.id}&page=${this.currentPage}&page_size=${this.pageSize}`);
                data = res.sros;
                total = res.total;
                this.renderSROTable(tableContainer, data);
            } else if (this.currentTableTab === 'experiments') {
                const res = await API.get(`/admin/stats/experiments?user_id=${this.app.user.id}&page=${this.currentPage}&page_size=${this.pageSize}`);
                data = res.experiments;
                total = res.total;
                this.renderExperimentTable(tableContainer, data);
            } else if (this.currentTableTab === 'papers') {
                const res = await API.get(`/admin/stats/papers?user_id=${this.app.user.id}&page=${this.currentPage}&page_size=${this.pageSize}`);
                data = res.papers;
                total = res.total;
                this.renderPaperTable(tableContainer, data);
            }
            this.renderPagination(container, total);
        } catch (err) {
            console.error('Failed to load table data:', err);
            tableContainer.innerHTML = '<div class="text-center text-rose-500 py-8">Failed to load data</div>';
        }
    }

    renderSROTable(container, data) {
        if (data.length === 0) {
            container.innerHTML = '<div class="text-center text-slate-400 py-8">No SROs found</div>';
            return;
        }
        let html = `<table class="w-full text-sm"><thead><tr class="border-b"><th class="text-left py-2 px-3 font-semibold text-slate-600">ID</th><th class="text-left py-2 px-3 font-semibold text-slate-600">Subject</th><th class="text-left py-2 px-3 font-semibold text-slate-600">Relation</th><th class="text-left py-2 px-3 font-semibold text-slate-600">Object</th><th class="text-left py-2 px-3 font-semibold text-slate-600">Confidence</th><th class="text-left py-2 px-3 font-semibold text-slate-600">Page</th></tr></thead><tbody>`;
        data.forEach(item => {
            html += `<tr class="border-b hover:bg-slate-50"><td class="py-2 px-3 text-slate-600">${item.id}</td><td class="py-2 px-3 text-slate-800">${this.escapeHtml(item.subject || '-')}</td><td class="py-2 px-3 text-slate-800">${this.escapeHtml(item.relation || '-')}</td><td class="py-2 px-3 text-slate-800">${this.escapeHtml(item.object || '-')}</td><td class="py-2 px-3"><span class="px-2 py-0.5 rounded text-xs font-medium ${item.confidence_score >= 0.8 ? 'bg-green-100 text-green-700' : item.confidence_score >= 0.5 ? 'bg-yellow-100 text-yellow-700' : 'bg-red-100 text-red-700'}">${item.confidence_score?.toFixed(3) || '-'}</span></td><td class="py-2 px-3 text-slate-600">${item.page_num || '-'}</td></tr>`;
        });
        html += '</tbody></table>';
        container.innerHTML = html;
    }

    renderExperimentTable(container, data) {
        if (data.length === 0) {
            container.innerHTML = '<div class="text-center text-slate-400 py-8">No experiments found</div>';
            return;
        }
        let html = `<table class="w-full text-sm"><thead><tr class="border-b"><th class="text-left py-2 px-3 font-semibold text-slate-600">ID</th><th class="text-left py-2 px-3 font-semibold text-slate-600">P-Value</th><th class="text-left py-2 px-3 font-semibold text-slate-600">Sample Size</th><th class="text-left py-2 px-3 font-semibold text-slate-600">Method</th></tr></thead><tbody>`;
        data.forEach(item => {
            html += `<tr class="border-b hover:bg-slate-50"><td class="py-2 px-3 text-slate-600">${item.id}</td><td class="py-2 px-3"><span class="px-2 py-0.5 rounded text-xs font-medium ${item.p_value < 0.01 ? 'bg-green-100 text-green-700' : item.p_value < 0.05 ? 'bg-yellow-100 text-yellow-700' : 'bg-red-100 text-red-700'}">${item.p_value?.toFixed(4) || '-'}</span></td><td class="py-2 px-3 text-slate-800">${item.sample_size || '-'}</td><td class="py-2 px-3 text-slate-600">${this.escapeHtml(item.statistical_method || '-')}</td></tr>`;
        });
        html += '</tbody></table>';
        container.innerHTML = html;
    }

    renderPaperTable(container, data) {
        if (data.length === 0) {
            container.innerHTML = '<div class="text-center text-slate-400 py-8">No papers found</div>';
            return;
        }
        let html = `<table class="w-full text-sm"><thead><tr class="border-b"><th class="text-left py-2 px-3 font-semibold text-slate-600">ID</th><th class="text-left py-2 px-3 font-semibold text-slate-600">Title</th><th class="text-left py-2 px-3 font-semibold text-slate-600">Journal</th><th class="text-left py-2 px-3 font-semibold text-slate-600">Year</th><th class="text-left py-2 px-3 font-semibold text-slate-600">Status</th></tr></thead><tbody>`;
        data.forEach(item => {
            html += `<tr class="border-b hover:bg-slate-50"><td class="py-2 px-3 text-slate-600">${item.id}</td><td class="py-2 px-3 text-slate-800 max-w-xs truncate" title="${this.escapeHtml(item.title || '')}">${this.escapeHtml(item.title || '-')}</td><td class="py-2 px-3 text-slate-600">${this.escapeHtml(item.journal_name || '-')}</td><td class="py-2 px-3 text-slate-600">${item.publication_year || '-'}</td><td class="py-2 px-3"><span class="px-2 py-0.5 rounded text-xs font-medium ${item.status === 'completed' ? 'bg-green-100 text-green-700' : item.status === 'processing' ? 'bg-yellow-100 text-yellow-700' : 'bg-slate-100 text-slate-700'}">${item.status}</span></td></tr>`;
        });
        html += '</tbody></table>';
        container.innerHTML = html;
    }

    renderPagination(container, total) {
        const totalPages = Math.ceil(total / this.pageSize);
        const pagination = container.querySelector('#pagination');
        console.log('renderPagination:', { total, totalPages, paginationFound: !!pagination });
        if (!pagination) {
            console.error('Pagination element not found in container');
            return;
        }
        if (totalPages <= 1) {
            pagination.innerHTML = '';
            return;
        }
        let html = `<div class="text-sm text-slate-500">Showing ${((this.currentPage - 1) * this.pageSize) + 1}-${Math.min(this.currentPage * this.pageSize, total)} of ${total}</div><div class="flex gap-2">`;
        html += `<button onclick="window.app.currentPage.prevPage()" ${this.currentPage === 1 ? 'disabled' : ''} class="px-3 py-1 text-sm border rounded hover:bg-slate-50 disabled:opacity-50">Previous</button>`;
        for (let i = 1; i <= totalPages; i++) {
            if (i === 1 || i === totalPages || (i >= this.currentPage - 1 && i <= this.currentPage + 1)) {
                html += `<button onclick="window.app.currentPage.goToPage(${i})" class="px-3 py-1 text-sm border rounded ${i === this.currentPage ? 'bg-indigo-600 text-white' : 'hover:bg-slate-50'}">${i}</button>`;
            } else if (i === this.currentPage - 2 || i === this.currentPage + 2) {
                html += `<span class="px-2">...</span>`;
            }
        }
        html += `<button onclick="window.app.currentPage.nextPage()" ${this.currentPage === totalPages ? 'disabled' : ''} class="px-3 py-1 text-sm border rounded hover:bg-slate-50 disabled:opacity-50">Next</button>`;
        html += '</div>';
        pagination.innerHTML = html;
    }

    prevPage() {
        if (this.currentPage > 1) {
            this.currentPage--;
            this.loadTableData(document.querySelector('#tab-content'));
        }
    }

    nextPage() {
        this.currentPage++;
        this.loadTableData(document.querySelector('#tab-content'));
    }

    goToPage(page) {
        this.currentPage = page;
        this.loadTableData(document.querySelector('#tab-content'));
    }

    renderUsersTab(container) {
        container.innerHTML = `
            <div class="p-6">
                <div class="flex items-center justify-between mb-6">
                    <div>
                        <h2 class="text-2xl font-bold text-slate-800">User Management</h2>
                        <p class="text-slate-500">Manage users and their plugin permissions</p>
                    </div>
                    <button id="add-user-btn" class="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition-all flex items-center gap-2">
                        <i data-lucide="plus" class="w-4 h-4"></i>
                        <span>Add User</span>
                    </button>
                </div>
                <div class="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
                    <div class="overflow-x-auto">
                        <table class="w-full">
                            <thead class="bg-slate-50 border-b border-slate-200">
                                <tr>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">User</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">Role</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">Status</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">Plugins</th>
                                    <th class="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">Created</th>
                                    <th class="px-6 py-3 text-right text-xs font-medium text-slate-500 uppercase tracking-wider">Actions</th>
                                </tr>
                            </thead>
                            <tbody id="users-table-body" class="bg-white divide-y divide-slate-200">
                                <tr>
                                    <td colspan="6" class="px-6 py-12 text-center text-slate-400">
                                        <div class="flex flex-col items-center gap-2">
                                            <i data-lucide="users" class="w-8 h-8 opacity-50"></i>
                                            <span>Loading users...</span>
                                        </div>
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
                <aside id="user-sidebar" class="w-96 bg-white border-l border-slate-200 p-6 overflow-y-auto hidden fixed right-0 top-16 bottom-0 shadow-xl">
                    <div class="flex items-center justify-between mb-6">
                        <h3 class="text-lg font-bold text-slate-800">User Details</h3>
                        <button id="close-sidebar-btn" class="p-1 hover:bg-slate-100 rounded-lg text-slate-400">
                            <i data-lucide="x" class="w-5 h-5"></i>
                        </button>
                    </div>
                    <div id="user-details-content"></div>
                </aside>
            </div>
        `;

        container.querySelector('#add-user-btn').onclick = () => this.showUserForm();
        container.querySelector('#close-sidebar-btn').onclick = () => this.closeSidebar();

        this.loadUsers();
        this.loadPlugins();
    }

    async loadUsers() {
        try {
            const result = await API.get(`/admin/users?user_id=${this.app.user.id}`);
            if (result.users) {
                this.users = result.users;
                this.renderUsersTable();
            }
        } catch (err) {
            console.error("Failed to load users:", err);
            this.renderError("Failed to load users");
        }
    }

    async loadPlugins() {
        try {
            const result = await API.get('/permissions/plugins');
            this.plugins = result || [];
        } catch (err) {
            console.error("Failed to load plugins:", err);
        }
    }

    renderUsersTable() {
        const tbody = document.querySelector('#users-table-body');
        if (!tbody) return;

        if (this.users.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" class="px-6 py-12 text-center text-slate-400"><div class="flex flex-col items-center gap-2"><i data-lucide="users" class="w-8 h-8 opacity-50"></i><span>No users found</span></div></td></tr>`;
            return;
        }

        tbody.innerHTML = this.users.map(user => `
            <tr class="hover:bg-slate-50">
                <td class="px-6 py-4 whitespace-nowrap">
                    <div class="flex items-center">
                        <div class="w-8 h-8 bg-slate-200 rounded-full flex items-center justify-center text-xs font-bold text-slate-600 mr-3">${user.username[0].toUpperCase()}</div>
                        <div><div class="text-sm font-medium text-slate-900">${user.full_name || user.username}</div><div class="text-xs text-slate-500">${user.email || 'No email'}</div></div>
                    </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap"><span class="px-2 py-1 text-xs font-medium rounded-full ${this.getRoleBadgeClass(user.role)}">${user.role}</span></td>
                <td class="px-6 py-4 whitespace-nowrap"><span class="px-2 py-1 text-xs font-medium rounded-full ${this.getStatusBadgeClass(user.status)}">${user.status}</span></td>
                <td class="px-6 py-4"><div class="flex flex-wrap gap-1">${user.permissions.map(perm => `<span class="px-2 py-1 text-xs bg-indigo-50 text-indigo-600 rounded-full">${perm}</span>`).join('')}${user.permissions.length === 0 ? '<span class="text-xs text-slate-400">No plugins</span>' : ''}</div></td>
                <td class="px-6 py-4 whitespace-nowrap text-xs text-slate-500">${new Date(user.created_at).toLocaleDateString()}</td>
                <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                    <button onclick="window.app.currentPage.editUser(${user.id})" class="text-indigo-600 hover:text-indigo-900 mr-3"><i data-lucide="edit-2" class="w-4 h-4"></i></button>
                    ${user.id !== this.app.user.id ? `<button onclick="window.app.currentPage.deleteUser(${user.id})" class="text-red-600 hover:text-red-900"><i data-lucide="trash-2" class="w-4 h-4"></i></button>` : ''}
                </td>
            </tr>
        `).join('');

        if (window.initIcons) window.initIcons();
    }

    getRoleBadgeClass(role) {
        const classes = { 'admin': 'bg-red-50 text-red-600', 'researcher': 'bg-blue-50 text-blue-600', 'teacher': 'bg-green-50 text-green-600' };
        return classes[role] || 'bg-slate-50 text-slate-600';
    }

    getStatusBadgeClass(status) {
        const classes = { 'active': 'bg-green-50 text-green-600', 'inactive': 'bg-slate-50 text-slate-600', 'suspended': 'bg-red-50 text-red-600' };
        return classes[status] || 'bg-slate-50 text-slate-600';
    }

    showUserForm(user = null) {
        this.selectedUser = user;
        this.isEditing = !!user;
        const sidebar = document.querySelector('#user-sidebar');
        const content = document.querySelector('#user-details-content');

        content.innerHTML = `
            <form id="user-form" class="space-y-6">
                <div><label class="block text-sm font-medium text-slate-700 mb-2">Username</label><input type="text" name="username" value="${user?.username || ''}" ${this.isEditing ? 'readonly' : 'required'} class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"></div>
                <div><label class="block text-sm font-medium text-slate-700 mb-2">Full Name</label><input type="text" name="full_name" value="${user?.full_name || ''}" required class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"></div>
                <div><label class="block text-sm font-medium text-slate-700 mb-2">Email</label><input type="email" name="email" value="${user?.email || ''}" class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"></div>
                ${!this.isEditing ? `<div><label class="block text-sm font-medium text-slate-700 mb-2">Password</label><input type="password" name="password" required class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"></div>` : ''}
                <div><label class="block text-sm font-medium text-slate-700 mb-2">Role</label><select name="role" class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"><option value="researcher" ${user?.role === 'researcher' ? 'selected' : ''}>Researcher</option><option value="teacher" ${user?.role === 'teacher' ? 'selected' : ''}>Teacher</option><option value="admin" ${user?.role === 'admin' ? 'selected' : ''}>Admin</option></select></div>
                <div><label class="block text-sm font-medium text-slate-700 mb-2">Plugin Permissions</label><div class="space-y-2">${this.plugins.map(plugin => `<label class="flex items-center"><input type="checkbox" name="plugins" value="${plugin.plugin_key}" ${user?.permissions?.includes(plugin.plugin_key) ? 'checked' : ''} class="mr-2 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"><span class="text-sm">${plugin.plugin_name}</span></label>`).join('')}</div></div>
                <div class="flex gap-3"><button type="submit" class="flex-1 px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition-all">${this.isEditing ? 'Update User' : 'Create User'}</button><button type="button" onclick="window.app.currentPage.closeSidebar()" class="px-4 py-2 bg-slate-200 text-slate-700 rounded-lg hover:bg-slate-300 transition-all">Cancel</button></div>
            </form>
        `;

        sidebar.classList.remove('hidden');
        content.querySelector('#user-form').onsubmit = (e) => this.handleUserSubmit(e);
        if (window.initIcons) window.initIcons();
    }

    async handleUserSubmit(e) {
        e.preventDefault();
        const formData = new FormData(e.target);
        const data = Object.fromEntries(formData.entries());
        const pluginCheckboxes = e.target.querySelectorAll('input[name="plugins"]:checked');
        data.plugin_permissions = Array.from(pluginCheckboxes).map(cb => cb.value);
        const submitBtn = e.target.querySelector('button[type="submit"]');
        const originalText = submitBtn.innerHTML;
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></span>';

        try {
            if (this.isEditing) {
                await API.put(`/admin/users/${this.selectedUser.id}?user_id=${this.app.user.id}`, data);
            } else {
                await API.post(`/admin/users?user_id=${this.app.user.id}`, data);
            }
            this.closeSidebar();
            this.loadUsers();
        } catch (err) {
            alert(err.message || 'Error saving user');
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalText;
        }
    }

    async editUser(userId) {
        const user = this.users.find(u => u.id === userId);
        if (user) this.showUserForm(user);
    }

    async deleteUser(userId) {
        if (!confirm('Are you sure you want to delete this user?')) return;
        try {
            await API.delete(`/admin/users/${userId}?user_id=${this.app.user.id}`);
            this.loadUsers();
        } catch (err) {
            alert(err.message || 'Error deleting user');
        }
    }

    closeSidebar() {
        const sidebar = document.querySelector('#user-sidebar');
        if (sidebar) sidebar.classList.add('hidden');
        this.selectedUser = null;
        this.isEditing = false;
    }

    renderError(message) {
        const tbody = document.querySelector('#users-table-body');
        if (!tbody) return;
        tbody.innerHTML = `<tr><td colspan="6" class="px-6 py-12 text-center text-red-400"><div class="flex flex-col items-center gap-2"><i data-lucide="alert-circle" class="w-8 h-8 opacity-50"></i><span>${message}</span></div></td></tr>`;
        if (window.initIcons) window.initIcons();
    }

    escapeHtml(s) {
        if (s == null) return '';
        return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
    }
}
