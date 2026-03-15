/**
 * core/router.js
 * Controls transitions between main views (Login, Selector, App)
 * and sub-views within the Research Hub.
 */

import { loadDashboard } from '../plugins/research/dashboard.js';
import { loadPapers } from '../plugins/research/papers.js';
import { initUpload } from '../plugins/research/upload.js';
import { initChat } from '../plugins/research/chat.js';

const MAIN_VIEWS = ['view-login', 'view-selector', 'view-app'];
const SUB_VIEWS = ['sub-dashboard', 'sub-papers', 'sub-upload', 'sub-chat'];

const SUB_CONFIG = {
    dashboard: {
        navId: 'nav-dashboard',
        title: 'หน้าต่างสรุปผล (Overview)',
        subtitle: 'แสดงข้อมูลเชิงลึกและสถานะปัจจุบันของโปรเจกต์',
        onEnter: loadDashboard,
    },
    papers: {
        navId: 'nav-papers',
        title: 'คลังเอกสารงานวิจัย (Research Vault)',
        subtitle: 'จัดการและตรวจสอบไฟล์เอกสารที่ระบบสกัดข้อมูลแล้ว',
        onEnter: loadPapers,
    },
    upload: {
        navId: 'nav-upload',
        title: 'พื้นที่อัปโหลด (Upload Studio)',
        subtitle: 'นำเข้าเอกสาร PDF ใหม่เพื่อเข้าสู่ระบบประมวลผล',
        onEnter: initUpload,
    },
    chat: {
        navId: 'nav-chat',
        title: 'สืบค้นข้อมูลด้วย AI (Intelligence Chat)',
        subtitle: 'สอบถามข้อมูลเชิงลึกจากคลังความรู้ของคุณ',
        onEnter: initChat,
    },
};

/**
 * Switch between the 3 main screens: Login, Selector, App
 * @param {string} viewId - The ID of the view to show
 */
export function switchView(viewId) {
    MAIN_VIEWS.forEach(id => {
        document.getElementById(id)?.classList.add('hide');
    });
    const target = document.getElementById(viewId);
    if (target) target.classList.remove('hide');
    if (window.feather) feather.replace();
}

/**
 * Switch between sub-views within the Research Hub
 * @param {string} subId - One of 'dashboard', 'papers', 'upload', 'chat'
 */
export function switchSubView(subId) {
    // Hide all sub-views
    SUB_VIEWS.forEach(id => {
        document.getElementById(id)?.classList.add('hide');
    });

    // Show target
    const target = document.getElementById(`sub-${subId}`);
    if (target) {
        target.classList.remove('hide');
    }

    // Update nav active state
    document.querySelectorAll('.nav-item').forEach(el => {
        el.classList.remove('bg-indigo-500/10', 'text-white', 'bg-indigo-50', 'text-brand-indigo');
        el.classList.add('text-slate-700', 'hover:bg-slate-50');
    });
    const config = SUB_CONFIG[subId];
    if (config) {
        const navBtn = document.getElementById(config.navId);
        if (navBtn) {
            navBtn.classList.add('bg-indigo-50', 'text-brand-indigo');
            navBtn.classList.remove('text-slate-700', 'hover:bg-slate-50', 'text-white');
        }
        // Update header title
        const titleEl = document.getElementById('subview-title');
        if (titleEl) {
            titleEl.querySelector('h2').textContent = config.title;
            titleEl.querySelector('p').textContent = config.subtitle;
        }
        // Trigger the sub-view's onEnter hook
        if (typeof config.onEnter === 'function') config.onEnter();
    }

    if (window.feather) feather.replace();
}

// Make globally accessible
window.switchView = switchView;
window.switchSubView = switchSubView;

