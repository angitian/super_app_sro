import { initSidebar } from './sidebar.js';
import { initInsights } from './insights.js';

export async function activateResearchPlugin() {
    console.log("🧩 Research Plugin Activating...");
    await initSidebar();
    await initInsights();
}