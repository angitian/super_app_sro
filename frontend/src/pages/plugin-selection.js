export class PluginSelectionPage {
    constructor(app) {
        this.app = app;
    }

    async render() {
        const container = document.createElement('div');
        container.className = "flex-1 flex flex-col bg-slate-50";

        const isAdmin = this.app.user.role === 'admin';
        console.log('User role:', this.app.user.role, 'isAdmin:', isAdmin);

        container.innerHTML = `
            <!-- Header -->
            <header class="h-16 border-b bg-white flex items-center justify-between px-8 shadow-sm">
                <div class="flex items-center gap-3">
                    <div class="w-8 h-8 bg-indigo-600 rounded-lg flex items-center justify-center text-white">
                        <i data-lucide="layout-grid" class="w-5 h-5"></i>
                    </div>
                    <span class="font-outfit font-bold text-lg tracking-tight">SRO Super App</span>
                </div>
                <div class="flex items-center gap-4">
                    <div class="text-right hidden sm:block">
                        <p class="text-xs text-slate-400">เข้าใช้งานในชื่อ</p>
                        <p class="text-sm font-bold">${this.app.user.full_name || this.app.user.username}</p>
                    </div>
                    <button id="logout-btn" class="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-all" title="Log out">
                        <i data-lucide="log-out" class="w-5 h-5"></i>
                    </button>
                </div>
            </header>

            <!-- Grid Content -->
            <div class="flex-1 overflow-y-auto p-8 flex flex-col items-center justify-center">
                <div class="max-w-4xl w-full">
                    <div class="mb-12 text-center">
                        <h2 class="text-4xl font-bold font-outfit text-slate-800 mb-4">เลือกเครื่องมือของคุณ</h2>
                        <p class="text-lg text-slate-500">เลือก Plugins ที่ต้องการใช้งานเพื่อเริ่มต้นสร้างสรรค์งานวิจัยของคุณ</p>
                    </div>

                    <div class="grid grid-cols-1 ${isAdmin ? 'md:grid-cols-4' : 'md:grid-cols-3'} gap-8">
                        <!-- Dashboard Card -->
                        <div id="select-dashboard" class="group relative bg-white p-8 rounded-3xl border border-slate-200 shadow-xl shadow-slate-200/50 hover:border-green-500 cursor-pointer transition-all hover:scale-[1.02] overflow-hidden">
                            <div class="absolute -right-4 -top-4 w-32 h-32 bg-green-50 rounded-full group-hover:bg-green-100 transition-colors duration-500"></div>

                            <div class="relative z-10">
                                <div class="w-16 h-16 bg-green-600 text-white rounded-2xl flex items-center justify-center mb-6 shadow-lg shadow-green-200">
                                    <i data-lucide="bar-chart-3" class="w-8 h-8"></i>
                                </div>
                                <h3 class="text-2xl font-bold font-outfit text-slate-900 mb-2">Dashboard</h3>
                                <p class="text-slate-500 mb-6 leading-relaxed">
                                    ดูข้อมูลสรุปของโปรเจคทั้งหมด ติดตามความคืบหน้า และวิเคราะห์สถิติการทำงานของระบบ
                                </p>
                                <div class="flex items-center text-green-600 font-bold gap-2 group-hover:gap-4 transition-all">
                                    <span>ดู Dashboard</span>
                                    <i data-lucide="arrow-right" class="w-5 h-5"></i>
                                </div>
                            </div>
                        </div>

                        <!-- Paper Card -->
                        <div id="select-paper" class="group relative bg-white p-8 rounded-3xl border border-slate-200 shadow-xl shadow-slate-200/50 hover:border-indigo-500 cursor-pointer transition-all hover:scale-[1.02] overflow-hidden">
                            <div class="absolute -right-4 -top-4 w-32 h-32 bg-indigo-50 rounded-full group-hover:bg-indigo-100 transition-colors duration-500"></div>

                            <div class="relative z-10">
                                <div class="w-16 h-16 bg-indigo-600 text-white rounded-2xl flex items-center justify-center mb-6 shadow-lg shadow-indigo-200">
                                    <i data-lucide="book-open" class="w-8 h-8"></i>
                                </div>
                                <h3 class="text-2xl font-bold font-outfit text-slate-900 mb-2">Paper (นักวิจัย)</h3>
                                <p class="text-slate-500 mb-6 leading-relaxed">
                                    พื้นที่สำหรับวิเคราะห์งานวิจัยโดยเฉพาะ ช่วยคุณสกัดข้อมูล แชทคุยกับเปเปอร์ และสรุปใจความสำคัญด้วย AI อัจฉริยะ
                                </p>
                                <div class="flex items-center text-indigo-600 font-bold gap-2 group-hover:gap-4 transition-all">
                                    <span>เข้าสู่ระบบ Paper</span>
                                    <i data-lucide="arrow-right" class="w-5 h-5"></i>
                                </div>
                            </div>
                        </div>

                        <!-- Kru Card -->
                        <div id="select-kru" class="group relative bg-white p-8 rounded-3xl border border-slate-200 shadow-xl shadow-slate-200/50 hover:border-amber-500 cursor-pointer transition-all hover:scale-[1.02] overflow-hidden">
                            <div class="absolute -right-4 -top-4 w-32 h-32 bg-amber-50 rounded-full group-hover:bg-amber-100 transition-colors duration-500"></div>

                            <div class="relative z-10">
                                <div class="w-16 h-16 bg-amber-500 text-white rounded-2xl flex items-center justify-center mb-6 shadow-lg shadow-amber-200">
                                    <i data-lucide="graduation-cap" class="w-8 h-8"></i>
                                </div>
                                <h3 class="text-2xl font-bold font-outfit text-slate-900 mb-2">Kru (คุณครู)</h3>
                                <p class="text-slate-500 mb-6 leading-relaxed">
                                    เครื่องมือสำหรับช่วยครูเตรียมแผนการสอน ออกข้อสอบ และจัดการงานเอกสารการศึกษาให้รวดเร็วยิ่งขึ้น
                                </p>
                                <div class="flex items-center text-amber-600 font-bold gap-2 group-hover:gap-4 transition-all">
                                    <span>เร็วๆ นี้</span>
                                    <i data-lucide="lock" class="w-5 h-5"></i>
                                </div>
                            </div>
                        </div>

                        ${isAdmin ? `
                        <!-- Admin Card (visible only to admin) -->
                        <div id="select-admin" class="group relative bg-white p-8 rounded-3xl border border-slate-200 shadow-xl shadow-slate-200/50 hover:border-red-500 cursor-pointer transition-all hover:scale-[1.02] overflow-hidden">
                            <div class="absolute -right-4 -top-4 w-32 h-32 bg-red-50 rounded-full group-hover:bg-red-100 transition-colors duration-500"></div>

                            <div class="relative z-10">
                                <div class="w-16 h-16 bg-red-600 text-white rounded-2xl flex items-center justify-center mb-6 shadow-lg shadow-red-200">
                                    <i data-lucide="shield-check" class="w-8 h-8"></i>
                                </div>
                                <h3 class="text-2xl font-bold font-outfit text-slate-900 mb-2">Admin</h3>
                                <p class="text-slate-500 mb-6 leading-relaxed">
                                    จัดการผู้ใช้ ดูสถิติ SRO และวิเคราะห์ข้อมูลทางสถิติของระบบ
                                </p>
                                <div class="flex items-center text-red-600 font-bold gap-2 group-hover:gap-4 transition-all">
                                    <span>Admin Dashboard</span>
                                    <i data-lucide="arrow-right" class="w-5 h-5"></i>
                                </div>
                            </div>
                        </div>
                        ` : ''}
                    </div>
                </div>
            </div>
        `;

        container.querySelector('#logout-btn').onclick = () => this.app.logout();
        container.querySelector('#select-dashboard').onclick = () => {
            console.log('Dashboard clicked');
            this.app.navigate('dashboard');
        };
        container.querySelector('#select-paper').onclick = () => {
            console.log('Paper clicked');
            this.app.navigate('paper');
        };
        container.querySelector('#select-kru').onclick = () => {
            console.log('Kru clicked');
            this.app.navigate('kru');
        };
        if (isAdmin) {
            const adminBtn = container.querySelector('#select-admin');
            if (adminBtn) {
                adminBtn.onclick = () => {
                    console.log('Admin clicked');
                    this.app.navigate('admin');
                };
            } else {
                console.error('Admin button not found!');
            }
        }

        if (window.initIcons) window.initIcons();
        return container;
    }
}
