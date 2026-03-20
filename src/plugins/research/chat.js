export function renderChatInterface() {
    const workspace = document.getElementById('workspace');
    if (!workspace) {
        console.error("Workspace element not found in index.html");
        return;
    }

    workspace.innerHTML = `
        <div class="flex flex-col h-full">
            <div id="chat-history" class="flex-1 p-4 overflow-y-auto">
                <!-- Chat messages will appear here -->
            </div>
            <div class="p-4">
                <div class="flex rounded-xl overflow-hidden border border-gray-200">
                    <textarea id="chat-input" class="flex-1 p-4 resize-none border-none outline-none" placeholder="Ask a question..."></textarea>
                    <button id="send-chat-btn" class="bg-brand-indigo text-white p-4">Send</button>
                </div>
            </div>
        </div>
    `;

    // Add event listener to send button (example)
    const sendButton = document.getElementById('send-chat-btn');
    sendButton.addEventListener('click', () => {
        const chatInput = document.getElementById('chat-input');
        const chatHistory = document.getElementById('chat-history');
        if (chatInput.value.trim() !== '') {
            chatHistory.innerHTML += `<div class="p-2 rounded-lg bg-gray-100">${chatInput.value}</div>`;
            chatInput.value = '';
        }
    });
}
