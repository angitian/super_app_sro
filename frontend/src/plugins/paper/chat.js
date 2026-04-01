// frontend/src/plugins/paper/chat.js

import { API } from '../../core/api.js';

let selectedSources = new Set();
let currentThread = null;
let chatHistory = [];

export async function initChat() {
    const chatContainer = document.getElementById('chat-container');
    if (!chatContainer) return;

    chatContainer.innerHTML = `
        <div class="flex flex-col h-full">
            
            <div class="bg-white border-b p-4">
                <h2 class="text-lg font-semibold">Research Chat</h2>
                <div class="flex items-center gap-4 mt-2">
                    <label class="text-sm font-medium">Depth Mode:</label>
                    <select id="depth-selector" class="border rounded px-2 py-1 text-sm">
                        <option value="quick">Quick (Abstracts)</option>
                        <option value="balanced" selected>Balanced (30 Chunks)</option>
                        <option value="deep">Deep (All Content)</option>
                    </select>
                    <span id="source-count" class="text-sm text-gray-500">0 sources selected</span>
                </div>
            </div>

            
            <div id="chat-messages" class="flex-1 overflow-y-auto p-4 space-y-4">
                <div class="text-gray-500 text-center">Select sources and start chatting</div>
            </div>

            
            <div class="border-t p-4">
                <div class="flex gap-2">
                    <input 
                        type="text" 
                        id="chat-input" 
                        placeholder="Ask about your research..." 
                        class="flex-1 border rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                        disabled
                    >
                    <button 
                        id="send-button" 
                        class="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600 disabled:bg-gray-300"
                        disabled
                    >
                        Send
                    </button>
                </div>
            </div>
        </div>
    `;

    // Event listeners
    const sendButton = document.getElementById('send-button');
    const chatInput = document.getElementById('chat-input');
    
    sendButton.addEventListener('click', sendMessage);
    chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendMessage();
    });

    // Listen for source selection events
    window.addEventListener('sourcesSelected', handleSourcesSelected);
}

function handleSourcesSelected(event) {
    selectedSources = new Set(event.detail.sourceIds);
    updateSourceCount();
    updateChatInputState();
}

function updateSourceCount() {
    const countElement = document.getElementById('source-count');
    countElement.textContent = `${selectedSources.size} source${selectedSources.size !== 1 ? 's' : ''} selected`;
}

function updateChatInputState() {
    const chatInput = document.getElementById('chat-input');
    const sendButton = document.getElementById('send-button');
    
    const hasSources = selectedSources.size > 0;
    chatInput.disabled = !hasSources;
    sendButton.disabled = !hasSources;
    
    if (hasSources) {
        chatInput.placeholder = "Ask about your selected research...";
    } else {
        chatInput.placeholder = "Select sources to start chatting...";
    }
}

async function sendMessage() {
    const chatInput = document.getElementById('chat-input');
    const sendButton = document.getElementById('send-button');
    const message = chatInput.value.trim();
    
    if (!message || selectedSources.size === 0) return;
    
    // Disable input while processing
    chatInput.disabled = true;
    sendButton.disabled = true;
    sendButton.textContent = 'Sending...';
    
    // Add user message to chat
    addMessage('user', message);
    chatInput.value = '';
    
    try {
        const depth = document.getElementById('depth-selector').value;
        
        const response = await API.post('/api/research/chat/ask', {
            message: message,
            project_id: window.app.selectedProjectId || 1, 
            source_ids: Array.from(selectedSources),
            depth: depth,
            thread_id: currentThread
        });
        
        currentThread = response.thread_id;
        
        // Add AI response to chat
        addMessage('assistant', response.answer, response.citations);
        
        // Emit citation update event for bibliography
        if (response.citations && response.citations.length > 0) {
            window.dispatchEvent(new CustomEvent('citationsUpdated', {
                detail: {
                    citations: response.citations
                }
            }));
        }
        
    } catch (error) {
        console.error('Chat error:', error);
        addMessage('error', `Error: ${error.message || 'Failed to send message'}`);
    } finally {
        // Re-enable input
        chatInput.disabled = false;
        sendButton.disabled = false;
        sendButton.textContent = 'Send';
        updateChatInputState();
    }
}

function addMessage(role, content, citations = []) {
    const messagesContainer = document.getElementById('chat-messages');
    
    // Clear initial message if this is the first real message
    if (chatHistory.length === 0) {
        messagesContainer.innerHTML = '';
    }
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    
    const roleClass = role === 'user' ? 'bg-blue-100 ml-auto max-w-[70%]' : 
                     role === 'assistant' ? 'bg-gray-100 mr-auto max-w-[80%]' :
                     'bg-red-100 mx-auto max-w-[80%]';
    
    const roleLabel = role === 'user' ? 'You' : 
                     role === 'assistant' ? 'Assistant' : 'Error';
    
    // Process content to add citation links
    let processedContent = content;
    if (citations.length > 0) {
        processedContent = addCitationLinks(content, citations);
    }
    
    messageDiv.innerHTML = `
        <div class="${roleClass} rounded-lg p-3">
            <div class="font-semibold text-sm mb-1">${roleLabel}</div>
            <div class="text-sm">${processedContent}</div>
            ${citations.length > 0 ? `
                <div class="mt-2 pt-2 border-t border-gray-300">
                    <div class="text-xs text-gray-500">Citations: ${citations.map(c => `[${c.ref_id}]`).join(', ')}</div>
                </div>
            ` : ''}
        </div>
    `;
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    
    chatHistory.push({ role, content, citations });
}

function addCitationLinks(content, citations) {
    // Replace citation numbers [1], [2] with interactive badge components
    let processedContent = content;
    
    citations.forEach(citation => {
        const regex = new RegExp(`\\[${citation.ref_id}\\]`, 'g');
        processedContent = processedContent.replace(regex, 
            `<span class="citation-badge interactive-citation-badge" 
                   data-citation-id="${citation.ref_id}" 
                   data-source-id="${citation.source_id}"
                   data-chunk-id="${citation.chunk_id}"
                   data-preview="${encodeURIComponent(citation.preview_text)}"
                   data-page-number="${citation.page_number || ''}"
                   data-chunk-index="${citation.chunk_index || ''}"
                   title="คลิกเพื่อดูรายละเอียด > Hover เพื่อดูตัวอย่าง">[${citation.ref_id}]</span>`
        );
    });
    
    return processedContent;
}

// Citation hover and click functionality
document.addEventListener('mouseover', (e) => {
    if (e.target.classList.contains('citation-badge')) {
        showCitationTooltip(e.target);
    }
});

document.addEventListener('mouseout', (e) => {
    if (e.target.classList.contains('citation-badge')) {
        hideCitationTooltip();
    }
});

document.addEventListener('click', (e) => {
    if (e.target.classList.contains('citation-badge')) {
        e.preventDefault();
        highlightSourceCard(e.target);
    }
});

function showCitationTooltip(element) {
    const preview = decodeURIComponent(element.dataset.preview);
    const citationId = element.dataset.citationId;
    const pageNumber = element.dataset.pageNumber;
    const chunkIndex = element.dataset.chunkIndex;
    
    // Remove existing tooltip
    hideCitationTooltip();
    
    const tooltip = document.createElement('div');
    tooltip.id = 'citation-tooltip';
    tooltip.className = 'citation-tooltip';
    
    // Build location info
    let locationInfo = '';
    if (pageNumber) {
        locationInfo = `<div class="citation-location">หน้า ${pageNumber}</div>`;
    } else if (chunkIndex) {
        locationInfo = `<div class="citation-location">Chunk #${chunkIndex}</div>`;
    }
    
    tooltip.innerHTML = `
        <div class="citation-tooltip-header">หลักฐานจากเอกสาร [${citationId}]</div>
        ${locationInfo}
        <div class="citation-tooltip-content">${preview}</div>
    `;
    
    // Position tooltip
    const rect = element.getBoundingClientRect();
    tooltip.style.position = 'fixed';
    tooltip.style.left = rect.left + 'px';
    tooltip.style.top = (rect.bottom + 5) + 'px';
    tooltip.style.zIndex = '1000';
    
    document.body.appendChild(tooltip);
    
    // Adjust position if tooltip goes off screen
    const tooltipRect = tooltip.getBoundingClientRect();
    if (tooltipRect.right > window.innerWidth) {
        tooltip.style.left = (rect.right - tooltipRect.width) + 'px';
    }
    if (tooltipRect.bottom > window.innerHeight) {
        tooltip.style.top = (rect.top - tooltipRect.height - 5) + 'px';
    }
}

function hideCitationTooltip() {
    const existingTooltip = document.getElementById('citation-tooltip');
    if (existingTooltip) {
        existingTooltip.remove();
    }
}

function highlightSourceCard(badgeElement) {
    const sourceId = parseInt(badgeElement.dataset.sourceId);
    const citationId = badgeElement.dataset.citationId;
    
    // Emit event to bibliography component
    window.dispatchEvent(new CustomEvent('highlightCitationSource', {
        detail: {
            sourceId: sourceId,
            citationId: citationId,
            scrollToCard: true
        }
    }));
    
    // Visual feedback on badge click
    badgeElement.style.transform = 'scale(0.95)';
    setTimeout(() => {
        badgeElement.style.transform = '';
    }, 150);
}

// Export for use in other modules
export { currentThread, selectedSources };

