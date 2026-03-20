/**
 * core/projects.js
 * Project grid and creation logic
 */
import { state } from './state.js';
import { switchView, switchSubView } from './router.js';
import { closeModal } from '../utils/ui.js';

let allProjectsData = []; 
/**
/**
 * core/projects.js
 * Project and Sidebar Initialization
 */
import { state } from './state.js';

/**
 * Initializes the application by fetching projects and rendering the sidebar.
 */
export async function initApp() {
    console.log("[Projects] Initializing Projects and Sidebar...");
    try {
        const uid = state.currentUser?.id || 1;
        const res = await fetch(`/api/projects?user_id=${uid}`);
        const json = await res.json();

        if (json.status === 'success' && json.data) {
            renderSidebar(json.data);
        }
    } catch (err) {
        console.error('[Projects] initApp error:', err);
    }
    console.log("Workbench System Linked");
}

/**
 * Renders the sidebar with the list of PDF files.
 * @param {Array} projects - Array of project objects.
 */
function renderSidebar(projects) {
    const sidebarList = document.getElementById('sidebar-list');
    if (!sidebarList) {
        console.error("Sidebar list element not found in index.html");
        return;
    }

    sidebarList.innerHTML = ''; // Clear existing content

    if (projects.length === 0) {
        sidebarList.innerHTML = '<p>No projects found.</p>';
        return;
    }

    // Assuming each project has a 'sources' array containing file information
    projects.forEach(project => {
        if (project.sources && project.sources.length > 0) {
            project.sources.forEach(source => {
                const listItem = document.createElement('li');
                listItem.textContent = source.filename; // Display the filename
                sidebarList.appendChild(listItem);
            });
        }
    });
}
