// frontend/core/chat_engine.js

import { state } from './state.js';
import { showToast } from '../utils/ui.js';

// --- Constants ---
const API_ENDPOINT = 'http://127.0.0.1:8000/api/chat/research/ask';

// --- DOM Elements ---
const chatHistoryEl = document.getElementById('chat-history');
const chatInputEl = document.getElementById('chat-input');
const sendChatBtn = document.getElementById('send-chat-btn');
const sourceListEl = document.getElementById('chat-source-list');

/**
 * Renders a new chat bubble in the chat history.
 * @param {string} role - 'user' or 'assistant'.
 * @param {string} text - The message text.
 */
function renderBubble(role, text) {
    if (!chatHistoryEl) return;

    const bubble = document.createElement('div');
    bubble.classList.add('chat-bubble', role);

    // Basic Markdown to HTML conversion for links
    const sanitizedText = text
        .replace(/\[(\d+)\]/g, '<a href="#" class="evidence-link" data-evidence-id="$1">$1</a>');

    bubble.innerHTML = `<p>${sanitizedText}</p>`;
    chatHistoryEl.appendChild(bubble);
    
    // Auto-scroll to the bottom
    chatHistoryEl.scrollTop = chatHistoryEl.scrollHeight;
}

/**
 * Initializes the chat engine, sets up listeners.
 */
export function initChatEngine() {
    console.log('[ChatEngine] Initializing...');
    
    if (sendChatBtn) {
        sendChatBtn.addEventListener('click', handleSendChat);
        chatInputEl.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSendChat();
            }
        });
    }

    // TODO: Add listener for clicking on evidence links a.evidence-link
}

/**
 * Handles the logic of sending a message to the backend.
 */
async function handleSendChat() {
    const userQuery = chatInputEl.value.trim();
    if (!userQuery) return;

    // 1. Get selected sources from the UI
    const selectedSources = getSelectedSources();
    if (selectedSources.length === 0) {
        showToast("Please select at least one knowledge source to chat with.", "error");
        return;
    }

    // 2. Render user's bubble and clear input
    renderBubble('user', userQuery);
    chatInputEl.value = '';
    toggleLoading(true);

    // 3. Prepare payload for the backend
    const payload = {
        project_id: state.currentProject.id,
        user_query: userQuery,
        source_ids: selectedSources,
        thread_id: state.currentThreadId || null
    };

    // 4. Send request to the backend
    try {
        const response = await fetch(API_ENDPOINT, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'API request failed');
        }

        const data = await response.json();
        
        // 5. Update state and render assistant's response
        state.currentThreadId = data.thread_id;
        renderBubble('assistant', data.response.response_text);
        
        // TODO: Render the `data.response.references` in the right-hand panel
        
    } catch (error) {
        console.error('Chat API Error:', error);
        renderBubble('assistant', `Sorry, I encountered an error: ${error.message}`);
        showToast(`Error: ${error.message}`, "error");
    } finally {
        toggleLoading(false);
    }
}

/**
 * Scans the source list and returns an array of selected source IDs.
 * @returns {number[]} - Array of source IDs.
 */
function getSelectedSources() {
    if (!sourceListEl) return [];
    const checkboxes = sourceListEl.querySelectorAll('input[type="checkbox"]:checked');
    return Array.from(checkboxes).map(cb => parseInt(cb.value));
}


/**
 * Shows/hides a loading indicator.
 * @param {boolean} isLoading - Whether to show the loading state.
 */
function toggleLoading(isLoading) {
    // For now, just disable the button. A more complex UI could show a spinner.
    if (sendChatBtn) {
        sendChatBtn.disabled = isLoading;
    }
    if (chatInputEl) {
        chatInputEl.disabled = isLoading;
    }
}

/**
 * Populates the source list in the chat sidebar.
 * This should be called when entering the chat view.
 * @param {Array<Object>} sources - List of source objects (e.g., from state.currentProject.sources)
 */
export function populateSourceSelector(sources) {
    if (!sourceListEl) return;
    sourceListEl.innerHTML = ''; // Clear existing list

    if (!sources || sources.length === 0) {
        sourceListEl.innerHTML = '<p>No sources found for this project.</p>';
        return;
    }
    
    sources.forEach(source => {
        const item = document.createElement('div');
        item.classList.add('source-item');
        item.innerHTML = `
            <input type="checkbox" id="source-${source.id}" name="source-${source.id}" value="${source.id}">
            <label for="source-${source.id}">${source.filename}</label>
        `;
        sourceListEl.appendChild(item);
    });
}
