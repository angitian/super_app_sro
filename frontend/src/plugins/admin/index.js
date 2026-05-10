import { API } from '../../core/api.js';

export class AdminPlugin {
    constructor(app) {
        this.app = app;
        this.currentTab = 'sros';
        this.currentPage = 1;
        this.pageSize = 50;
    }

    async render() {
        // Check if user is admin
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
        container.className = "flex-1 flex flex-col overflow-hidden bg-slate-50";

        container.innerHTML = `
            <!-- Header -->
            <header class="h-16 border-b bg-white px-6 flex items-center justify-between">
                <div class="flex items-center gap-3">
                    <i data-lucide="shield-check" class="w-6 h-6 text-indigo-600"></i>
                    <h1 class="text-xl font-bold text-slate-800">Admin Dashboard</h1>
                    <span class="px-2 py-0.5 bg-indigo-100 text-indigo-700 text-xs font-semibold rounded-full">ADMIN</span>
                </div>
                <button onclick="window.app.navigate('plugins')" class="p-2 hover:bg-slate-100 rounded-lg text-slate-500">
                    <i data-lucide="x" class="w-5 h-5"></i>
                </button>
            </header>

            <!-- Content -->
            <div class="flex-1 overflow-auto p-6">
                <!-- Overview Cards -->
                <div id="overview-cards" class="grid grid-cols-4 gap-4 mb-6">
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
                    <!-- Tabs -->
                    <div class="border-b px-4">
                        <div class="flex gap-4">
                            <button data-tab="sros" class="tab-btn px-4 py-3 text-sm font-medium border-b-2 border-indigo-600 text-indigo-600">SROs</button>
                            <button data-tab="experiments" class="tab-btn px-4 py-3 text-sm font-medium border-b-2 border-transparent text-slate-500 hover:text-slate-700">Experiments</button>
                            <button data-tab="papers" class="tab-btn px-4 py-3 text-sm font-medium border-b-2 border-transparent text-slate-500 hover:text-slate-700">Papers</button>
                        </div>
                    </div>

                    <!-- Table Content -->
                    <div class="p-4">
                        <div id="table-container"></div>
                        <div id="pagination" class="flex items-center justify-between mt-4 pt-4 border-t"></div>
                    </div>
                </div>
            </div>
        `;

        // Inject tab handlers
        container.querySelectorAll('.tab-btn').forEach(btn => {
            btn.onclick = () => {
                this.currentTab = btn.dataset.tab;
                this.currentPage = 1;
                this.renderTabs(container);
                this.loadTableData(container);
            };
        });

        if (window.initIcons) window.initIcons();

        // Load data
        this.loadOverviewStats(container);
        this.loadCharts(container);
        this.loadTableData(container);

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
            // Confidence distribution
            const confRes = await API.get(`/admin/stats/confidence-distribution?user_id=${this.app.user.id}`);
            this.renderBarChart(container.querySelector('#confidence-chart'), confRes.distribution, 'Confidence Score');

            // P-value distribution
            const pvalRes = await API.get(`/admin/stats/p-value-distribution?user_id=${this.app.user.id}`);
            this.renderBarChart(container.querySelector('#pvalue-chart'), pvalRes.distribution, 'P-Value');
        } catch (err) {
            console.error('Failed to load charts:', err);
        }
    }

    renderBarChart(container, data, label) {
        const maxCount = Math.max(...data.map(d => d.count), 1);
        const height = 200;
        const barWidth = 60;
        const gap = 20;
        const totalWidth = data.length * (barWidth + gap);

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
            if (this.currentTab === 'sros') {
                const res = await API.get(`/admin/stats/sros?user_id=${this.app.user.id}&page=${this.currentPage}&page_size=${this.pageSize}`);
                data = res.sros;
                total = res.total;
                this.renderSROTable(tableContainer, data);
            } else if (this.currentTab === 'experiments') {
                const res = await API.get(`/admin/stats/experiments?user_id=${this.app.user.id}&page=${this.currentPage}&page_size=${this.pageSize}`);
                data = res.experiments;
                total = res.total;
                this.renderExperimentTable(tableContainer, data);
            } else if (this.currentTab === 'papers') {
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

        let html = `
            <table class="w-full text-sm">
                <thead>
                    <tr class="border-b">
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">ID</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Relation</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Causal Direction</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Impact</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Confidence</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Page</th>
                    </tr>
                </thead>
                <tbody>
        `;
        data.forEach(item => {
            html += `
                <tr class="border-b hover:bg-slate-50">
                    <td class="py-2 px-3 text-slate-600">${item.id}</td>
                    <td class="py-2 px-3 text-slate-800">${this.escapeHtml(item.relation || '-')}</td>
                    <td class="py-2 px-3 text-slate-600">${item.causal_direction || '-'}</td>
                    <td class="py-2 px-3 text-slate-600">${item.impact_intensity || '-'}</td>
                    <td class="py-2 px-3">
                        <span class="px-2 py-0.5 rounded text-xs font-medium ${
                            item.confidence_score >= 0.8 ? 'bg-green-100 text-green-700' :
                            item.confidence_score >= 0.5 ? 'bg-yellow-100 text-yellow-700' :
                            'bg-red-100 text-red-700'
                        }">${item.confidence_score?.toFixed(3) || '-'}</span>
                    </td>
                    <td class="py-2 px-3 text-slate-600">${item.page_num || '-'}</td>
                </tr>
            `;
        });
        html += '</tbody></table>';
        container.innerHTML = html;
    }

    renderExperimentTable(container, data) {
        if (data.length === 0) {
            container.innerHTML = '<div class="text-center text-slate-400 py-8">No experiments found</div>';
            return;
        }

        let html = `
            <table class="w-full text-sm">
                <thead>
                    <tr class="border-b">
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">ID</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">P-Value</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Sample Size (N)</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Method</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Reproducibility</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Treatment</th>
                    </tr>
                </thead>
                <tbody>
        `;
        data.forEach(item => {
            html += `
                <tr class="border-b hover:bg-slate-50">
                    <td class="py-2 px-3 text-slate-600">${item.id}</td>
                    <td class="py-2 px-3">
                        <span class="px-2 py-0.5 rounded text-xs font-medium ${
                            item.p_value < 0.01 ? 'bg-green-100 text-green-700' :
                            item.p_value < 0.05 ? 'bg-yellow-100 text-yellow-700' :
                            'bg-red-100 text-red-700'
                        }">${item.p_value?.toFixed(4) || '-'}</span>
                    </td>
                    <td class="py-2 px-3 text-slate-800">${item.sample_size || '-'}</td>
                    <td class="py-2 px-3 text-slate-600">${this.escapeHtml(item.statistical_method || '-')}</td>
                    <td class="py-2 px-3 text-slate-600">${item.reproducibility_score?.toFixed(2) || '-'}</td>
                    <td class="py-2 px-3 text-slate-600">${this.escapeHtml(item.treatment_intensity || '-')}</td>
                </tr>
            `;
        });
        html += '</tbody></table>';
        container.innerHTML = html;
    }

    renderPaperTable(container, data) {
        if (data.length === 0) {
            container.innerHTML = '<div class="text-center text-slate-400 py-8">No papers found</div>';
            return;
        }

        let html = `
            <table class="w-full text-sm">
                <thead>
                    <tr class="border-b">
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">ID</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Title</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Journal</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Year</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Citations</th>
                        <th class="text-left py-2 px-3 font-semibold text-slate-600">Status</th>
                    </tr>
                </thead>
                <tbody>
        `;
        data.forEach(item => {
            html += `
                <tr class="border-b hover:bg-slate-50">
                    <td class="py-2 px-3 text-slate-600">${item.id}</td>
                    <td class="py-2 px-3 text-slate-800 max-w-xs truncate" title="${this.escapeHtml(item.title || '')}">${this.escapeHtml(item.title || '-')}</td>
                    <td class="py-2 px-3 text-slate-600">${this.escapeHtml(item.journal_name || '-')}</td>
                    <td class="py-2 px-3 text-slate-600">${item.publication_year || '-'}</td>
                    <td class="py-2 px-3 text-slate-800">${item.citation_count || '-'}</td>
                    <td class="py-2 px-3">
                        <span class="px-2 py-0.5 rounded text-xs font-medium ${
                            item.status === 'completed' ? 'bg-green-100 text-green-700' :
                            item.status === 'processing' ? 'bg-yellow-100 text-yellow-700' :
                            'bg-slate-100 text-slate-700'
                        }">${item.status}</span>
                    </td>
                </tr>
            `;
        });
        html += '</tbody></table>';
        container.innerHTML = html;
    }

    renderPagination(container, total) {
        const totalPages = Math.ceil(total / this.pageSize);
        const pagination = container.querySelector('#pagination');

        if (totalPages <= 1) {
            pagination.innerHTML = '';
            return;
        }

        let html = `
            <div class="text-sm text-slate-500">
                Showing ${((this.currentPage - 1) * this.pageSize) + 1}-${Math.min(this.currentPage * this.pageSize, total)} of ${total}
            </div>
            <div class="flex gap-2">
        `;

        // Previous button
        html += `<button onclick="window.app.plugins.admin.prevPage()" ${this.currentPage === 1 ? 'disabled' : ''} class="px-3 py-1 text-sm border rounded hover:bg-slate-50 disabled:opacity-50">Previous</button>`;

        // Page numbers
        for (let i = 1; i <= totalPages; i++) {
            if (i === 1 || i === totalPages || (i >= this.currentPage - 1 && i <= this.currentPage + 1)) {
                html += `<button onclick="window.app.plugins.admin.goToPage(${i})" class="px-3 py-1 text-sm border rounded ${i === this.currentPage ? 'bg-indigo-600 text-white' : 'hover:bg-slate-50'}">${i}</button>`;
            } else if (i === this.currentPage - 2 || i === this.currentPage + 2) {
                html += `<span class="px-2">...</span>`;
            }
        }

        // Next button
        html += `<button onclick="window.app.plugins.admin.nextPage()" ${this.currentPage === totalPages ? 'disabled' : ''} class="px-3 py-1 text-sm border rounded hover:bg-slate-50 disabled:opacity-50">Next</button>`;

        html += '</div>';
        pagination.innerHTML = html;
    }

    prevPage() {
        if (this.currentPage > 1) {
            this.currentPage--;
            this.loadTableData(document.querySelector('.flex-1'));
        }
    }

    nextPage() {
        this.currentPage++;
        this.loadTableData(document.querySelector('.flex-1'));
    }

    goToPage(page) {
        this.currentPage = page;
        this.loadTableData(document.querySelector('.flex-1'));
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
