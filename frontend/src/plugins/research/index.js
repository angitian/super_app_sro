import { initSidebar } from './sidebar.js';
import { initInsights } from './insights.js';
import { initChat } from './chat.js';
import { initBibliography } from './bibliography.js';

export async function activateResearchPlugin() {
    console.log("🚀 Research Plugin Activating...");
    try {
        // Initialize all components
        console.log("  - Initializing Sidebar...");
        await initSidebar();
        console.log("  - Initializing Insights...");
        await initInsights();
        console.log("  - Initializing Chat...");
        await initChat();
        console.log("  - Initializing Bibliography...");
        await initBibliography();
        
        // Setup tab navigation if tabs exist
        setupTabNavigation();
        
        console.log("✅ Research Plugin Fully Activated");
    } catch (error) {
        console.error("❌ Research Plugin Activation Failed:", error);
    }
}

function setupTabNavigation() {
    // Check if there's a tab system in the main app
    const tabContainer = document.getElementById('research-tabs');
    if (!tabContainer) return;
    
    // Create tab structure if it doesn't exist
    if (tabContainer.children.length === 0) {
        tabContainer.innerHTML = `
            <div class="flex border-b">
                <button class="px-4 py-2 text-sm font-medium text-blue-600 border-b-2 border-blue-600" data-tab="files">
                    <i data-lucide="files" class="w-4 h-4 inline-block mr-1"></i>
                    ไฟล์งานวิจัย (Files)
                </button>
                <button class="px-4 py-2 text-sm font-medium text-gray-600 hover:text-gray-800" data-tab="chat">
                    <i data-lucide="message-square" class="w-4 h-4 inline-block mr-1"></i>
                    แชท (Chat)
                </button>
                <button class="px-4 py-2 text-sm font-medium text-gray-600 hover:text-gray-800" data-tab="insights">
                    <i data-lucide="sparkles" class="w-4 h-4 inline-block mr-1"></i>
                    ข้อมูลวิเคราะห์ (Insights)
                </button>
            </div>
        `;
    }
    
    // Add tab click handlers
    const tabs = tabContainer.querySelectorAll('[data-tab]');
    tabs.forEach(tab => {
        tab.addEventListener('click', () => switchTab(tab.dataset.tab));
    });
    
    // Show files tab by default
    switchTab('files');
}

function switchTab(tabName) {
    console.log(`research/index.js: Switching to tab: ${tabName}`);
    // Update tab styles
    const tabs = document.querySelectorAll('[data-tab]');
    tabs.forEach(tab => {
        if (tab.dataset.tab === tabName) {
            tab.className = 'px-4 py-2 text-sm font-medium text-blue-600 border-b-2 border-blue-600';
        } else {
            tab.className = 'px-4 py-2 text-sm font-medium text-gray-600 hover:text-gray-800';
        }
    });
    
    // Show/hide content areas
    const filesArea = document.getElementById('files-area');
    const chatArea = document.getElementById('chat-container');
    const insightsArea = document.getElementById('insights-container');
    const bibArea = document.getElementById('bibliography-container');
    
    // Hide all areas first
    [filesArea, chatArea, insightsArea, bibArea].forEach(area => {
        if (area) area.style.display = 'none';
    });
    
    // Show selected area
    switch (tabName) {
        case 'files':
            if (filesArea) filesArea.style.display = 'block';
            break;
        case 'chat':
            if (chatArea) chatArea.style.display = 'flex';
            if (bibArea) bibArea.style.display = 'block';
            break;
        case 'insights':
            if (insightsArea) insightsArea.style.display = 'block';
            break;
    }
}
