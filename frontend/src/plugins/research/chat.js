/**
 * plugins/research/chat.js
 * Research Hub - Intelligence Chat: Conversational interface backed by SRO Knowledge Graph.
 */

import { state } from '../../core/state.js';

let chatReady = false;

/**
 * Initializes the chat sub-view UI. Safe to call multiple times.
 */
export function initChat() {
    const container = document.getElementById('sub-chat');
    if (!container) return;

    if (!document.getElementById('chat-history')) {
        container.innerHTML = buildChatHTML();
        if (window.feather) feather.replace();
        chatReady = true;

        // Allow Enter key to submit
        document.getElementById('chat-input')?.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendChat();
            }
        });
    }
}

/**
 * Sends a user message.
 */
export async function sendChat() {
    const input = document.getElementById('chat-input');
    const history = document.getElementById('chat-history');
    if (!input || !history || !input.value.trim()) return;

    const msg = input.value.trim();
    input.value = '';

    // User message bubble
    history.innerHTML += `
        <div class="chat-bubble user">
            <p>${escapeHtml(msg)}</p>
        </div>
    `;
    history.scrollTop = history.scrollHeight;

    // AI Loading State (Human language)
    const loaderId = 'loader-' + Date.now();
    history.innerHTML += `
        <div id="${loaderId}" class="chat-bubble assistant loading">
            <p>SRO AI กำลังประมวลผลคำตอบ...</p>
        </div>
    `;
    history.scrollTop = history.scrollHeight;

    // Simulate API Call
    await new Promise(r => setTimeout(r, 1500));

    const loaderEl = document.getElementById(loaderId);
    if (loaderEl) {
        // Replace loading state with AI response
        loaderEl.outerHTML = `
            <div class="chat-bubble assistant">
                <p>จากการวิเคราะห์ข้อมูลในคลังโปรเจกต์ของคุณ พบว่า <strong>"${escapeHtml(msg)}"</strong> มีความเกี่ยวข้องเชิงเหตุและผลระบุอยู่ในงานวิจัยที่คุณอัปโหลดไว้ครับ</p>
                <p class="text-sm font-medium text-slate-500 bg-slate-50 p-4 rounded-xl border border-dashed border-slate-200">ℹ️ ระบบกำลังจำลองการตอบกลับ กรุณาเชื่อมต่อ /api/chat/query เพื่อใช้งานจริง</p>
            </div>`;
    }
    history.scrollTop = history.scrollHeight;
}

/**
 * Inserts a suggested query into the chat input and sends it
 */
window.suggestQuery = function (text) {
    const input = document.getElementById('chat-input');
    if (input) {
        input.value = text;
        sendChat();
    }
};

function escapeHtml(str) {
    return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function buildChatHTML() {
    const suggestions = [
        "สรุปภาพรวมงานวิจัยในโปรเจกต์นี้",
        "ค้นหาความสัมพันธ์เชิงเหตุและผล (Causal Links)",
        "ใครคือผู้แต่งที่ถูกอ้างถึงบ่อยที่สุด?",
        "อธิบายผลกระทบของ SRO ต่อกลุ่มเป้าหมาย"
    ];

    return `
    <div class="flex-1 p-4 overflow-y-auto" id="chat-history">
        <div class="chat-bubble assistant">
            <p>สวัสดีครับ! ผมคือผู้ช่วยวิจัยอัจฉริยะ (SRO AI)</p>
            <p>ผมเชื่อมต่อกับคลังข้อมูลส่วนตัวของคุณแล้ว คุณสามารถถามคำถามเกี่ยวกับความสัมพันธ์เชิงเหตุผล หรือสรุปเนื้อหาจากเปเปอร์ที่คุณอัปโหลดได้ทันทีครับ</p>
        </div>
    </div>

    <!-- Suggested Chips -->
    <div class="p-4 flex flex-wrap gap-2">
        ${suggestions.map(s => `
            <button onclick="suggestQuery('${s}')" class="px-4 py-2 bg-gray-100 text-gray-700 rounded-full text-xs font-bold hover:bg-gray-200 transition-all">
                ${s}
            </button>
        `).join('')}
    </div>

    <div class="p-4 border-t border-gray-200">
        <div class="flex rounded-full shadow-md">
            <textarea id="chat-input" rows="1"
                class="flex-1 bg-white rounded-full px-4 py-2 focus:outline-none resize-none"
                placeholder="พิมพ์คำถามของคุณที่นี่..."></textarea>
            <button onclick="sendChat()"
                class="bg-blue-500 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded-full">ส่ง</button>
        </div>
        <p class="text-center text-xs text-gray-500 mt-2">SRO Intelligence AI System : Privacy Protected</p>
    </div>`;
}

window.sendChat = sendChat;
