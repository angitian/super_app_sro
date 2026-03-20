/**
 * main.js
 * Application entry point. Imports all modules and wires them together.
 */

// Core modules
import { state } from './core/state.js';
import { initProjects } from './core/projects.js';
console.log('Projects Module Loaded', initProjects);
import { handleLogin } from './core/auth.js';
import { switchView } from './core/router.js';

// Import Research plugin modules (but don't initialize them here)
import { checkEngineStatus } from './plugins/research/dashboard.js';


// --- Polling Logic ---
let pollInterval = null;
function startPolling() {
    if (pollInterval) clearInterval(pollInterval);
    pollInterval = setInterval(() => {
        const appView = document.getElementById('view-app');
        if (appView && !appView.classList.contains('hide')) {
            checkEngineStatus();
        }
    }, 8000);
}

// --- Bootstrap ---
async function bootstrap() {
    console.log('[SRO] Initializing Senior-Friendly Intelligence Platform...');

    if (window.feather) feather.replace();
    const overlay = document.getElementById('init-overlay');

    // Check for existing session
    const savedUser = localStorage.getItem('sro_user');
    if (savedUser) {
        try {
            state.currentUser = JSON.parse(savedUser);
            console.log('[SRO] Session recovered for:', state.currentUser.username);
        } catch (error) {
            console.error('Error parsing saved user:', error);
            localStorage.removeItem('sro_user');
            switchView('view-login');
            return;
        }

        // Initialize the app and load the first project
        try {
            const projects = await initProjects();
            const sidebarList = document.getElementById('sidebar-list');
            if (sidebarList) {
                sidebarList.innerHTML = ''; // Clear existing content
            }
            renderSidebar(projects);
        } catch (error) {
            console.error("Failed to initialize projects:", error);
            // Handle the error appropriately, e.g., display an error message to the user
        }

        if (overlay) {
            overlay.classList.add('hide');
            console.log('[SRO] System Ready and Optimized for Researchers.');
        }
    } else {
        switchView('view-login');
    }

    startPolling();
}

// Attach functions to window object
window.handleLogin = handleLogin;
window.logout = () => {
    alert('Logging out...');
    localStorage.clear();
    sessionStorage.clear();
    window.location.href = '/';
}

// Function to switch between pages
function switchPage(pageId) {
    const pages = ['page-overview', 'page-vault', 'page-chat'];
    pages.forEach(id => {
        const page = document.getElementById(id);
        if (page) {
            page.classList.add('hidden');
        }
    });

    const selectedPage = document.getElementById(pageId);
    if (selectedPage) {
        selectedPage.classList.remove('hidden');
    }

    // Update active state on menu buttons (example IDs: nav-overview, nav-vault, nav-chat)
    const navButtons = ['nav-overview', 'nav-vault', 'nav-chat'];
    navButtons.forEach(id => {
        const button = document.getElementById(id);
        if (button) {
            button.classList.remove('active'); // Remove 'active' class from all buttons
        }
    });

    const selectedButton = document.getElementById(`nav-${pageId.split('-')[1]}`); // Extract page name from ID
    if (selectedButton) {
        selectedButton.classList.add('active'); // Add 'active' class to the selected button
    }
}

// Attach event listeners to menu buttons
document.addEventListener('DOMContentLoaded', () => {
    const overviewButton = document.getElementById('nav-overview');
    const vaultButton = document.getElementById('nav-vault');
    const chatButton = document.getElementById('nav-chat');

    if (overviewButton) {
        overviewButton.addEventListener('click', () => switchPage('page-overview'));
    }
    if (vaultButton) {
        vaultButton.addEventListener('click', () => switchPage('page-vault'));
    }
    if (chatButton) {
        chatButton.addEventListener('click', () => switchPage('page-chat'));
    }
});

// Attach functions to window object
window.initProjects = initProjects;

// Execute bootstrap
bootstrap();
