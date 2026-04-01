// frontend/src/plugins/research/bibliography.js

let citations = [];
let papers = new Map(); // source_id -> paper info

export async function initBibliography() {
    const bibContainer = document.getElementById('bibliography-container');
    if (!bibContainer) return;

    bibContainer.innerHTML = `
        <div class="bg-white border-l border-t border-b rounded-l-lg shadow-lg">
            <div class="p-3 border-b bg-gray-50">
                <div class="flex items-center justify-between">
                    <h3 class="font-semibold text-sm">Bibliography</h3>
                    <button id="toggle-bibliography" class="text-gray-500 hover:text-gray-700">
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path>
                        </svg>
                    </button>
                </div>
            </div>
            <div id="bibliography-content" class="max-h-60 overflow-y-auto">
                <div class="p-3 text-sm text-gray-500">
                    No citations available yet
                </div>
            </div>
        </div>
    `;

    // Toggle functionality
    document.getElementById('toggle-bibliography').addEventListener('click', toggleBibliography);
    
    // Listen for citation updates
    window.addEventListener('citationsUpdated', handleCitationsUpdate);
    
    // Listen for citation highlighting from chat badges
    window.addEventListener('highlightCitationSource', handleCitationHighlight);
}

function toggleBibliography() {
    const content = document.getElementById('bibliography-content');
    const button = document.getElementById('toggle-bibliography');
    
    if (content.style.display === 'none') {
        content.style.display = 'block';
        button.innerHTML = `
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path>
            </svg>
        `;
    } else {
        content.style.display = 'none';
        button.innerHTML = `
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path>
            </svg>
        `;
    }
}

async function handleCitationsUpdate(event) {
    citations = event.detail.citations;
    const sourceIds = [...new Set(citations.map(c => c.source_id))];
    
    // Fetch paper information for all cited sources
    await fetchPaperInfo(sourceIds);
    
    // Update bibliography display
    updateBibliographyDisplay();
}

async function fetchPaperInfo(sourceIds) {
    if (sourceIds.length === 0) return;
    
    try {
        // Use dynamic user_id from the app state
        const userId = window.app?.user?.id || 1;
        const response = await fetch(`/api/projects?user_id=${userId}`);
        const sources = await response.json();
        
        papers.clear();
        sources.forEach(source => {
            if (sourceIds.includes(source.id)) {
                papers.set(source.id, {
                    id: source.id,
                    title: source.ai_title || source.name || source.filename || 'Untitled',
                    authors: source.ai_authors || 'Unknown Authors',
                    year: source.ai_year || 'Unknown Year',
                    filename: source.filename
                });
            }
        });
    } catch (error) {
        console.error('Error fetching paper info:', error);
    }
}

function updateBibliographyDisplay() {
    const content = document.getElementById('bibliography-content');
    
    if (citations.length === 0) {
        content.innerHTML = `
            <div class="p-3 text-sm text-gray-500">
                No citations available yet
            </div>
        `;
        return;
    }
    
    // Group citations by source and create evidence cards
    const sourceGroups = new Map();
    citations.forEach(citation => {
        if (!sourceGroups.has(citation.source_id)) {
            sourceGroups.set(citation.source_id, []);
        }
        sourceGroups.get(citation.source_id).push(citation);
    });
    
    let bibHTML = '<div class="p-3 space-y-3">';
    
    let refNumber = 1;
    sourceGroups.forEach((sourceCitations, sourceId) => {
        const paper = papers.get(sourceId);
        if (!paper) return;
        
        const citationNumbers = sourceCitations.map(c => c.ref_id).sort((a, b) => a - b);
        
        // Get unique context quotes from citations
        const contextQuotes = [...new Set(sourceCitations.map(c => c.preview_text).filter(text => text && text.trim()))];
        const primaryQuote = contextQuotes[0] || '';
        
        // Build location info
        const pageNumbers = [...new Set(sourceCitations.map(c => c.page_number).filter(p => p))];
        const chunkIndexes = [...new Set(sourceCitations.map(c => c.chunk_index).filter(i => i !== null && i !== undefined))];
        
        let locationInfo = '';
        if (pageNumbers.length > 0) {
            locationInfo = `หน้า ${pageNumbers.sort((a, b) => a - b).join(', ')}`;
        } else if (chunkIndexes.length > 0) {
            locationInfo = `Chunk #${chunkIndexes.sort((a, b) => a - b).join(', #')}`;
        }
        
        bibHTML += `
            <div class="evidence-card" data-source-id="${sourceId}">
                <div class="evidence-card-header">
                    <div class="evidence-citation-numbers">[${citationNumbers.join(', ')}]</div>
                    <div class="evidence-card-title">${paper.title}</div>
                    <div class="evidence-card-authors">${paper.authors} (${paper.year})</div>
                    ${locationInfo ? `<div class="evidence-location">${locationInfo}</div>` : ''}
                </div>
                
                ${primaryQuote ? `
                    <div class="evidence-context">
                        <div class="evidence-context-label">Context Quote:</div>
                        <div class="evidence-context-text">"${primaryQuote}"</div>
                    </div>
                ` : ''}
                
                <div class="evidence-card-actions">
                    <button 
                        onclick="viewPaperDetails(${sourceId})" 
                        class="evidence-action-btn primary"
                        title="View full paper details"
                    >
                        ดูรายละเอียด
                    </button>
                    <button 
                        onclick="openSourceFile(${sourceId})" 
                        class="evidence-action-btn secondary"
                        title="Open source file"
                    >
                        เปิดไฟล์ต้นฉบับ
                    </button>
                </div>
            </div>
        `;
        refNumber++;
    });
    
    bibHTML += '</div>';
    content.innerHTML = bibHTML;
}

function handleCitationHighlight(event) {
    const { sourceId, citationId, scrollToCard } = event.detail;
    
    // Remove previous highlights
    document.querySelectorAll('.evidence-card').forEach(card => {
        card.classList.remove('evidence-card-highlighted');
    });
    
    // Find and highlight the target card
    const targetCard = document.querySelector(`.evidence-card[data-source-id="${sourceId}"]`);
    if (targetCard) {
        targetCard.classList.add('evidence-card-highlighted');
        
        // Scroll to the card if requested
        if (scrollToCard) {
            const bibliographyContent = document.getElementById('bibliography-content');
            bibliographyContent.scrollTop = targetCard.offsetTop - bibliographyContent.offsetTop - 20;
            
            // Ensure bibliography is expanded
            const content = document.getElementById('bibliography-content');
            if (content.style.display === 'none') {
                toggleBibliography();
            }
        }
        
        // Remove highlight after 3 seconds
        setTimeout(() => {
            targetCard.classList.remove('evidence-card-highlighted');
        }, 3000);
    }
}

// Global function for button onclick
window.viewPaperDetails = async function(sourceId) {
    const paper = papers.get(sourceId);
    if (!paper) return;
    
    // Create modal or navigate to paper details
    showPaperModal(paper);
};

// Global function for opening source files
window.openSourceFile = async function(sourceId) {
    const paper = papers.get(sourceId);
    if (!paper) return;
    
    try {
        // For now, try to open the file directly
        // In a real implementation, this would open the PDF at the specific page
        if (paper.filename) {
            // Create a simple file opener - this could be enhanced to open PDF viewers
            alert(`จะเปิดไฟล์: ${paper.filename}\nในอนาคตจะเปิด PDF ไปยังหน้าที่อ้างอิงโดยตรง`);
        } else {
            alert('ไม่พบข้อมูลไฟล์สำหรับเปิด');
        }
    } catch (error) {
        console.error('Error opening source file:', error);
        alert('เกิดข้อผิดพลาดในการเปิดไฟล์');
    }
};

function showPaperModal(paper) {
    // Remove existing modal if any
    const existingModal = document.getElementById('paper-modal');
    if (existingModal) {
        existingModal.remove();
    }
    
    const modal = document.createElement('div');
    modal.id = 'paper-modal';
    modal.className = 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50';
    modal.innerHTML = `
        <div class="bg-white rounded-lg shadow-xl max-w-2xl w-full mx-4 max-h-[80vh] overflow-y-auto">
            <div class="p-6">
                <div class="flex justify-between items-start mb-4">
                    <h2 class="text-xl font-bold">${paper.title}</h2>
                    <button onclick="closePaperModal()" class="text-gray-500 hover:text-gray-700">
                        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                        </svg>
                    </button>
                </div>
                <div class="space-y-3">
                    <div>
                        <span class="font-semibold">Authors:</span> ${paper.authors}
                    </div>
                    <div>
                        <span class="font-semibold">Year:</span> ${paper.year}
                    </div>
                    <div>
                        <span class="font-semibold">Filename:</span> ${paper.filename}
                    </div>
                    <div>
                        <span class="font-semibold">Source ID:</span> ${paper.id}
                    </div>
                </div>
                <div class="mt-6 flex justify-end">
                    <button onclick="closePaperModal()" class="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600">
                        Close
                    </button>
                </div>
            </div>
        </div>
    `;
    
    document.body.appendChild(modal);
}

// Global function for modal close
window.closePaperModal = function() {
    const modal = document.getElementById('paper-modal');
    if (modal) {
        modal.remove();
    }
};

// Export for use in other modules
export { updateBibliographyDisplay };
