class WorkbenchApp {
    constructor() {
        this.projects = [];
    }

    async initialize() {
        try {
            const response = await fetch('/api/projects?user_id=1');
            this.projects = await response.json();
            this.render();
        } catch (error) {
            console.error('Failed to fetch projects:', error);
        }
    }

    render() {
        document.getElementById('sidebar').innerHTML = this.renderSidebar();
        document.getElementById('workspace').innerHTML = this.renderWorkspace();
        document.getElementById('intelligence-panel').innerHTML = this.renderIntelligencePanel();
    }

    renderSidebar() {
        // Render projects in the sidebar
        let sidebarContent = '<h3>Projects</h3><ul>';
        this.projects.forEach(project => {
            sidebarContent += `<li>${project.name}</li>`;
        });
        sidebarContent += '</ul>';
        return sidebarContent;
    }

    renderWorkspace() {
        return '<h2>Workspace</h2><p>Select a project to begin.</p>';
    }

    renderIntelligencePanel() {
        return '<h3>Intelligence Panel</h3><p>Project details and insights.</p>';
    }
}

const app = new WorkbenchApp();
app.initialize();
```
