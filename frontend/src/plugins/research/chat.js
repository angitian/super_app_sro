// frontend/src/plugins/research/chat.js

import { API } from '../../core/api.js';

let selectedSources = new Set();
let currentThread = null;
let chatHistory = [];

export async function initChat() {
    console.log("chat.js: initChat started");
    const chatContainer = document.getElementById('chat-container');
    if (!chatContainer) return;

    chatContainer.innerHTML = `
        <div class="flex flex-col h-full bg-white">
            
            <div class="bg-white border-b p-4 flex items-center justify-between shadow-sm">
                <div class="flex flex-col">
                    <h2 class="text-lg font-bold text-slate-800">แชทกับงานวิจัย (Research Chat)</h2>
                    <span id="source-count" class="text-xs text-slate-500 font-medium">ยังไม่ได้เลือกไฟล์</span>
                </div>
                <div class="flex items-center gap-3">
                    <label class="text-xs font-semibold text-slate-500 uppercase tracking-wider">โหมดความลึก:</label>
                    <select id="depth-selector" class="border border-slate-200 rounded-lg px-2 py-1.5 text-xs focus:ring-2 focus:ring-indigo-500 outline-none bg-slate-50 font-medium">
                        <option value="quick">ด่วน (Quick - สรุปบทคัดย่อ)</option>
                        <option value="balanced" selected>สมดุล (Balanced - 30 Chunks)</option>
                        <option value="deep">ละเอียด (Deep - ทั้งหมด)</option>
                    </select>
                </div>
            </div>

            
            <div id="chat-messages" class="flex-1 overflow-y-auto p-4 space-y-6 custom-scrollbar bg-slate-50/30">
                <div class="flex flex-col items-center justify-center h-full text-slate-400 space-y-4">
                    <div class="w-16 h-16 bg-white rounded-2xl shadow-sm flex items-center justify-center">
                        <i data-lucide="message-square" class="w-8 h-8 text-indigo-400"></i>
                    </div>
                    <p class="text-sm font-medium">กรุณาเลือกไฟล์จากแถบด้านข้างและเริ่มพิมพ์ข้อความเพื่อแชท</p>
                </div>
            </div>

            
            <div class="border-t p-4 bg-white">
                <div class="flex gap-2 bg-slate-100 p-1.5 rounded-xl border border-slate-200 focus-within:border-indigo-400 focus-within:ring-1 focus-within:ring-indigo-400 transition-all">
                    <input 
                        type="text" 
                        id="chat-input" 
                        placeholder="ถามคำถามเกี่ยวกับงานวิจัยที่เลือก..." 
                        class="flex-1 bg-transparent px-3 py-2 text-sm focus:outline-none text-slate-700"
                        disabled
                    >
                    <button 
                        id="send-button" 
                        class="bg-indigo-600 text-white px-5 py-2 rounded-lg hover:bg-indigo-700 disabled:bg-slate-300 disabled:cursor-not-allowed transition-all flex items-center gap-2 font-bold shadow-sm"
                        disabled
                    >
                        <span>ส่ง</span>
                        <i data-lucide="send" class="w-4 h-4"></i>
                    </button>
                </div>
                <div class="mt-2 text-[10px] text-slate-400 text-center">
                    AI อาจให้ข้อมูลที่คลาดเคลื่อน โปรดตรวจสอบข้อมูลจากเอกสารอ้างอิงทุกครั้ง
                </div>
            </div>
        </div>
    `;

    if (window.lucide) window.lucide.createIcons();

    // Event listeners
    const sendButton = document.getElementById('send-button');
    const chatInput = document.getElementById('chat-input');
    
    sendButton.addEventListener('click', sendMessage);
    chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendMessage();
    });

    // Listen for events from sidebar
    window.addEventListener('sourcesSelected', handleSourcesSelected);
    window.addEventListener('loadChatThread', handleLoadChatThread);
    window.addEventListener('startNewChat', handleStartNewChat);
}

function handleLoadChatThread(event) {
    console.log("chat.js: handleLoadChatThread", event.detail.threadId);
    const { threadId, history, selectedSourceIds } = event.detail;
    currentThread = threadId;
    selectedSources = new Set(selectedSourceIds);
    chatHistory = [];
    
    const messagesContainer = document.getElementById('chat-messages');
    messagesContainer.innerHTML = '';
    
    const allCitations = [];
    
    if (history && history.length > 0) {
        history.forEach(msg => {
            // Check if references are present (stored as references_json in DB)
            const citations = msg.references ? JSON.parse(msg.references) : [];
            if (citations.length > 0) {
                allCitations.push(...citations);
            }
            addMessage(msg.role, msg.content, citations, false); // false = don't push to history again
        });
        
        // Update bibliography with all citations from history
        if (allCitations.length > 0) {
            window.dispatchEvent(new CustomEvent('citationsUpdated', {
                detail: { citations: allCitations }
            }));
        }
    } else {
        messagesContainer.innerHTML = '<div class="text-gray-500 text-center">No messages in this chat yet</div>';
        // Clear bibliography
        window.dispatchEvent(new CustomEvent('citationsUpdated', {
            detail: { citations: [] }
        }));
    }
    
    updateSourceCount();
    updateChatInputState();
}

function handleStartNewChat() {
    console.log("chat.js: handleStartNewChat");
    currentThread = null;
    chatHistory = [];
    const messagesContainer = document.getElementById('chat-messages');
    messagesContainer.innerHTML = `
        <div class="flex flex-col items-center justify-center h-full text-slate-400 space-y-4">
            <div class="w-16 h-16 bg-white rounded-2xl shadow-sm flex items-center justify-center">
                <i data-lucide="message-square" class="w-8 h-8 text-indigo-400"></i>
            </div>
            <p class="text-sm font-medium">กรุณาเลือกไฟล์จากแถบด้านข้างและเริ่มพิมพ์ข้อความเพื่อแชท</p>
        </div>
    `;
    
    if (window.lucide) window.lucide.createIcons();
    updateSourceCount();
    updateChatInputState();
}

function handleSourcesSelected(event) {
    selectedSources = new Set(event.detail.sourceIds);
    updateSourceCount();
    updateChatInputState();
}

function updateSourceCount() {
    const countElement = document.getElementById('source-count');
    if (!countElement) return;
    const count = selectedSources.size;
    countElement.textContent = count === 0 ? 'ยังไม่ได้เลือกไฟล์' : `เลือกแล้ว ${count} ไฟล์ (Sources Selected)`;
}

function updateChatInputState() {
    const chatInput = document.getElementById('chat-input');
    const sendButton = document.getElementById('send-button');
    if (!chatInput || !sendButton) return;
    
    const hasSources = selectedSources.size > 0;
    chatInput.disabled = !hasSources;
    sendButton.disabled = !hasSources;
    
    if (hasSources) {
        chatInput.placeholder = "ถามคำถามเกี่ยวกับงานวิจัยที่เลือก...";
    } else {
        chatInput.placeholder = "กรุณาเลือกไฟล์ก่อนเริ่มแชท...";
    }
}

async function sendMessage() {
    console.log("chat.js: sendMessage started");
    const chatInput = document.getElementById('chat-input');
    const sendButton = document.getElementById('send-button');
    const message = chatInput.value.trim();
    
    if (!message || selectedSources.size === 0) return;
    
    // Debug: Log selected sources before sending
    console.log("🚀 [CHAT] Sending message with sources:");
    console.log("🚀 [CHAT] Selected sources:", Array.from(selectedSources));
    console.log("🚀 [CHAT] Source count:", selectedSources.size);
    console.log("🚀 [CHAT] Message:", message);
    
    // Disable input while processing
    chatInput.disabled = true;
    sendButton.disabled = true;
    const originalText = sendButton.innerHTML;
    sendButton.innerHTML = '<i data-lucide="loader-2" class="w-4 h-4 animate-spin"></i><span>กำลังส่ง...</span>';
    if (window.lucide) window.lucide.createIcons();
    
    // Add user message to chat
    addMessage('user', message);
    chatInput.value = '';
    
    try {
        const depth = document.getElementById('depth-selector').value;
        
        const isNewThread = !currentThread;
        const response = await API.post('/research/chat/ask', {
            message: message,
            project_id: window.app.selectedProjectId || 1, 
            source_ids: Array.from(selectedSources),
            depth: depth,
            thread_id: currentThread
        });
        
        // Debug: Log response
        console.log("🚀 [CHAT] Received response:");
        console.log("🚀 [CHAT] Response thread_id:", response.thread_id);
        console.log("🚀 [CHAT] Response citations count:", response.citations?.length || 0);
        console.log("🚀 [CHAT] Response citations:", response.citations);
        
        // Debug: Check citation data
        if (response.citations) {
            response.citations.forEach((citation, index) => {
                console.log(`🔍 [CITATION] Citation ${index + 1}:`, {
                    ref_id: citation.ref_id,
                    source_id: citation.source_id,
                    has_chunk_text: !!citation.chunk_text,
                    chunk_text_length: citation.chunk_text?.length || 0,
                    page_number: citation.page_number
                });
            });
        }
        
        currentThread = response.thread_id;

        // If this was a new thread, notify sidebar to refresh recent chats
        if (isNewThread) {
            window.dispatchEvent(new CustomEvent('chatThreadCreated', {
                detail: { threadId: currentThread, projectId: window.app.selectedProjectId || 1 }
            }));
        }
        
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
        addMessage('error', `เกิดข้อผิดพลาด: ${error.message || 'ไม่สามารถส่งข้อความได้'}`);
    } finally {
        // Re-enable input
        chatInput.disabled = false;
        sendButton.disabled = false;
        sendButton.innerHTML = `<span>ส่ง</span><i data-lucide="send" class="w-4 h-4"></i>`;
        if (window.lucide) window.lucide.createIcons();
        updateChatInputState();
    }
}

function addMessage(role, content, citations = [], updateHistory = true) {
    const messagesContainer = document.getElementById('chat-messages');
    
    // Clear initial message if this is the first real message
    if (chatHistory.length === 0 && updateHistory) {
        messagesContainer.innerHTML = '';
    }
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role} mb-4`;
    
    const roleClass = role === 'user' ? 'bg-blue-100 ml-auto max-w-[70%]' : 
                     role === 'assistant' ? 'bg-gray-100 mr-auto max-w-[80%]' :
                     'bg-red-100 mx-auto max-w-[80%]';
    
    const roleLabel = role === 'user' ? 'คุณ (You)' : 
                     role === 'assistant' ? 'ผู้ช่วย AI (Assistant)' : 'ข้อผิดพลาด (Error)';
    
    // Process content to add citation links and basic markdown formatting
    let processedContent = content;
    
    // Simple Markdown replacements
    // 1. Headers (### Header)
    processedContent = processedContent.replace(/^### (.*$)/gim, '<h3 class="text-md font-bold mt-3 mb-2">$1</h3>');
    processedContent = processedContent.replace(/^## (.*$)/gim, '<h2 class="text-lg font-bold mt-4 mb-2">$1</h2>');
    processedContent = processedContent.replace(/^# (.*$)/gim, '<h1 class="text-xl font-bold mt-5 mb-3">$1</h1>');
    
    // 2. Bold (**text**)
    processedContent = processedContent.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    
    // 3. Bullet Points (- item or * item)
    // Handle multiline lists
    processedContent = processedContent.replace(/^\s*[-*]\s+(.*)/gim, '<li class="ml-4 list-disc">$1</li>');
    // Wrap consecutive <li> tags in <ul>
    processedContent = processedContent.replace(/(<li.*<\/li>)/gs, '<ul class="my-2">$1</ul>');
    
    // 4. Tables
    if (processedContent.includes('|')) {
        const lines = processedContent.split('\n');
        let inTable = false;
        let tableHtml = '<div class="overflow-x-auto my-4"><table class="min-w-full border-collapse border border-gray-300 text-xs text-left">';
        let newContent = [];
        
        for (let i = 0; i < lines.length; i++) {
            const line = lines[i].trim();
            if (line.startsWith('|') && line.endsWith('|')) {
                if (!inTable) {
                    inTable = true;
                    // Filter out empty first/last cells from split
                    const actualCells = line.split('|').slice(1, -1).map(c => c.trim());
                    
                    tableHtml += '<thead class="bg-gray-200"><tr>';
                    actualCells.forEach(cell => {
                        tableHtml += `<th class="border border-gray-300 px-2 py-1 font-bold">${cell}</th>`;
                    });
                    tableHtml += '</tr></thead><tbody>';
                    
                    // Skip next line if it's a separator (|---|---|)
                    if (i + 1 < lines.length && lines[i+1].includes('|-')) {
                        i++;
                    }
                } else {
                    const cells = line.split('|').slice(1, -1).map(c => c.trim());
                    tableHtml += '<tr>';
                    cells.forEach(cell => {
                        tableHtml += `<td class="border border-gray-300 px-2 py-1">${cell}</td>`;
                    });
                    tableHtml += '</tr>';
                }
            } else {
                if (inTable) {
                    tableHtml += '</tbody></table></div>';
                    newContent.push(tableHtml);
                    tableHtml = '<div class="overflow-x-auto my-4"><table class="min-w-full border-collapse border border-gray-300 text-xs text-left">';
                    inTable = false;
                }
                newContent.push(lines[i]);
            }
        }
        if (inTable) {
            tableHtml += '</tbody></table></div>';
            newContent.push(tableHtml);
        }
        processedContent = newContent.join('\n');
    }

    // 5. Line breaks (preserve newlines as <br>)
    processedContent = processedContent.replace(/\n/g, '<br>');

    if (citations && citations.length > 0) {
        processedContent = addCitationLinks(processedContent, citations);
    }
    
    messageDiv.innerHTML = `
        <div class="${roleClass} rounded-lg p-3 shadow-sm border border-transparent">
            <div class="font-semibold text-xs mb-1 text-slate-500 uppercase tracking-tight">${roleLabel}</div>
            <div class="text-sm text-slate-800 leading-relaxed">${processedContent}</div>
            ${citations.length > 0 ? `
                <div class="mt-2 pt-2 border-t border-slate-200">
                    <div class="text-[10px] text-indigo-500 font-bold flex items-center gap-1">
                        <i data-lucide="library" class="w-3 h-3"></i>
                        เอกสารอ้างอิง: ${citations.map(c => `<span class="hover:underline cursor-pointer bg-indigo-50 px-1 rounded" onclick="highlightSourceCardById(${c.source_id})">[${c.ref_id}]</span>`).join(' ')}
                    </div>
                </div>
            ` : ''}
        </div>
    `;
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    
    if (updateHistory) {
        chatHistory.push({ role, content, citations });
    }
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
                   data-title="${encodeURIComponent(citation.title || 'เอกสารไม่มีชื่อ')}"
                   data-preview="${encodeURIComponent(citation.preview_text)}"
                   data-chunk-text="${encodeURIComponent(citation.chunk_text || '')}"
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
    const chunkText = decodeURIComponent(element.dataset.chunkText || '');
    const citationId = element.dataset.citationId;
    
    // Remove existing tooltip
    hideCitationTooltip();
    
    // Get paper title from citation data (need to pass title in data attributes)
    let paperTitle = element.dataset.title || `เอกสาร ${element.dataset.sourceId}`;
    
    // Truncate title to 30 characters with "..." if longer
    if (paperTitle.length > 30) {
        paperTitle = paperTitle.substring(0, 30) + '...';
    }
    
    // Limit chunk text to 500 characters
    const displayText = chunkText.length > 500 ? chunkText.substring(0, 500) + '...' : chunkText;
    
    const tooltip = document.createElement('div');
    tooltip.id = 'citation-tooltip';
    tooltip.className = 'citation-tooltip';
    
    tooltip.innerHTML = `
        <div class="citation-tooltip-header">
            📄 <strong>${paperTitle}</strong>
        </div>
        <div class="citation-tooltip-divider"></div>
        <div class="citation-tooltip-content">"${displayText}"</div>
        <div class="citation-tooltip-footer">
            <em>*(คลิกเลข [${citationId}] อีกครั้งเพื่อเปิดไฟล์ต้นฉบับ)*</em>
        </div>
    `;
    
    // Position tooltip with smart placement
    const rect = element.getBoundingClientRect();
    tooltip.style.position = 'fixed';
    tooltip.style.zIndex = '9999';
    tooltip.style.background = 'white';
    tooltip.style.border = '1px solid #e5e7eb';
    tooltip.style.borderRadius = '8px';
    tooltip.style.padding = '12px';
    tooltip.style.boxShadow = '0 10px 25px rgba(0, 0, 0, 0.1)';
    tooltip.style.maxWidth = '400px';
    tooltip.style.fontSize = '12px';
    tooltip.style.lineHeight = '1.4';
    
    document.body.appendChild(tooltip);
    
    // Smart positioning
    const tooltipRect = tooltip.getBoundingClientRect();
    let top = rect.bottom + 5;
    let left = rect.left;
    
    // Adjust if tooltip goes off screen
    if (left + tooltipRect.width > window.innerWidth) {
        left = window.innerWidth - tooltipRect.width - 10;
    }
    if (left < 10) {
        left = 10;
    }
    if (top + tooltipRect.height > window.innerHeight) {
        top = rect.top - tooltipRect.height - 5;
    }
    
    tooltip.style.top = top + 'px';
    tooltip.style.left = left + 'px';
}

function hideCitationTooltip() {
    const existingTooltip = document.getElementById('citation-tooltip');
    if (existingTooltip) {
        existingTooltip.remove();
    }
}

window.highlightSourceCardById = function(sourceId) {
    // Emit event to bibliography component
    window.dispatchEvent(new CustomEvent('highlightCitationSource', {
        detail: {
            sourceId: parseInt(sourceId),
            scrollToCard: true
        }
    }));
};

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
    element.style.transform = 'scale(0.95)';
    setTimeout(() => {
        element.style.transform = 'scale(1)';
    }, 150);
}

// Add CSS styles for citation tooltip
const citationTooltipStyles = `
<style>
.citation-tooltip-header {
    font-weight: bold;
    margin-bottom: 8px;
    color: #374151;
    font-size: 13px;
}

.citation-tooltip-divider {
    height: 1px;
    background: #e5e7eb;
    margin: 8px 0;
}

.citation-tooltip-content {
    color: #4b5563;
    font-style: italic;
    margin-bottom: 8px;
    line-height: 1.5;
}

.citation-tooltip-footer {
    font-size: 10px;
    color: #9ca3af;
    text-align: center;
    margin-top: 8px;
    padding-top: 8px;
    border-top: 1px solid #f3f4f6;
}

.interactive-citation-badge {
    cursor: pointer;
    background: #dbeafe;
    color: #1e40af;
    padding: 2px 6px;
    border-radius: 4px;
    font-weight: bold;
    font-size: 11px;
    transition: all 0.2s ease;
    border: 1px solid #bfdbfe;
}

.interactive-citation-badge:hover {
    background: #3b82f6;
    color: white;
    transform: translateY(-1px);
    box-shadow: 0 2px 4px rgba(59, 130, 246, 0.3);
}
</style>
`;

// Inject styles into document
if (!document.getElementById('citation-tooltip-styles')) {
    const styleElement = document.createElement('div');
    styleElement.id = 'citation-tooltip-styles';
    styleElement.innerHTML = citationTooltipStyles;
    document.head.appendChild(styleElement.firstElementChild);
}

// Export for use in other modules
export { currentThread, selectedSources };

