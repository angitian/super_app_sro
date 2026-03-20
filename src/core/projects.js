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
            <li data-source-id="${project.id}">
                <span>${project.name}</span>
                <span class="status">${project.status}</span>
            </li>
        `;
    });

    sidebar.innerHTML += '</ul>';

    // Add event listeners to sidebar items
    const sidebarItems = sidebar.querySelectorAll('li');
    sidebarItems.forEach(item => {
        item.addEventListener('click', () => {
            const sourceId = item.dataset.sourceId;
            console.log('File clicked', sourceId);
            loadIntelligence(sourceId);

            // Remove active class from other items
            sidebarItems.forEach(otherItem => otherItem.classList.remove('active'));

            // Add active class to clicked item
            item.classList.add('active');
        });
    });
}

window.renderSidebar = renderSidebar;
