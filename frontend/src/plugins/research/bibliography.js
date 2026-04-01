import { API } from '../../core/api.js';

let citations = [];
let papers = new Map(); // source_id -> paper info

export async function initBibliography() {
    console.log("bibliography.js: initBibliography started");
    const bibContainer = document.getElementById('bibliography-container');
    if (!bibContainer) return;

    bibContainer.innerHTML = `
        <div class="bg-white border-l border-t border-b rounded-l-xl shadow-xl overflow-hidden">
            <div class="p-3 border-b bg-slate-50 flex items-center justify-between">
                <div class="flex items-center gap-2">
                    <i data-lucide="library" class="w-4 h-4 text-indigo-500"></i>
                    <h3 class="font-bold text-xs text-slate-700 uppercase tracking-wider">รายการอ้างอิง (Bibliography)</h3>
                </div>
                <button id="toggle-bibliography" class="p-1 hover:bg-slate-200 rounded-lg transition-colors text-slate-400">
                    <i data-lucide="chevron-down" id="bib-toggle-icon" class="w-4 h-4"></i>
                </button>
            </div>
            <div id="bibliography-content" class="max-h-80 overflow-y-auto custom-scrollbar">
                <div class="p-6 text-center text-slate-400 italic text-xs">
                    ยังไม่มีรายการอ้างอิงในขณะนี้
                </div>
            </div>
        </div>
    `;

    if (window.lucide) window.lucide.createIcons();

    // Toggle functionality
    document.getElementById('toggle-bibliography').addEventListener('click', toggleBibliography);
    
    // Listen for citation updates
    window.addEventListener('citationsUpdated', handleCitationsUpdate);
    
    // Listen for citation highlighting from chat badges
    window.addEventListener('highlightCitationSource', handleCitationHighlight);
}

function toggleBibliography() {
    const content = document.getElementById('bibliography-content');
    const icon = document.getElementById('bib-toggle-icon');
    if (!content || !icon) return;
    
    if (content.style.display === 'none') {
        content.style.display = 'block';
        icon.style.transform = 'rotate(0deg)';
    } else {
        content.style.display = 'none';
        icon.style.transform = 'rotate(-90deg)';
    }
}

async function handleCitationsUpdate(event) {
    console.log("bibliography.js: handleCitationsUpdate", event.detail.citations.length);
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
        const userId = window.app?.user?.id || 1;
        const result = await API.get(`/projects?user_id=${userId}`);
        
        if (result.status === 'success') {
            const projects = result.data || [];
            // We need to find the papers across all projects or just re-fetch tree if needed
            // For now, let's try getting all sources if we can or search through projects
            papers.clear();
            
            // To be more accurate, we should probably use /projects/tree which has sources
            const treeResult = await API.get(`/projects/tree?user_id=${userId}`);
            if (treeResult.status === 'success') {
                treeResult.data.forEach(project => {
                    project.sources.forEach(source => {
                        const sid = source.id ?? source.source_id;
                        if (sourceIds.includes(sid)) {
                            papers.set(sid, {
                                id: sid,
                                title: source.ai_title || source.name || source.filename || 'Untitled',
                                authors: source.ai_authors || 'Unknown Authors',
                                year: source.ai_year || 'Unknown Year',
                                filename: source.filename
                            });
                        }
                    });
                });
            }
        }
    } catch (error) {
        console.error('Error fetching paper info:', error);
    }
}

function updateBibliographyDisplay() {
    const content = document.getElementById('bibliography-content');
    if (!content) return;
    
    if (citations.length === 0) {
        content.innerHTML = `
            <div class="p-6 text-center text-slate-400 italic text-xs">
                ยังไม่มีรายการอ้างอิงในขณะนี้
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
                    <div class="evidence-citation-numbers">[${refNumber}]</div>
                    <div class="evidence-card-title">${paper.title}</div>
                    <div class="evidence-card-authors">${paper.authors} (${paper.year})</div>
                    ${locationInfo ? `<div class="evidence-location">${locationInfo}</div>` : ''}
                </div>
                
                ${primaryQuote ? `
                    <div class="evidence-context">
                        <div class="evidence-context-label">ข้อความอ้างอิง (Context Quote):</div>
                        <div class="evidence-context-text">"${primaryQuote}"</div>
                    </div>
                ` : ''}
                
                    <div class="evidence-card-actions">
                        <button 
                            onclick="viewPaperDetails(${sourceId})" 
                            class="evidence-action-btn primary bg-indigo-50 text-indigo-600 hover:bg-indigo-100 px-3 py-1.5 rounded-lg text-xs font-bold transition-colors"
                            title="View full paper details"
                        >
                            ดูรายละเอียด
                        </button>
                        <button 
                            onclick="openSourceFile(${sourceId})" 
                            class="evidence-action-btn secondary bg-slate-100 text-slate-600 hover:bg-slate-200 px-3 py-1.5 rounded-lg text-xs font-bold transition-colors"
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
    console.log("bibliography.js: handleCitationHighlight", sourceId, citationId);
    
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
                        <h2 class="text-xl font-bold text-slate-800">${paper.title}</h2>
                        <button onclick="closePaperModal()" class="p-2 hover:bg-slate-100 rounded-full transition-colors text-slate-400">
                            <i data-lucide="x" class="w-6 h-6"></i>
                        </button>
                    </div>
                    <div class="space-y-4 text-sm text-slate-600">
                        <div class="bg-slate-50 p-4 rounded-xl space-y-2">
                            <div>
                                <span class="font-bold text-slate-500 uppercase text-[10px] tracking-wider block mb-1">ชื่อผู้แต่ง (Authors)</span>
                                <span class="text-slate-800 font-medium">${paper.authors}</span>
                            </div>
                            <div class="grid grid-cols-2 gap-4">
                                <div>
                                    <span class="font-bold text-slate-500 uppercase text-[10px] tracking-wider block mb-1">ปีที่พิมพ์ (Year)</span>
                                    <span class="text-slate-800 font-medium">${paper.year}</span>
                                </div>
                                <div>
                                    <span class="font-bold text-slate-500 uppercase text-[10px] tracking-wider block mb-1">ชื่อไฟล์ (Filename)</span>
                                    <span class="text-slate-800 font-medium truncate block" title="${paper.filename}">${paper.filename}</span>
                                </div>
                            </div>
                        </div>
                        <div class="border-t pt-4">
                            <span class="font-bold text-slate-500 uppercase text-[10px] tracking-wider block mb-1">Source ID</span>
                            <span class="font-mono text-xs bg-slate-100 px-2 py-1 rounded">${paper.id}</span>
                        </div>
                    </div>
                    <div class="mt-8 flex justify-end">
                        <button onclick="closePaperModal()" class="bg-indigo-600 text-white px-6 py-2.5 rounded-xl hover:bg-indigo-700 font-bold shadow-lg shadow-indigo-100 transition-all">
                            ปิดหน้าต่าง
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
