/**
 * core/auth.js
 * Handles user login, logout, and session management.
 */

import { state } from './state.js';
import { switchView } from './router.js';

/**
 * Handles the login form submission.
 */
export async function handleLogin() {
    const username = document.getElementById('login-username')?.value?.trim();
    const password = document.getElementById('login-password')?.value;
    const btnText = document.getElementById('login-btn-text');
    const errorEl = document.getElementById('login-error');

    if (!username || !password) {
        errorEl?.classList.remove('hidden');
        return;
    }

    btnText.textContent = 'กำลังตรวจสอบความปลอดภัย...';
    errorEl?.classList.add('hidden');

    try {
        const res = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password }),
        });
        const data = await res.json();

        if (data.status === 'success') {
            state.currentUser = data.user;

            // Persist session BEFORE switching views
            localStorage.setItem('sro_user', JSON.stringify(data.user));
            localStorage.setItem('is_logged_in', 'true');
            console.log('User ID set:', localStorage.getItem('sro_user'));

            // Switch view *after* setting localStorage
            setTimeout(() => switchView('view-selector'), 400);
        } else {
            errorEl?.classList.remove('hidden');
            btnText.textContent = 'เข้าสู่ระบบอย่างปลอดภัย';
        }
    } catch (err) {
        console.error('[Auth] Login error:', err);
        errorEl?.classList.remove('hidden');
        btnText.textContent = 'เข้าสู่ระบบอย่างปลอดภัย';
    }
}

/**
 * Logs the user out and returns to the login screen.
 */
export function logout() {
    state.currentUser = null;
    localStorage.removeItem('sro_user');
    switchView('view-login');
}

// Expose globally for HTML onclick handlers
window.handleLogin = handleLogin;
window.logout = logout;
