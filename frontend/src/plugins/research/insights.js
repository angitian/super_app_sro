import { API } from '../../core/api.js';

export async function initInsights() {
    console.log("insights.js: initInsights started");
    const container = document.getElementById('insights-container');
    if (!container) return;
    container.innerHTML = '<div class="p-4 text-gray-400 text-center">กรุณาเลือกโปรเจกต์เพื่อดูข้อมูลวิเคราะห์</div>';

    window.addEventListener('projectChanged', async (e) => {
        console.log("insights.js: projectChanged event received", e.detail);
        const projectId = e.detail.projectId;
        if (!projectId) {
            container.innerHTML = '<div class="p-4 text-gray-400 text-center">กรุณาเลือกโปรเจกต์เพื่อดูข้อมูลวิเคราะห์</div>';
            return;
        }
        
        loadProjectInsights(projectId);
    });

    // Also listen for sidebar source selection if we want to filter (future proof)
    window.addEventListener('sourcesSelected', (e) => {
        console.log("insights.js: sourcesSelected event received", e.detail);
        // For now, we still show all project insights, but could filter here
    });

    // Load initial insights if project is already selected
    const initialProjectId = window.app?.selectedProjectId;
    if (initialProjectId) {
        loadProjectInsights(initialProjectId);
    }
}

async function loadProjectInsights(projectId) {
    const container = document.getElementById('insights-container');
    if (!container) return;

    container.innerHTML = '<div class="p-4 italic text-center text-slate-500">กำลังโหลดข้อมูลวิเคราะห์...</div>';
    try {
        const result = await API.get(`/research/insights/${projectId}`);
        const data = result.data || [];
        
        container.innerHTML = `
            <div class="p-4 font-bold border-b bg-gray-50 text-slate-700 flex items-center justify-between">
                <div class="flex items-center gap-2">
                    <i data-lucide="sparkles" class="w-4 h-4 text-purple-500"></i>
                    ข้อมูลวิเคราะห์อัจฉริยะ (Intelligence Insights)
                </div>
                <div class="text-[10px] bg-purple-100 text-purple-700 px-2 py-0.5 rounded-full">
                    ${data.length} รายการ
                </div>
            </div>
            <div id="insights-content" class="overflow-y-auto custom-scrollbar h-full pb-20"></div>
        `;
        
        if (window.lucide) window.lucide.createIcons();
        
        const content = document.getElementById('insights-content');
        if (!data || data.length === 0) {
            content.innerHTML = `
                <div class="p-12 text-center">
                    <div class="w-16 h-16 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-4 text-slate-300">
                        <i data-lucide="database-zap" class="w-8 h-8"></i>
                    </div>
                    <p class="text-slate-400 italic">ไม่พบข้อมูลความสัมพันธ์ (SROs) ในโปรเจกต์นี้</p>
                    <p class="text-xs text-slate-400 mt-2">กรุณากดปุ่ม "สกัดข้อมูล" ในแถบด้านข้างเพื่อเริ่มการวิเคราะห์</p>
                </div>
            `;
            if (window.lucide) window.lucide.createIcons();
            return;
        }

        data.forEach(item => {
            const card = document.createElement('div');
            card.className = "m-3 p-4 bg-white border border-slate-200 rounded-xl shadow-sm text-sm border-l-4 border-purple-500 hover:shadow-md transition-shadow group";
            
            // Format confidence score
            const confPercent = Math.round(item.confidence_score * 100);
            const confColor = item.confidence_score > 0.8 ? 'text-emerald-500' : (item.confidence_score > 0.5 ? 'text-amber-500' : 'text-red-500');

            card.innerHTML = `
                <div class="flex justify-between items-start mb-2">
                    <div class="flex items-center gap-2">
                        <span class="px-2 py-0.5 bg-slate-100 text-slate-600 rounded text-[10px] font-bold uppercase">SRO</span>
                        <span class="text-[10px] font-bold ${confColor}">Confidence: ${confPercent}%</span>
                    </div>
                </div>
                <div class="space-y-2">
                    <div class="flex flex-wrap items-center gap-2">
                        <span class="font-bold text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded">${item.subject}</span>
                        <i data-lucide="arrow-right" class="w-3 h-3 text-slate-400"></i>
                        <span class="font-medium text-slate-700 italic">${item.relation}</span>
                        <i data-lucide="arrow-right" class="w-3 h-3 text-slate-400"></i>
                        <span class="font-bold text-purple-600 bg-purple-50 px-2 py-0.5 rounded">${item.object}</span>
                    </div>
                    ${item.raw_evidence ? `
                        <div class="mt-3 p-3 bg-slate-50 rounded-lg border border-slate-100 italic text-slate-500 text-xs relative">
                            <i data-lucide="quote" class="w-3 h-3 text-slate-200 absolute -top-1 -left-1"></i>
                            "${item.raw_evidence}"
                        </div>
                    ` : ''}
                </div>
            `;
            content.appendChild(card);
        });
        
        if (window.lucide) window.lucide.createIcons();
    } catch (err) {
        console.error("insights.js: Error loading insights", err);
        container.innerHTML = '<div class="p-4 text-red-500 text-center border border-red-100 bg-red-50 m-4 rounded-lg">เกิดข้อผิดพลาดในการโหลดข้อมูล</div>';
    }
}