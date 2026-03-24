import { API } from '../core/api.js';

export class AdminDashboardPage {
    constructor(app) {
        this.app = app;
        this.users = [];
        this.plugins = [];
        this.selectedUser = null;
        this.isEditing = false;
    }

    async render() {
        const container = document.createElement('div');
        container.className = "flex-1 flex flex-col bg-slate-50";
        
        container.innerHTML = `
            <!-- Admin Header -->
            <header class="h-16 border-b flex items-center justify-between px-6 bg-white">
                <div class="flex items-center gap-3">
                    <button onclick="window.app.navigate('plugins')" class="p-2 hover:bg-slate-100 rounded-lg text-slate-400 transition-all">
                        <i data-lucide="chevron-left" class="w-5 h-5"></i>
                    </button>
                    <div class="flex items-center gap-2">
                        <div class="w-8 h-8 bg-red-600 rounded-lg flex items-center justify-center text-white">
                            <i data-lucide="shield" class="w-5 h-5"></i>
                        </div>
                        <span class="font-outfit font-bold text-lg">Admin Dashboard</span>
                    </div>
                </div>
                <div class="flex items-center gap-4">
                    <div class="text-right">
                        <p class="text-xs text-slate-400">Logged in as</p>
                        <p class="text-sm font-bold text-red-600">${this.app.user.full_name || this.app.user.username}</p>
                    </div>
                    <button onclick="window.app.logout()" class="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-all">
                        <i data-lucide="log-out" class="w-5 h-5"></i>
                    </button>
                </div>
            </header>

            <!-- Admin Content -->
            <div class="flex-1 overflow-hidden">
                <div class="h-full flex">
                    <!-- Users Section -->
                    <section class="flex-1 p-6 overflow-y-auto">
                        <div class="flex items-center justify-between mb-6">
                            <div>
                                <h2 class="text-2xl font-bold text-slate-800">User Management</h2>
                                <p class="text-slate-500">Manage users and their plugin permissions</p>
                            </div>
                            <button id="add-user-btn" class="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition-all flex items-center gap-2">
                                <i data-lucide="plus" class="w-4 h-4"></i>
                                <span>Add User</span>
                            </button>
                        </div>

                        <!-- Users Table -->
                        <div class="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
                            <div class="overflow-x-auto">
                                <table class="w-full">
                                    <thead class="bg-slate-50 border-b border-slate-200">
                                        <tr>
                                            <th class="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">User</th>
                                            <th class="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">Role</th>
                                            <th class="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">Status</th>
                                            <th class="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">Plugins</th>
                                            <th class="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">Created</th>
                                            <th class="px-6 py-3 text-right text-xs font-medium text-slate-500 uppercase tracking-wider">Actions</th>
                                        </tr>
                                    </thead>
                                    <tbody id="users-table-body" class="bg-white divide-y divide-slate-200">
                                        <tr>
                                            <td colspan="6" class="px-6 py-12 text-center text-slate-400">
                                                <div class="flex flex-col items-center gap-2">
                                                    <i data-lucide="users" class="w-8 h-8 opacity-50"></i>
                                                    <span>Loading users...</span>
                                                </div>
                                            </td>
                                        </tr>
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </section>

                    <!-- User Details Sidebar -->
                    <aside id="user-sidebar" class="w-96 bg-white border-l border-slate-200 p-6 overflow-y-auto hidden">
                        <div class="flex items-center justify-between mb-6">
                            <h3 class="text-lg font-bold text-slate-800">User Details</h3>
                            <button id="close-sidebar-btn" class="p-1 hover:bg-slate-100 rounded-lg text-slate-400">
                                <i data-lucide="x" class="w-5 h-5"></i>
                            </button>
                        </div>
                        <div id="user-details-content">
                            <!-- User details will be rendered here -->
                        </div>
                    </aside>
                </div>
            </div>
        `;

        this.initEventListeners(container);
        this.loadUsers();
        this.loadPlugins();
        
        if (window.initIcons) window.initIcons();
        return container;
    }

    initEventListeners(container) {
        // Add user button
        container.querySelector('#add-user-btn').onclick = () => this.showUserForm();
        
        // Close sidebar
        container.querySelector('#close-sidebar-btn').onclick = () => this.closeSidebar();
    }

    async loadUsers() {
        try {
            const result = await API.get(`/admin/users?user_id=${this.app.user.id}`);
            if (result.users) {
                this.users = result.users;
                this.renderUsersTable();
            }
        } catch (err) {
            console.error("Failed to load users:", err);
            this.renderError("Failed to load users");
        }
    }

    async loadPlugins() {
        try {
            const result = await API.get('/permissions/plugins');
            this.plugins = result || [];
        } catch (err) {
            console.error("Failed to load plugins:", err);
        }
    }

    renderUsersTable() {
        const tbody = document.querySelector('#users-table-body');
        
        if (this.users.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="6" class="px-6 py-12 text-center text-slate-400">
                        <div class="flex flex-col items-center gap-2">
                            <i data-lucide="users" class="w-8 h-8 opacity-50"></i>
                            <span>No users found</span>
                        </div>
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = this.users.map(user => `
            <tr class="hover:bg-slate-50">
                <td class="px-6 py-4 whitespace-nowrap">
                    <div class="flex items-center">
                        <div class="w-8 h-8 bg-slate-200 rounded-full flex items-center justify-center text-xs font-bold text-slate-600 mr-3">
                            ${user.username[0].toUpperCase()}
                        </div>
                        <div>
                            <div class="text-sm font-medium text-slate-900">${user.full_name || user.username}</div>
                            <div class="text-xs text-slate-500">${user.email || 'No email'}</div>
                        </div>
                    </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                    <span class="px-2 py-1 text-xs font-medium rounded-full ${this.getRoleBadgeClass(user.role)}">
                        ${user.role}
                    </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                    <span class="px-2 py-1 text-xs font-medium rounded-full ${this.getStatusBadgeClass(user.status)}">
                        ${user.status}
                    </span>
                </td>
                <td class="px-6 py-4">
                    <div class="flex flex-wrap gap-1">
                        ${user.permissions.map(perm => `
                            <span class="px-2 py-1 text-xs bg-indigo-50 text-indigo-600 rounded-full">
                                ${perm}
                            </span>
                        `).join('')}
                        ${user.permissions.length === 0 ? '<span class="text-xs text-slate-400">No plugins</span>' : ''}
                    </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-xs text-slate-500">
                    ${new Date(user.created_at).toLocaleDateString()}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                    <button onclick="window.app.currentPage.editUser(${user.id})" class="text-indigo-600 hover:text-indigo-900 mr-3">
                        <i data-lucide="edit-2" class="w-4 h-4"></i>
                    </button>
                    ${user.id !== this.app.user.id ? `
                        <button onclick="window.app.currentPage.deleteUser(${user.id})" class="text-red-600 hover:text-red-900">
                            <i data-lucide="trash-2" class="w-4 h-4"></i>
                        </button>
                    ` : ''}
                </td>
            </tr>
        `).join('');

        if (window.initIcons) window.initIcons();
    }

    getRoleBadgeClass(role) {
        const classes = {
            'admin': 'bg-red-50 text-red-600',
            'researcher': 'bg-blue-50 text-blue-600',
            'teacher': 'bg-green-50 text-green-600'
        };
        return classes[role] || 'bg-slate-50 text-slate-600';
    }

    getStatusBadgeClass(status) {
        const classes = {
            'active': 'bg-green-50 text-green-600',
            'inactive': 'bg-slate-50 text-slate-600',
            'suspended': 'bg-red-50 text-red-600'
        };
        return classes[status] || 'bg-slate-50 text-slate-600';
    }

    showUserForm(user = null) {
        this.selectedUser = user;
        this.isEditing = !!user;
        
        const sidebar = document.querySelector('#user-sidebar');
        const content = document.querySelector('#user-details-content');
        
        content.innerHTML = `
            <form id="user-form" class="space-y-6">
                <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Username</label>
                    <input type="text" name="username" value="${user?.username || ''}" 
                           ${this.isEditing ? 'readonly' : 'required'}
                           class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500">
                </div>

                <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Full Name</label>
                    <input type="text" name="full_name" value="${user?.full_name || ''}" required
                           class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500">
                </div>

                <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Email</label>
                    <input type="email" name="email" value="${user?.email || ''}" 
                           class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500">
                </div>

                ${!this.isEditing ? `
                <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Password</label>
                    <input type="password" name="password" required
                           class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500">
                </div>
                ` : ''}

                <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Role</label>
                    <select name="role" class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500">
                        <option value="researcher" ${user?.role === 'researcher' ? 'selected' : ''}>Researcher</option>
                        <option value="teacher" ${user?.role === 'teacher' ? 'selected' : ''}>Teacher</option>
                        <option value="admin" ${user?.role === 'admin' ? 'selected' : ''}>Admin</option>
                    </select>
                </div>

                <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Plugin Permissions</label>
                    <div class="space-y-2">
                        ${this.plugins.map(plugin => `
                            <label class="flex items-center">
                                <input type="checkbox" name="plugins" value="${plugin.plugin_key}" 
                                       ${user?.permissions?.includes(plugin.plugin_key) ? 'checked' : ''}
                                       class="mr-2 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500">
                                <span class="text-sm">${plugin.plugin_name}</span>
                            </label>
                        `).join('')}
                    </div>
                </div>

                <div class="flex gap-3">
                    <button type="submit" class="flex-1 px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition-all">
                        ${this.isEditing ? 'Update User' : 'Create User'}
                    </button>
                    <button type="button" onclick="window.app.currentPage.closeSidebar()" 
                            class="px-4 py-2 bg-slate-200 text-slate-700 rounded-lg hover:bg-slate-300 transition-all">
                        Cancel
                    </button>
                </div>
            </form>
        `;

        sidebar.classList.remove('hidden');
        
        // Add form submit handler
        content.querySelector('#user-form').onsubmit = (e) => this.handleUserSubmit(e);
        
        if (window.initIcons) window.initIcons();
    }

    async handleUserSubmit(e) {
        e.preventDefault();
        const formData = new FormData(e.target);
        const data = Object.fromEntries(formData.entries());
        
        // Get selected plugins
        const pluginCheckboxes = e.target.querySelectorAll('input[name="plugins"]:checked');
        data.plugin_permissions = Array.from(pluginCheckboxes).map(cb => cb.value);
        
        const submitBtn = e.target.querySelector('button[type="submit"]');
        const originalText = submitBtn.innerHTML;
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></span>';

        try {
            if (this.isEditing) {
                await API.put(`/admin/users/${this.selectedUser.id}?user_id=${this.app.user.id}`, data);
            } else {
                await API.post(`/admin/users?user_id=${this.app.user.id}`, data);
            }
            
            this.closeSidebar();
            this.loadUsers();
        } catch (err) {
            alert(err.message || 'Error saving user');
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalText;
        }
    }

    async editUser(userId) {
        const user = this.users.find(u => u.id === userId);
        if (user) {
            this.showUserForm(user);
        }
    }

    async deleteUser(userId) {
        if (!confirm('Are you sure you want to delete this user?')) return;
        
        try {
            await API.delete(`/admin/users/${userId}?user_id=${this.app.user.id}`);
            this.loadUsers();
        } catch (err) {
            alert(err.message || 'Error deleting user');
        }
    }

    closeSidebar() {
        document.querySelector('#user-sidebar').classList.add('hidden');
        this.selectedUser = null;
        this.isEditing = false;
    }

    renderError(message) {
        const tbody = document.querySelector('#users-table-body');
        tbody.innerHTML = `
            <tr>
                <td colspan="6" class="px-6 py-12 text-center text-red-400">
                    <div class="flex flex-col items-center gap-2">
                        <i data-lucide="alert-circle" class="w-8 h-8 opacity-50"></i>
                        <span>${message}</span>
                    </div>
                </td>
            </tr>
        `;
        if (window.initIcons) window.initIcons();
    }
}
