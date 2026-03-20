export async function fetchAndRenderEntities() {
    // This function is no longer used.
    // Keeping it here for reference, but it will be removed in the future.
}

async function loadIntelligence(sourceId) {
    const extractionResults = document.getElementById('extraction-results');
    if (!extractionResults) {
        console.error("Extraction Results element not found in index.html");
        return;
    }

    extractionResults.innerHTML = '<h3>Extraction Results</h3><p>Loading...</p>';

    try {
        const response = await fetch(`/api/research/results?source_id=${sourceId}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();

        extractionResults.innerHTML = '<h3>Extraction Results</h3>';

        data.slice(0, 409).forEach(item => { // Limit to 409 items
            extractionResults.innerHTML += `
                <div class="rounded-lg shadow-md p-4 bg-white mb-4">
                    <h4 class="font-bold">${item.entityName}</h4>
                    <p class="text-sm text-gray-500">${item.entityType}</p>
                    <p>${item.content}</p>
                </div>
            `;
        });
    } catch (error) {
        console.error("Could not fetch and render insights:", error);
        extractionResults.innerHTML = `<p>Error loading data.</p>`;
    }
}
