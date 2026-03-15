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
            if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendChat(); }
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
        <div class="flex justify-end mb-6">
            <div class="bg-brand-indigo px-6 py-4 rounded-[1.5rem] rounded-tr-none max-w-2xl text-white shadow-lg">
                <p class="text-base font-bold leading-relaxed">${escapeHtml(msg)}</p>
            </div>
        </div>
    `;
    history.scrollTop = history.scrollHeight;

    // AI Loading State (Human language)
    const loaderId = 'loader-' + Date.now();
    history.innerHTML += `
        <div id="${loaderId}" class="flex items-start space-x-4 mb-6 anim-float">
            <div class="w-10 h-10 rounded-xl bg-slate-100 flex items-center justify-center flex-shrink-0 border border-black/5 shadow-sm">
                <i data-feather="cpu" class="w-5 h-5 text-brand-indigo"></i>
            </div>
            <div class="glass px-6 py-4 rounded-[1.5rem] rounded-tl-none border border-black/5 flex flex-col space-y-2">
                <div class="flex items-center space-x-2">
                    <span class="w-1.5 h-1.5 rounded-full bg-brand-indigo animate-bounce" style="animation-delay:0ms"></span>
                    <span class="w-1.5 h-1.5 rounded-full bg-brand-indigo animate-bounce" style="animation-delay:150ms"></span>
                    <span class="w-1.5 h-1.5 rounded-full bg-brand-indigo animate-bounce" style="animation-delay:300ms"></span>
                </div>
                <p class="text-[11px] font-black text-slate-400 uppercase tracking-widest mt-1">SRO AI กำลังประมวลผลคำตอบจากคลังความรู้...</p>
            </div>
        </div>
    `;
    if (window.feather) feather.replace();
    history.scrollTop = history.scrollHeight;

    // Simulate API Call
    await new Promise(r => setTimeout(r, 1500));

    const loaderEl = document.getElementById(loaderId);
    if (loaderEl) {
        loaderEl.outerHTML = `
        <div class="flex items-start space-x-4 mb-8">
            <div class="w-12 h-12 rounded-2xl bg-indigo-50 flex items-center justify-center flex-shrink-0 border border-indigo-100 shadow-sm">
                <i data-feather="cpu" class="w-6 h-6 text-brand-indigo"></i>
            </div>
            <div class="glass px-8 py-6 rounded-[2rem] rounded-tl-none border border-black/5 max-w-3xl shadow-sm">
                <div class="flex items-center space-x-3 mb-4">
                    <span class="bg-brand-indigo text-white text-[10px] font-black px-3 py-1 rounded-full tracking-widest uppercase">ระบบวิเคราะห์ AI</span>
                    <span class="text-[10px] text-slate-400 font-black uppercase tracking-widest">แหล่งข้อมูล: SRO Knowledge Graph</span>
                </div>
                <div class="text-lg leading-relaxed text-slate-700 font-bold space-y-4">
                    <p>จากการวิเคราะห์ข้อมูลในคลังโปรเจกต์ของคุณ พบว่า <strong>"${escapeHtml(msg)}"</strong> มีความเกี่ยวข้องเชิงเหตุและผลระบุอยู่ในงานวิจัยที่คุณอัปโหลดไว้ครับ</p>
                    <p class="text-sm font-medium text-slate-500 bg-slate-50 p-4 rounded-xl border border-dashed border-slate-200">ℹ️ ระบบกำลังจำลองการตอบกลับ กรุณาเชื่อมต่อ /api/chat/query เพื่อใช้งานจริง</p>
                </div>
            </div>
        </div>`;
    }
    if (window.feather) feather.replace();
    history.scrollTop = history.scrollHeight;
}

/**
 * Inserts a suggested query into the chat input and sends it
 */
window.suggestQuery = function(text) {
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
    <div class="flex-1 p-10 overflow-y-auto custom-scrollbar" id="chat-history">
        <div class="flex items-start space-x-4 mb-8">
            <div class="w-12 h-12 rounded-2xl bg-indigo-50 flex items-center justify-center flex-shrink-0 border border-indigo-100 shadow-sm">
                <i data-feather="cpu" class="w-6 h-6 text-brand-indigo"></i>
            </div>
            <div class="bg-white px-8 py-6 rounded-[2rem] rounded-tl-none border border-black/5 max-w-3xl shadow-sm">
                <h3 class="text-xl font-bold mb-2 text-slate-900">สวัสดีครับ! ผมคือผู้ช่วยวิจัยอัจฉริยะ (SRO AI)</h3>
                <p class="text-lg text-slate-600 font-medium leading-relaxed">ผมเชื่อมต่อกับคลังข้อมูลส่วนตัวของคุณแล้ว คุณสามารถถามคำถามเกี่ยวกับความสัมพันธ์เชิงเหตุผล หรือสรุปเนื้อหาจากเปเปอร์ที่คุณอัปโหลดได้ทันทีครับ</p>
            </div>
        </div>
    </div>

    <!-- Suggested Chips -->
    <div class="px-10 pb-4 flex flex-wrap gap-2">
        ${suggestions.map(s => `
            <button onclick="suggestQuery('${s}')" class="px-4 py-2 bg-white border border-slate-200 text-slate-600 rounded-full text-xs font-bold hover:border-brand-indigo hover:text-brand-indigo transition-all shadow-sm">
                ${s}
            </button>
        `).join('')}
    </div>

    <div class="p-8 border-t border-black/5 bg-slate-50/50 flex-shrink-0">
        <div class="relative max-w-5xl mx-auto flex items-center">
            <textarea id="chat-input" rows="1" class="w-full bg-white border border-slate-200 rounded-[2rem] px-8 py-5 pr-20 focus:ring-4 focus:ring-brand-indigo/10 focus:border-brand-indigo outline-none transition-all resize-none text-lg font-bold shadow-sm" placeholder="พิมพ์คำถามของคุณที่นี่..."></textarea>
            <button onclick="sendChat()" class="absolute right-3 w-14 h-14 bg-brand-indigo text-white rounded-[1.5rem] flex items-center justify-center hover:bg-indigo-700 transition-all shadow-lg shadow-indigo-500/20 active:scale-95">
                <i data-feather="send" class="w-6 h-6"></i>
            </button>
        </div>
        <p class="text-center text-[10px] text-slate-400 mt-4 font-bold uppercase tracking-widest">SRO Intelligence AI System : Privacy Protected</p>
    </div>`;
}

window.sendChat = sendChat;
