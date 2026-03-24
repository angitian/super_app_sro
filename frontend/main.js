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
        
        if (path === 'plugins') {
            this.renderPage('selection');
        } else if (path === 'paper') {
            this.renderPage('paper');
        } else if (path === 'kru') {
            this.renderPage('kru');
        } else if (path === 'manage') {
            this.renderPage('manage');
        } else {
            this.renderPage('selection');
        }
    }

    async renderPage(pageId) {
        let pageElement;
        
        switch (pageId) {
            case 'auth':
                pageElement = await new AuthPage(this).render();
                break;
            case 'selection':
                pageElement = await new PluginSelectionPage(this).render();
                break;
            case 'dashboard':
                pageElement = await new DashboardPage(this).render();
                break;
            case 'paper':
                pageElement = await new PaperPlugin(this).render();
                break;
            case 'kru':
                pageElement = await new KruPlugin(this).render();
                break;
            case 'manage':
                const { ManageProjectsPage } = await import('./src/pages/manage-projects.js');
                pageElement = await new ManageProjectsPage(this).render();
                break;
            case 'admin':
                pageElement = await new AdminDashboardPage(this).render();
                break;
        }

        if (pageElement) {
            this.content.innerHTML = ''; 
            this.content.appendChild(pageElement);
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