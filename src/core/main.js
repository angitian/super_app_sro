import { ProjectService } from './services/project.js';

class WorkbenchApp {
    constructor() {
        this.plugins = [];
        this.projects = [];
        this.projectService = new ProjectService();
    }

    async initialize() {
        try {
            // Fetch projects for user ID 1
            this.projects = await this.projectService.getProjects(1);
            console.log('Projects loaded:', this.projects);

            // Initialize plugins (example)
            // this.registerPlugin(new DashboardPlugin());
            // this.registerPlugin(new ChatPlugin());
            this.render();
        } catch (error) {
            console.error('Failed to initialize WorkbenchApp:', error);
        }
    }

    registerPlugin(plugin) {
        this.plugins.push(plugin);
        plugin.onRegister(this);
    }

    render() {
        // Render the base layout
        document.getElementById('sidebar').innerHTML = this.renderSidebar();
        document.getElementById('workspace').innerHTML = this.renderWorkspace();
        document.getElementById('intelligence-panel').innerHTML = this.renderIntelligencePanel();
    }

    renderSidebar() {
        return `<div>Sidebar Content</div>`;
    }

    renderWorkspace() {
        return `<div>Workspace Content</div>`;
    }

    renderIntelligencePanel() {
        return `<div>Intelligence Panel Content</div>`;
    }
}

const app = new WorkbenchApp();
app.initialize();
```
