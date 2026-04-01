import { API } from '../core/api.js';

export class AuthPage {
    constructor(app) {
        this.app = app;
        this.isLogin = true;
    }

    async render() {
        const container = document.createElement('div');
        container.id = 'auth-page-container';
        this.renderPage(container);
        return container;
    }

    renderPage(container) {
        container.className = 'min-h-screen flex items-center justify-center bg-slate-100';
        container.innerHTML = `
            <div class="w-full max-w-md p-8">
                <div class="bg-white rounded-2xl shadow-xl p-8">
                    
                    <div class="flex items-center justify-center mb-8">
                        <div class="w-12 h-12 bg-indigo-600 rounded-xl flex items-center justify-center text-white font-bold text-xl mr-3">
                            SRO
                        </div>
                        <div>
                            <h1 class="text-2xl font-bold text-slate-800">Super App</h1>
                            <p class="text-sm text-slate-500">Research Intelligence Platform</p>
                        </div>
                    </div>

                    
                    <div class="flex bg-slate-100 rounded-lg p-1 mb-6">
                        <button id="login-tab" class="flex-1 py-2 px-4 rounded-md text-sm font-medium transition-all ${this.isLogin ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'}">
                            Login
                        </button>
                        <button id="signup-tab" class="flex-1 py-2 px-4 rounded-md text-sm font-medium transition-all ${!this.isLogin ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'}">
                            Sign Up
                        </button>
                    </div>

                    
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

                    
                    <div id="error-message" class="hidden mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
                        <p class="text-sm text-red-600"></p>
                    </div>
                </div>
            </div>
        `;

        this.initEventListeners(container);
        if (window.initIcons) window.initIcons();
    }

    initEventListeners(container) {
        const loginTab = container.querySelector('#login-tab');
        const signupTab = container.querySelector('#signup-tab');

        if (loginTab) {
            loginTab.onclick = () => {
                if (!this.isLogin) {
                    this.isLogin = true;
                    this.renderPage(container);
                }
            };
        }

        if (signupTab) {
            signupTab.onclick = () => {
                if (this.isLogin) {
                    this.isLogin = false;
                    this.renderPage(container);
                }
            };
        }

        const togglePassword = container.querySelector('#toggle-password');
        if (togglePassword) {
            togglePassword.onclick = () => {
                const passwordInput = container.querySelector('#password-input');
                const toggleBtnIcon = container.querySelector('#toggle-password i');
                
                if (passwordInput.type === 'password') {
                    passwordInput.type = 'text';
                    toggleBtnIcon.setAttribute('data-lucide', 'eye-off');
                } else {
                    passwordInput.type = 'password';
                    toggleBtnIcon.setAttribute('data-lucide', 'eye');
                }
                if (window.initIcons) window.initIcons();
            };
        }

        const passwordInput = container.querySelector('#password-input');
        if (passwordInput) {
            passwordInput.oninput = (e) => {
                if (!this.isLogin) {
                    this.checkPasswordStrength(e.target.value);
                }
            };
        }

        const authForm = container.querySelector('#auth-form');
        if (authForm) {
            authForm.onsubmit = async (e) => {
                e.preventDefault();
                const formData = new FormData(e.target);
                const data = Object.fromEntries(formData.entries());
                
                const submitBtn = container.querySelector('#submit-btn');
                const originalText = submitBtn.innerHTML;
                const errorDiv = container.querySelector('#error-message');
                const errorP = errorDiv ? errorDiv.querySelector('p') : null;

                if (errorDiv) errorDiv.classList.add('hidden');
                
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<span class="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></span>';

                try {
                    const endpoint = this.isLogin ? '/auth/login' : '/auth/signup';
                    const result = await API.post(endpoint, data);
                    
                    if (result.status === 'success') {
                        // Store full user object
                        this.app.setUser(result.user);
                        // Store token
                        if (result.token) {
                            localStorage.setItem('sro_token', result.token);
                        }
                        // Redirect to dashboard
                        this.app.navigate('dashboard');
                    } else {
                        if (errorDiv && errorP) {
                            errorP.textContent = result.message || 'Error occurred';
                            errorDiv.classList.remove('hidden');
                        } else {
                            alert(result.message || 'Error occurred');
                        }
                    }
                } catch (err) {
                    if (errorDiv && errorP) {
                        errorP.textContent = err.message || 'Connection failed';
                        errorDiv.classList.remove('hidden');
                    } else {
                        alert(err.message || 'Connection failed');
                    }
                } finally {
                    submitBtn.disabled = false;
                    submitBtn.innerHTML = originalText;
                }
            };
        }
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

