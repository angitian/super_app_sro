/**
 * main.js
 * Application entry point. Imports all modules and wires them together.
 */

// Global Safety Timeout (Force hide overlay after 5 seconds)
setTimeout(() => {
    const overlay = document.getElementById('init-overlay');
    if (overlay) {
        overlay.style.opacity = '0';
        overlay.classList.add('hide');
        console.log('[SRO] Global Safety Timeout: Forced hide overlay.');
    }
}, 5000);

// Core modules
import { state } from './core/state.js';
import { handleLogin } from './core/auth.js';
import { initApp } from './core/projects.js';
import { switchView } from './core/router.js';
import './core/sidebar.js';
import './utils/ui.js';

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
        await initApp();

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

// Execute bootstrap
bootstrap();
