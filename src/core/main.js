import { ProjectService } from './services/project.js';
import { initProjects, renderSidebar } from './projects.js';
import { state } from './state.js';

class WorkbenchApp {
    constructor() {
        this.plugins = [];
        this.projects = [];
        this.projectService = new ProjectService();
    }

    async initialize() {
        try {
            // Fetch projects using the new projects.js
            this.projects = await initProjects();
            console.log('Projects loaded:', this.projects);

            // Render the sidebar with projects
            renderSidebar(this.projects);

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
