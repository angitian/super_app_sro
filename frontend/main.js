import { API } from './src/core/api.js';
import { AuthPage } from './src/pages/auth.js';
import { PluginSelectionPage } from './src/pages/plugin-selection.js';
import { DashboardPage } from './src/pages/dashboard.js';
import { PaperPlugin } from './src/plugins/paper/index.js';
import { KruPlugin } from './src/plugins/kru/index.js';
import { AdminDashboardPage } from './src/pages/admin-dashboard.js';

class App {
    constructor() {
        if (window.instance) return window.instance;
        window.instance = this;
        
        this.content = document.getElementById('app-content');
        this.user = JSON.parse(localStorage.getItem('sro_user')) || null;
        this.currentPage = null;
    }

    async init() {
        console.log("🚀 SRO OS Starting...");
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
        console.log('Route called with path:', path);

        if (path === 'plugins') {
            this.renderPage('selection');
        } else if (path === 'paper') {
            this.renderPage('paper');
        } else if (path === 'kru') {
            this.renderPage('kru');
        } else if (path === 'manage') {
            this.renderPage('manage');
        } else if (path === 'admin') {
            this.renderPage('admin');
        } else {
            this.renderPage('selection');
        }
    }

    async renderPage(pageId) {
        let pageElement;
        let pageInstance;

        switch (pageId) {
            case 'auth':
                pageInstance = new AuthPage(this);
                pageElement = await pageInstance.render();
                break;
            case 'selection':
                pageInstance = new PluginSelectionPage(this);
                pageElement = await pageInstance.render();
                break;
            case 'dashboard':
                pageInstance = new DashboardPage(this);
                pageElement = await pageInstance.render();
                break;
            case 'paper':
                pageInstance = new PaperPlugin(this);
                pageElement = await pageInstance.render();
                break;
            case 'kru':
                pageInstance = new KruPlugin(this);
                pageElement = await pageInstance.render();
                break;
            case 'manage':
                const { ManageProjectsPage } = await import('./src/pages/manage-projects.js');
                pageInstance = new ManageProjectsPage(this);
                pageElement = await pageInstance.render();
                break;
            case 'admin':
                pageInstance = new AdminDashboardPage(this);
                pageElement = await pageInstance.render();
                break;
        }

        if (pageElement) {
            this.content.innerHTML = '';
            this.content.appendChild(pageElement);
        }

        if (pageInstance) {
            this.currentPage = pageInstance;
        }

        if (window.initIcons) window.initIcons();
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
window.app = app; // Make it global for easy access
app.init();