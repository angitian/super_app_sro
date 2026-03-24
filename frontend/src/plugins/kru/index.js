export class KruPlugin {
    constructor(app) {
        this.app = app;
    }

    async render() {
        const container = document.createElement('div');
        container.className = "flex-1 flex flex-col bg-slate-50";

        container.innerHTML = `
            <header class="h-16 border-b bg-white flex items-center gap-4 px-6 shadow-sm">
                <button onclick="window.app.navigate('plugins')" class="p-2 hover:bg-slate-100 rounded-lg text-slate-500 transition-all">
                    <i data-lucide="chevron-left" class="w-6 h-6"></i>
                </button>
                <div class="flex items-center gap-2">
                    <i data-lucide="graduation-cap" class="w-6 h-6 text-amber-500"></i>
                    <span class="font-outfit font-bold text-lg">Kru Plugin</span>
                </div>
            </header>
            <div class="flex-1 flex flex-col items-center justify-center p-12 text-center">
                <div class="w-32 h-32 bg-amber-100 rounded-full flex items-center justify-center mb-8 animate-bounce transition-all duration-1000">
                    <i data-lucide="hammer" class="w-16 h-16 text-amber-600"></i>
                </div>
                <h2 class="text-3xl font-bold font-outfit text-slate-800 mb-4">อยู่ระหว่างการพัฒนา</h2>
                <p class="text-lg text-slate-500 max-w-md">ขณะนี้เรากำลังพัฒนาฟีเจอร์สำหรับคุณครูเพื่อให้ใช้งานได้ดียิ่งขึ้น โปรดรอติดตามการอัปเดตในตอนต่อไป</p>
                <button onclick="window.app.navigate('plugins')" class="mt-8 px-8 py-3 bg-slate-800 text-white rounded-xl font-bold hover:bg-slate-900 transition-all">กลับหน้าหลัก</button>
            </div>
        `;

        if (window.initIcons) window.initIcons();
        return container;
    }
}
