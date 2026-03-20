export async function initProjects() {
    try {
        const response = await fetch('/api/projects?user_id=1');
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const projects = await response.json();
        return projects;
    } catch (error) {
        console.error("Could not fetch projects:", error);
        return [];
    }
}

export function renderSidebar(projects) {
    const sidebar = document.getElementById('sidebar');
    if (!sidebar) {
        console.error("Sidebar element not found in index.html");
        return;
    }

    sidebar.innerHTML = '<h3>Projects</h3><ul>'; // Clear existing content

    projects.forEach(project => {
        sidebar.innerHTML += `
            <li>
                <span>${project.name}</span>
                <span class="status">${project.status}</span>
            </li>
        `;
    });

    sidebar.innerHTML += '</ul>';
}
