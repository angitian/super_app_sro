// frontend/assets/js/chat.js - Clean version without API dependencies
// This file provides UI functionality only - API calls handled by page-specific files

let selectedSources = new Set();

export function initChat() {
    console.log('?? Chat UI initialized');
    // Initialize chat UI components
}

export function addMessage(message, isUser = false) {
    // Add message to chat UI
    console.log('Adding message:', message);
}

export function setLoading(isLoading) {
    // Set loading state
    console.log('Setting loading state:', isLoading);
}

export function updateSelectedSources(sources) {
    selectedSources = sources;
    console.log('Updated selected sources:', sources);
}
