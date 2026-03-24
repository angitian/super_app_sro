import { API } from '../../core/api.js';

export async function initInsights() {
    const container = document.getElementById('app-insights');
    container.innerHTML = '<div class="p-4 text-gray-400">Select a file to see insights</div>';

    window.addEventListener('fileSelected', async (e) => {
        container.innerHTML = '<div class="p-4 italic">Loading 409 items...</div>';
        try {
            const data = await API.get(`/research/results?project_id=${e.detail.id}`);
            container.innerHTML = '<div class="p-4 font-bold border-b bg-gray-50">Intelligence Insights</div><div id="insights-content" class="overflow-y-auto"></div>';
            const content = document.getElementById('insights-content');
            data.forEach(item => {
                const card = document.createElement('div');
                card.className = "m-2 p-3 bg-white border rounded shadow-sm text-xs border-l-4 border-purple-500";
                card.innerHTML = `<strong>${item.entity || 'Entity'}</strong><p class="mt-1 text-gray-600">${item.summary || item.content}</p>`;
                content.appendChild(card);
            });
        } catch (err) {
            container.innerHTML = '<div class="p-4 text-red-500">Error loading data</div>';
        }
    });
}