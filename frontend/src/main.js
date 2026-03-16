/**
 * main.js
 * Application entry point. Imports all modules and wires them together.
 */

// Core modules
import { state } from './core/state.js';
import { switchView, switchSubView } from './core/router.js';
import { handleLogin, logout } from './core/auth.js';
import { initSelector } from './core/projects.js';
import './core/sidebar.js'; // Attach sidebar listeners
import './utils/ui.js';     // Attach UI helpers

// Research plugin modules
import { checkEngineStatus } from './plugins/research/dashboard.js';
import { loadPapers, viewPaperDetail, deletePaper } from './plugins/research/papers.js';
import { initUpload } from './plugins/research/upload.js';
import { initChatEngine, populateSourceSelector } from './core/chat_engine.js';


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

    // Check for existing session
    const savedUser = localStorage.getItem('sro_user');
    if (savedUser) {
        try {
            state.currentUser = JSON.parse(savedUser);
            console.log(`[SRO] Session recovered for: ${state.currentUser.username}`);
            // If session recovered, skip login and go to selector
            await initSelector();
            switchView('view-selector');
        } catch (e) {
            localStorage.removeItem('sro_user');
            switchView('view-login');
        }
    } else {
        // Default to login view
        switchView('view-login');
    }

    startPolling();

    // Premium hide for initialization overlay
    const overlay = document.getElementById('init-overlay');
    if (overlay) {
        setTimeout(() => {
            overlay.style.opacity = '0';
            setTimeout(() => {
                overlay.classList.add('hide');
                console.log('[SRO] System Ready and Optimized for Researchers.');
            }, 800);
        }, 1000);
    }
}

// Execute bootstrap
bootstrap();
