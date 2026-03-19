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
import { switchView, switchSubView } from './core/router.js';
import { handleLogin } from './core/auth.js';
import { initSelector, loadProjects } from './core/projects.js';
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

window.logout = () => {
    alert('กำลงออกจากระบบ...');
    localStorage.clear();
    sessionStorage.clear();
    window.location.href = '/';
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
            localStorage.removeItem('sro_user'); // Clear invalid session
            switchView('view-login');
            return; // Stop bootstrap
        }

        if (overlay) {
            overlay.classList.add('hide');
        }
        switchView('view-selector');
        try {
            await loadProjects();
        } catch (error) {
            console.error('Error loading projects after login:', error);
            // Handle the error gracefully, e.g., display an error message
        }
    } else {
        // Default to login view
        switchView('view-login');
    }

    startPolling();
}

// Execute bootstrap
bootstrap();

// --- ฟังก์ชันใหม่ที่เพิ่มเข้ามา ---
async function initEventListeners() {
    // 1. รอฟังเมื่อมีการเลือกโปรเจค
    document.addEventListener('projectSelected', () => {
        console.log("Event 'projectSelected' received. Setting up app view listeners...");

        // 2. เมื่อโปรเจคถูกเลือกแล้ว ให้ไปหาปุ่ม Chat และผูก Event ให้มัน
        const chatNav = document.querySelector('button[data-sub-view="chat"]');
        if (chatNav) {
            // ป้องกันการผูก Event ซ้ำซ้อน
            if (!chatNav.dataset.listenerAttached) {
                chatNav.addEventListener('click', (e) => {
                    e.preventDefault();
                    if (state.currentProject && state.currentProject.sources) {
                        populateSourceSelector(state.currentProject.sources);
                    }
                    switchSubView('chat');
                });
                chatNav.dataset.listenerAttached = 'true';
            }
        }

        // 3. เรียกใช้ฟังก์ชัน init อื่นๆ ที่จำเป็นหลังจากเลือกโปรเจคแล้ว
        initUpload();
        initChatEngine();
        loadPapers();
    });
}

// --- Project Creation ---
async function loadProjects() {
    console.log("--- Loading Projects Start ---");
    const overlay = document.getElementById('init-overlay');
    try {
        const res = await fetch(`/api/projects?user_id=${state.currentUser?.id || 1}`);
        const json = await res.json();
        const projects = json?.data?.data || json?.data || [];

        console.log("Projects received", projects);

        const projectCardsContainer = document.getElementById('project-cards-container');
        projectCardsContainer.innerHTML = ''; // Clear existing cards

        if (projects && projects.length > 0) {
            await initSelector();
        } else {
            switchView('view-selector'); // Show selector if no projects
        }
    } catch (error) {
        console.error("Error loading projects:", error);
        alert("Failed to load projects. Please try again.");
    } finally {
        if (overlay) {
            overlay.classList.add('hide');
            console.log('[SRO] System Ready and Optimized for Researchers.');
        }
    }
}

// Call loadProjects after successful login or session recovery
window.loadProjects = loadProjects;

async function createProject() {
    const projectName = document.getElementById('new-project-name').value;
    const projectObjective = document.getElementById('new-project-objective').value;

    if (!projectName) {
        alert('กรุณาระบุชื่อโปรเจกต์');
        return;
    }

    const userId = state.currentUser?.id || 1;

    try {
        const response = await fetch('/api/projects', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                user_id: userId,
                project_name: projectName,
                objective: projectObjective
            })
        });

        const data = await response.json();

        if (data.status === 'success') {
            alert('สร้างโปรเจกต์ใหม่สำเร็จ!');
            closeModal('modal-new-project');
            await loadProjects(); // Refresh project list
        } else {
            alert(`เกิดข้อผิดพลาดในการสร้างโปรเจกต์: ${data.detail || 'Unknown error'}`);
        }
    } catch (error) {
        console.error('สร้างโปรเจกต์ผิดพลาด:', error);
        alert('เกิดข้อผิดพลาดในการเชื่อมต่อกับเซิร์ฟเวอร์');
    }
}

function openChatView() {
    console.log("Opening chat view and populating sources...");
    // 1. เติมข้อมูลก่อน
    if (state.currentProject && state.currentProject.sources) {
        populateSourceSelector(state.currentProject.sources);
    }
    // 2. ค่อยสลับหน้าจอ
    switchSubView('chat');
}

// ทำให้ onclick ใน HTML สามารถเรียกใช้ฟังก์ชันนี้ได้
window.openChatView = openChatView;
window.createProject = createProject;

// Emergency Exit (Force hide overlay after 4 seconds)
setTimeout(() => {
    const overlay = document.getElementById('init-overlay');
    if (overlay && !overlay.classList.contains('hide')) {
        overlay.classList.add('hide');
        console.warn('[SRO] Emergency Exit: Forced hide overlay after 4 seconds.');
    }
}, 4000);

// Attach functions to window object
window.handleLogin = handleLogin;
window.logout = () => {
    alert('กำลงออกจากระบบ...');
    localStorage.clear();
    sessionStorage.clear();
    window.location.href = '/';
}
window.createProject = createProject;
window.openChatView = openChatView;
window.switchView = switchView;
window.switchSubView = switchSubView;

// Execute bootstrap
bootstrap();
