/**
 * plugins/research/dashboard.js
 * Research Hub - Dashboard: Live metrics, charts, and pipeline status.
 */

import { state } from '../../core/state.js';

let entitiesChart = null;
let relationsChart = null;

/**
 * Fetches metrics from the backend and renders the dashboard.
 */
export async function loadDashboard() {
    const container = document.getElementById('sub-dashboard');
    if (!container) return;

    // Build dashboard skeleton on first load
    if (!document.getElementById('dash-stats-grid')) {
        container.innerHTML = buildDashboardHTML();
        if (window.feather) feather.replace();
    }

    await fetchAndRender();
}

async function fetchAndRender() {
    const subEl = document.getElementById('sub-dashboard');
    if (!subEl || subEl.classList.contains('hide')) return;

    try {
        const uid = state.currentUser?.id || 1;
        
        if (!state.selectedProjects || state.selectedProjects.length === 0) {
            renderDashboard({
                sources_by_status: [], entities_by_category: [], top_relations: [],
                chunks_progress: {total: 0, processed: 0}, pipeline_sources: []
            });
            const statsGrid = document.getElementById('dash-stats-grid');
            if (statsGrid && !document.getElementById('dash-empty-msg')) {
                statsGrid.insertAdjacentHTML('beforebegin', '<p id="dash-empty-msg" class="text-rose-600 font-bold text-sm mb-6 bg-rose-50 p-4 rounded-2xl border border-rose-100">กรุณาเลือกโปรเจกต์งานวิจัยจาก "คลังข้อมูล" ทางด้านซ้าย หรือกลับไปหน้าแรกเพื่อเลือกโปรเจกต์ที่ต้องการวิเคราะห์ครับ</p>');
            }
            return;
        }
        
        const existingMsg = document.getElementById('dash-empty-msg');
        if (existingMsg) existingMsg.remove();

        const queryStr = state.selectedProjects.map(id => `project_id=${id}`).join('&');
        const res = await fetch(`/api/metrics?${queryStr}&user_id=${uid}`);
        const result = await res.json();
        if (result.status === 'success') renderDashboard(result.data);
    } catch (err) {
        console.error('[Dashboard] Fetch error:', err);
    }
}

function renderDashboard(data) {
    const stats = {
        sources: data.sources_by_status.reduce((a, b) => a + (b.count || 0), 0),
        progress: data.chunks_progress.total > 0 ? Math.min(100, Math.round((data.chunks_progress.processed / data.chunks_progress.total) * 100)) : 0,
        entities: data.entities_by_category.reduce((a, b) => a + (b.count || 0), 0),
        relations: data.top_relations.reduce((a, b) => a + (b.count || 0), 0),
    };

    document.getElementById('stat-sources').textContent = stats.sources;
    document.getElementById('stat-progress').textContent = stats.progress + '%';
    document.getElementById('stat-entities').textContent = stats.entities;
    document.getElementById('stat-relations').textContent = stats.relations;

    const statusStyles = {
        completed: 'bg-emerald-100 text-emerald-700',
        processing: 'bg-blue-100 text-blue-700 animate-pulse',
        pending: 'bg-amber-100 text-amber-700',
        failed: 'bg-rose-100 text-rose-700',
    };
    
    const statusThai = {
        completed: 'เสร็จสิ้น',
        processing: 'กำลังวิเคราะห์',
        pending: 'รอคิว',
        failed: 'ผิดพลาด',
    };

    const pipelineSection = document.getElementById('pipeline-section');
    const pipelineBody = document.getElementById('pipeline-body');
    
    if (pipelineBody) {
        const isAllDone = data.pipeline_sources.length > 0 && data.pipeline_sources.every(s => s.status === 'completed' || s.status === 'failed');
        
        if (isAllDone && pipelineSection) {
            pipelineSection.classList.add('hide');
        } else if (pipelineSection) {
            pipelineSection.classList.remove('hide');
        }

        pipelineBody.innerHTML = data.pipeline_sources.map(row => {
            const pct = row.total_chunks > 0 ? Math.min(100, Math.round((row.processed_chunks / row.total_chunks) * 100)) : 0;
            return `
            <tr class="border-b border-black/5 hover:bg-slate-50 transition-colors">
                <td class="px-8 py-5 font-bold text-slate-800 max-w-xs truncate" title="${row.filename}">${row.filename}</td>
                <td class="px-8 py-5"><span class="px-3 py-1 rounded-full ${statusStyles[row.status] || 'bg-slate-100 text-slate-500'} font-black uppercase text-[10px] tracking-widest">${statusThai[row.status] || row.status}</span></td>
                <td class="px-8 py-5">
                    <div class="flex items-center space-x-4">
                        <div class="flex-1 bg-slate-100 rounded-full h-2 w-32 overflow-hidden">
                            <div class="bg-brand-indigo h-full rounded-full transition-all duration-500" style="width: ${pct}%"></div>
                        </div>
                        <span class="text-xs text-slate-500 font-black w-12 text-right">${pct}%</span>
                    </div>
                </td>
            </tr>
        `}).join('');
    }

    renderCharts(data);
    checkEngineStatus();
}

function renderCharts(data) {
    const entCtx = document.getElementById('entitiesChart')?.getContext('2d');
    const relCtx = document.getElementById('relationsChart')?.getContext('2d');
    
    console.log('[Dashboard] Rendering charts...', { 
        hasEnt: !!entCtx, 
        hasRel: !!relCtx, 
        entCount: data.entities_by_category.length,
        relCount: data.top_relations.length 
    });

    if (!entCtx || !relCtx) return;

    const entLabels = data.entities_by_category.map(r => r.category || 'ไม่ระบุ');
    const entValues = data.entities_by_category.map(r => r.count);
    const relLabels = data.top_relations.map(r => r.relation || 'ไม่ระบุ');
    const relValues = data.top_relations.map(r => r.count);

    const CHART_COLORS = ['#4F46E5', '#9333EA', '#EC4899', '#F59E0B', '#10B981'];

    if (entitiesChart) {
        entitiesChart.data.labels = entLabels;
        entitiesChart.data.datasets[0].data = entValues;
        entitiesChart.update('none');
    } else {
        entitiesChart = new Chart(entCtx, {
            type: 'doughnut',
            data: { 
                labels: entLabels, 
                datasets: [{ 
                    data: entValues, 
                    backgroundColor: CHART_COLORS, 
                    borderWidth: 2, 
                    borderColor: '#ffffff',
                    hoverOffset: 15 
                }] 
            },
            options: { 
                responsive: true, 
                maintainAspectRatio: false, 
                cutout: '75%', 
                plugins: { 
                    legend: { position: 'bottom', labels: { font: { weight: 'bold', family: 'Outfit' }, boxWidth: 12 } } 
                } 
            },
        });
    }

    if (relationsChart) {
        relationsChart.data.labels = relLabels;
        relationsChart.data.datasets[0].data = relValues;
        relationsChart.update('none');
    } else {
        relationsChart = new Chart(relCtx, {
            type: 'bar',
            data: { 
                labels: relLabels, 
                datasets: [{ 
                    label: 'จำนวนความสัมพันธ์', 
                    data: relValues, 
                    backgroundColor: 'rgba(79, 70, 229, 0.8)', 
                    borderRadius: 12,
                    hoverBackgroundColor: '#4F46E5'
                }] 
            },
            options: {
                responsive: true, maintainAspectRatio: false,
                scales: {
                    y: { beginAtZero: true, grid: { color: 'rgba(0,0,0,0.05)' }, ticks: { color: '#64748b', font: { weight: 'bold' } } },
                    x: { grid: { display: false }, ticks: { color: '#64748b', font: { weight: 'bold' } } },
                },
                plugins: { legend: { display: false } },
            },
        });
    }
}

export async function checkEngineStatus() {
    try {
        const res = await fetch('/api/process/status');
        const data = await res.json();
        const btn = document.getElementById('btn-run-engine');
        if (!btn) return;
        if (data.is_running) {
            btn.disabled = true;
            btn.className = "px-6 py-4 bg-slate-100 text-slate-400 font-bold rounded-2xl flex items-center cursor-not-allowed";
            btn.innerHTML = `<i data-feather="loader" class="w-5 h-5 mr-3 animate-spin"></i> ระบบกำลังทำงาน...`;
        } else {
            btn.disabled = false;
            btn.className = "px-6 py-4 bg-brand-indigo hover:bg-indigo-700 text-white font-bold rounded-2xl flex items-center shadow-lg shadow-indigo-500/20 transition-all";
            btn.innerHTML = `<i data-feather="play-circle" class="w-5 h-5 mr-3"></i> เริ่มการสกัดข้อมูลอัจฉริยะ`;
        }
        if (window.feather) feather.replace();
    } catch { /* silent */ }
}

export async function runEngine() {
    const btn = document.getElementById('btn-run-engine');
    if (!btn) return;
    btn.disabled = true;
    btn.innerHTML = `<i data-feather="loader" class="w-5 h-5 mr-3 animate-spin"></i> กำลังเริ่มต้น...`;
    if (window.feather) feather.replace();

    try {
        if (!state.selectedProjects || state.selectedProjects.length === 0) {
            alert('กรุณาเลือกโปรเจกต์งานวิจัยจากแถบด้านข้างก่อนเริ่มระบบครับ');
            btn.disabled = false;
            await checkEngineStatus();
            return;
        }
        
        const pid = state.selectedProjects[0];
        const res = await fetch(`/api/process/start?project_id=${pid}`, { method: 'POST' });
        const data = await res.json();
        if (data.status !== 'success') {
            alert(data.message || 'ไม่สามารถเริ่มการทำงานของ Engine ได้');
            btn.disabled = false;
        }
    } catch (err) {
        console.error('[Dashboard] Engine start error:', err);
        btn.disabled = false;
    }
    await checkEngineStatus();
}

function buildDashboardHTML() {
    return `
    <div class="flex flex-col md:flex-row justify-between items-start md:items-center mb-10 space-y-4 md:space-y-0">
        <div>
            <h3 class="text-4xl font-bold tracking-tight text-slate-900">สรุปผลภาพรวม (Dashboard)</h3>
            <p class="text-slate-500 mt-2 text-lg">แสดงสถานะการสกัดข้อมูลระดับ SRO และความสมบูรณ์ของคลังความรู้</p>
        </div>
        <button id="btn-run-engine" onclick="runEngine()" class="px-6 py-4 bg-brand-indigo hover:bg-indigo-700 text-white rounded-2xl font-bold flex items-center shadow-lg shadow-indigo-500/20 transition-all">
            <i data-feather="play-circle" class="w-5 h-5 mr-3"></i> เริ่มการสกัดข้อมูลอัจฉริยะ
        </button>
    </div>

    <div id="dash-stats-grid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-12">
        <div class="glass rounded-3xl p-8 border border-black/5 shadow-sm">
            <p class="text-[10px] font-black uppercase tracking-[0.2em] text-slate-400 mb-3">จํานวนแหล่งข้อมูล</p>
            <p id="stat-sources" class="text-5xl font-black text-slate-900 tracking-tighter">–</p>
        </div>
        <div class="glass rounded-3xl p-8 border border-black/5 shadow-sm">
            <p class="text-[10px] font-black uppercase tracking-[0.2em] text-slate-400 mb-3">ความคืบหน้าการสกัด</p>
            <div class="flex items-baseline space-x-2">
                <p id="stat-progress" class="text-5xl font-black text-brand-indigo tracking-tighter">–</p>
            </div>
        </div>
        <div class="glass rounded-3xl p-8 border border-black/5 shadow-sm">
            <p class="text-[10px] font-black uppercase tracking-[0.2em] text-slate-400 mb-3">เอนทิตีที่ค้นพบ</p>
            <p id="stat-entities" class="text-5xl font-black text-slate-900 tracking-tighter">–</p>
        </div>
        <div class="glass rounded-3xl p-8 border border-black/5 shadow-sm">
            <p class="text-[10px] font-black uppercase tracking-[0.2em] text-slate-400 mb-3">ความสัมพันธ์ (SRO)</p>
            <p id="stat-relations" class="text-5xl font-black text-slate-900 tracking-tighter">–</p>
        </div>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-12">
        <div class="glass rounded-[2.5rem] p-10 border border-black/5 shadow-sm">
            <h3 class="text-xs font-black uppercase tracking-widest mb-8 flex items-center text-slate-400">
                <i data-feather="pie-chart" class="w-4 h-4 mr-3 text-brand-indigo"></i> 
                สัดส่วนประเภทของข้อมูล (Entity Distribution)
            </h3>
            <div class="h-72 flex items-center justify-center"><canvas id="entitiesChart"></canvas></div>
        </div>
        <div class="glass rounded-[2.5rem] p-10 border border-black/5 shadow-sm">
            <h3 class="text-xs font-black uppercase tracking-widest mb-8 flex items-center text-slate-400">
                <i data-feather="bar-chart-2" class="w-4 h-4 mr-3 text-brand-purple"></i> 
                ความสัมพันธ์ที่พบมากที่สุด (Top Relations)
            </h3>
            <div class="h-72"><canvas id="relationsChart"></canvas></div>
        </div>
    </div>

    <div id="pipeline-section" class="glass rounded-[2.5rem] overflow-hidden border border-black/5 shadow-sm">
        <div class="px-10 py-6 border-b border-black/5 bg-slate-50/50 flex justify-between items-center">
            <h3 class="text-xs font-black uppercase tracking-widest text-slate-500">สถานะการประมวลผลไฟล์ (Live Pipeline)</h3>
            <i data-feather="activity" class="w-4 h-4 text-brand-indigo animate-pulse"></i>
        </div>
        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead class="bg-slate-50/30 text-[10px] uppercase font-black tracking-widest text-slate-400">
                    <tr>
                        <th class="px-8 py-4">ชื่อไฟล์งานวิจัย</th>
                        <th class="px-8 py-4">สถานะ</th>
                        <th class="px-8 py-4">ความคืบหน้า</th>
                    </tr>
                </thead>
                <tbody id="pipeline-body"></tbody>
            </table>
        </div>
    </div>
    `;
}

window.runEngine = runEngine;
