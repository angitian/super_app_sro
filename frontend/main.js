import { API } from './src/core/api.js';
import { AuthPage } from './src/pages/auth.js';
import { PluginSelectionPage } from './src/pages/plugin-selection.js';
import { DashboardPage } from './src/pages/dashboard.js';
import { ResearchPage } from './src/pages/research.js';
import { KruPlugin } from './src/plugins/kru/index.js';
import { AdminDashboardPage } from './src/pages/admin-dashboard.js';
import { TasksPage } from './src/pages/tasks.js';

class App {
    constructor() {
        if (window.instance) return window.instance;
        window.instance = this;

        this.content = document.getElementById('app-content');
        this.user = JSON.parse(localStorage.getItem("sro_user")) || null;
        this.selectedProjectId = localStorage.getItem("selected_project_id") || null;
        this.currentPage = null;
    }

    setSelectedProject(projectId) {
        this.selectedProjectId = projectId;
        if (projectId) {
            localStorage.setItem("selected_project_id", projectId);
        } else {
            localStorage.removeItem("selected_project_id");
        }
        
        // Emit event for plugins to react
        window.dispatchEvent(new CustomEvent('projectChanged', { detail: { projectId } }));
    }

    async init() {
        console.log("SRO OS Starting...");
        console.log("User:", this.user);
        
        window.addEventListener('popstate', () => this.route());
        this.route();
    }

    setUser(user) {
        this.user = user;
        if (user) {
            localStorage.setItem('sro_user', JSON.stringify(user));
        } else {
            localStorage.removeItem('sro_user');
        }
    }

    async route() {
        if (!this.user) {
            this.renderPage('auth');
            return;
        }

        const path = window.location.hash.replace('#', '') || 'plugins';
        console.log(`[App] Routing to: ${path}`);
        
        if (path === 'plugins') {
            this.renderPage('selection');
        } else if (path === 'paper' || path === 'research') {
            console.log(`[App] Mapping ${path} to research page`);
            this.renderPage('research');
        } else if (path === 'kru') {
            this.renderPage('kru');
        } else if (path === 'tasks') {
            this.renderPage('tasks');
        } else if (path === 'manage') {
            this.renderPage('manage');
        } else if (path === 'dashboard') {
            this.renderPage('dashboard');
        } else if (path === 'admin') {
            this.renderPage('admin');
        } else {
            console.warn(`[App] Unknown path: ${path}, defaulting to selection`);
            this.renderPage('selection');
        }
    }

    async renderPage(pageId) {
        console.log(`[App] Rendering page: ${pageId}`);
        let pageElement;
        this.currentPage = null;

        try {
            switch (pageId) {
                case 'auth':
                    pageElement = await new AuthPage(this).render();
                    break;
                case 'selection':
                    pageElement = await new PluginSelectionPage(this).render();
                    break;
                case 'dashboard':
                    this.currentPage = new DashboardPage(this);
                    pageElement = await this.currentPage.render();
                    break;
                case 'tasks':
                    pageElement = await new TasksPage().render();
                    break;
                case 'paper':
                case 'research':
                    this.currentPage = new ResearchPage(this);
                    pageElement = await this.currentPage.render();
                    break;
                case 'kru':
                    this.currentPage = new KruPlugin(this);
                    pageElement = await this.currentPage.render();
                    break;
                case 'manage':
                    const { ManageProjectsPage } = await import('./src/pages/manage-projects.js');
                    this.currentPage = new ManageProjectsPage(this);
                    pageElement = await this.currentPage.render();
                    break;
                case 'admin':
                    this.currentPage = new AdminDashboardPage(this);
                    pageElement = await this.currentPage.render();
                    break;
            }

            if (pageElement) {
                this.content.innerHTML = '';
                this.content.appendChild(pageElement);
            }

            if (window.initIcons) window.initIcons();
        } catch (error) {
            console.error(`Error rendering page ${pageId}:`, error);
            this.content.innerHTML = `
                <div class="flex items-center justify-center h-full">
                    <div class="text-center p-8 bg-white rounded-lg shadow-md max-w-md">
                        <div class="text-red-500 mb-4 text-4xl">!</div>
                        <h2 class="text-xl font-bold mb-2">Error Loading Page</h2>
                        <p class="text-gray-600 mb-4">${error.message}</p>
                        <button onclick="window.location.hash='plugins'" class="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 transition">
                            Back to Home
                        </button>
                    </div>
                </div>
            `;
        }
    }

    navigate(path) {
        window.location.hash = path;
        this.route();
    }

    logout() {
        this.setUser(null);
        this.navigate('auth');
    }
}

const app = new App();
app.init();
window.app = app;

