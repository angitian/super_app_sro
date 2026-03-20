export async function fetchAndRenderEntities() {
    const intelligencePanel = document.getElementById('intelligence-panel');
    if (!intelligencePanel) {
        console.error("Intelligence Panel element not found in index.html");
        return;
    }

    try {
        const response = await fetch('/api/research/results?project_id=1');
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();

        intelligencePanel.innerHTML = '<h3>Entities & Relationships</h3>'; // Clear existing content

        data.forEach(item => {
            intelligencePanel.innerHTML += `
                <div class="rounded-lg shadow-md p-4 bg-white">
                    <h4 class="font-bold">${item.entityName}</h4>
                    <p>${item.relationship}</p>
                </div>
            `;
        });
    } catch (error) {
        console.error("Could not fetch and render entities:", error);
        intelligencePanel.innerHTML = `<p>Error loading data.</p>`;
    }
}
