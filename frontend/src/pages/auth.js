import { API } from '../core/api.js';

export class AuthPage {
    constructor(app) {
        this.app = app;
        this.isLogin = true;
    }

    async render() {
        const container = document.createElement('div');
        container.className = 'min-h-screen flex items-center justify-center bg-slate-100';
        
        container.innerHTML = `
            <div class="w-full max-w-md p-8">
                <div class="bg-white rounded-2xl shadow-xl p-8">
                    <!-- Logo -->
                    <div class="flex items-center justify-center mb-8">
                        <div class="w-12 h-12 bg-indigo-600 rounded-xl flex items-center justify-center text-white font-bold text-xl mr-3">
                            SRO
                        </div>
                        <div>
                            <h1 class="text-2xl font-bold text-slate-800">Super App</h1>
                            <p class="text-sm text-slate-500">Research Intelligence Platform</p>
                        </div>
                    </div>

                    <!-- Toggle -->
                    <div class="flex bg-slate-100 rounded-lg p-1 mb-6">
                        <button id="login-tab" class="flex-1 py-2 px-4 rounded-md text-sm font-medium transition-all ${this.isLogin ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'}">
                            Login
                        </button>
                        <button id="signup-tab" class="flex-1 py-2 px-4 rounded-md text-sm font-medium transition-all ${!this.isLogin ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'}">
                            Sign Up
                        </button>
                    </div>

                    <!-- Form -->
                    <form id="auth-form" class="space-y-4">
                        <div>
                            <label class="block text-sm font-medium text-slate-700 mb-2">Username</label>
                            <input type="text" name="username" required
                                   class="w-full px-4 py-3 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                                   placeholder="Enter your username">
                        </div>

                        <div>
                            <label class="block text-sm font-medium text-slate-700 mb-2">Password</label>
                            <div class="relative">
                                <input type="password" name="password" id="password-input" required
                                       class="w-full px-4 py-3 pr-12 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                                       placeholder="Enter your password">
                                <button type="button" id="toggle-password" 
                                        class="absolute right-3 top-1/2 transform -translate-y-1/2 text-slate-400 hover:text-slate-600">
                                    <i data-lucide="eye" class="w-5 h-5"></i>
                                </button>
                            </div>
                            <div id="password-strength" class="mt-2 hidden">
                                <div class="flex items-center gap-2">
                                    <div class="flex-1 h-2 bg-slate-200 rounded-full overflow-hidden">
                                        <div id="strength-bar" class="h-full transition-all duration-300"></div>
                                    </div>
                                    <span id="strength-text" class="text-xs font-medium"></span>
                                </div>
                            </div>
                        </div>

                        ${!this.isLogin ? `
                        <div>
                            <label class="block text-sm font-medium text-slate-700 mb-2">Full Name</label>
                            <input type="text" name="full_name" required
                                   class="w-full px-4 py-3 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                                   placeholder="Enter your full name">
                        </div>

                        <div>
                            <label class="block text-sm font-medium text-slate-700 mb-2">Email (Optional)</label>
                            <input type="email" name="email"
                                   class="w-full px-4 py-3 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                                   placeholder="Enter your email">
                        </div>
                        ` : ''}

                        <button type="submit" id="submit-btn"
                                class="w-full py-3 px-4 bg-indigo-600 text-white rounded-lg font-medium hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-all">
                            ${this.isLogin ? 'Login' : 'Create Account'}
                        </button>
                    </form>

                    <!-- Error Message -->
                    <div id="error-message" class="hidden mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
                        <p class="text-sm text-red-600"></p>
                    </div>
                </div>
            </div>
        `;

        this.initEventListeners(container);
        if (window.initIcons) window.initIcons();
        return container;
    }

    initEventListeners(container) {
        container.querySelector('#login-tab').onclick = () => {
            this.isLogin = true;
            this.updateContent(container);
            if (window.initIcons) window.initIcons();
        };

        container.querySelector('#signup-tab').onclick = () => {
            this.isLogin = false;
            this.updateContent(container);
            if (window.initIcons) window.initIcons();
        };

        container.querySelector('#toggle-password').onclick = () => {
            const passwordInput = container.querySelector('#password-input');
            const toggleBtn = container.querySelector('#toggle-password i');
            
            if (passwordInput.type === 'password') {
                passwordInput.type = 'text';
                toggleBtn.setAttribute('data-lucide', 'eye-off');
            } else {
                passwordInput.type = 'password';
                toggleBtn.setAttribute('data-lucide', 'eye');
            }
            if (window.initIcons) window.initIcons();
        };

        // Password strength checker
        container.querySelector('#password-input').oninput = (e) => {
            if (!this.isLogin) {
                this.checkPasswordStrength(e.target.value);
            }
        };

        container.querySelector('#auth-form').onsubmit = async (e) => {
            e.preventDefault();
            const formData = new FormData(e.target);
            const data = Object.fromEntries(formData.entries());
            
            const submitBtn = e.target.querySelector('button[type="submit"]');
            const originalText = submitBtn.innerHTML;
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></span>';

            try {
                const endpoint = this.isSignup ? '/auth/signup' : '/auth/login';
                const result = await API.post(endpoint, data);
                
                if (result.status === 'success') {
                    this.app.setUser(result.user);
                    this.app.navigate('plugins');
                } else {
                    alert(result.message || 'Error occurred');
                }
            } catch (err) {
                alert(err.message);
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalText;
            }
        };
        
        if (window.initIcons) window.initIcons();
    }

    checkPasswordStrength(password) {
        const strengthContainer = document.querySelector('#password-strength');
        const strengthBar = document.querySelector('#strength-bar');
        const strengthText = document.querySelector('#strength-text');
        
        if (!password) {
            strengthContainer.classList.add('hidden');
            return;
        }
        
        strengthContainer.classList.remove('hidden');
        
        let strength = 0;
        let strengthLabel = '';
        let strengthColor = '';
        
        // Check length
        if (password.length >= 8) strength++;
        if (password.length >= 12) strength++;
        
        // Check for lowercase, uppercase, numbers, special chars
        if (/[a-z]/.test(password)) strength++;
        if (/[A-Z]/.test(password)) strength++;
        if (/[0-9]/.test(password)) strength++;
        if (/[^A-Za-z0-9]/.test(password)) strength++;
        
        // Determine strength level
        if (strength <= 2) {
            strengthLabel = 'Weak';
            strengthColor = 'bg-red-500';
        } else if (strength <= 4) {
            strengthLabel = 'Medium';
            strengthColor = 'bg-yellow-500';
        } else {
            strengthLabel = 'Strong';
            strengthColor = 'bg-green-500';
        }
        
        // Update UI
        strengthBar.className = `h-full transition-all duration-300 ${strengthColor}`;
        strengthBar.style.width = `${(strength / 6) * 100}%`;
        strengthText.textContent = strengthLabel;
        strengthText.className = `text-xs font-medium ${strengthColor.replace('bg-', 'text-')}`;
    }
}
