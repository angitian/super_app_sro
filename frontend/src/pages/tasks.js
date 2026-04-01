/**
 * Task Management Page
 * Frontend interface for submitting and monitoring tasks
 */

class TasksPage {
    constructor() {
        this.currentTasks = [];
        this.selectedTask = null;
        this.refreshInterval = null;
        this.filterStatus = 'all';
        this.filterType = 'all';
    }

    async render() {
        const container = document.createElement('div');
        container.className = "flex-1 flex flex-col bg-slate-50 overflow-hidden";
        container.id = 'tasks-page-container';
        
        // Make this instance globally accessible for onclick handlers
        window.tasksPage = this;
        
        container.innerHTML = `
            <header class="h-16 border-b bg-white flex items-center justify-between px-8 shadow-sm">
                <div class="flex items-center space-x-4">
                    <i data-lucide="layers" class="w-6 h-6 text-indigo-600"></i>
                    <h1 class="text-xl font-bold text-slate-800">Task Management</h1>
                </div>
                <div class="flex items-center space-x-4">
                    <button id="refresh-tasks" class="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition-colors flex items-center space-x-2">
                        <i data-lucide="refresh-cw" class="w-4 h-4"></i>
                        <span>Refresh</span>
                    </button>
                    <button id="new-task" class="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors flex items-center space-x-2">
                        <i data-lucide="plus" class="w-4 h-4"></i>
                        <span>New Task</span>
                    </button>
                </div>
            </header>

            <div class="flex-1 overflow-hidden">
                <div class="bg-white border-b px-8 py-4">
                    <div class="flex items-center space-x-6">
                        <div class="flex items-center space-x-2">
                            <label class="text-sm font-medium text-slate-700">Status:</label>
                            <select id="filter-status" class="px-3 py-1 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500">
                                <option value="all">All Status</option>
                                <option value="pending">Pending</option>
                                <option value="running">Running</option>
                                <option value="completed">Completed</option>
                                <option value="failed">Failed</option>
                                <option value="cancelled">Cancelled</option>
                            </select>
                        </div>
                        <div class="flex items-center space-x-2">
                            <label class="text-sm font-medium text-slate-700">Type:</label>
                            <select id="filter-type" class="px-3 py-1 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500">
                                <option value="all">All Types</option>
                                <option value="research">Research</option>
                                <option value="kru_analysis">KRU Analysis</option>
                                <option value="debate_logic">Debate Logic</option>
                                <option value="edu_assessment">Education Assessment</option>
                            </select>
                        </div>
                        <div class="flex items-center space-x-2 text-sm text-slate-600">
                            <span id="task-count">Loading...</span>
                        </div>
                    </div>
                </div>

                <div class="flex-1 overflow-y-auto p-8">
                    <div id="tasks-container" class="space-y-4">
                        <div class="text-center py-12">
                            <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600 mx-auto mb-4"></div>
                            <p class="text-slate-500">Loading tasks...</p>
                        </div>
                    </div>
                </div>
            </div>
        `;

        // Initialize event listeners after small delay to ensure DOM is ready if needed, 
        // though here we can do it directly on the container.
        this.initializeEventListeners(container);
        this.loadTasks(container);
        this.startAutoRefresh(container);

        if (window.initIcons) window.initIcons();
        return container;
    }

    async initializeEventListeners(container) {
        // Refresh button
        container.querySelector('#refresh-tasks').addEventListener('click', async () => {
            await this.loadTasks(container);
        });

        // New task button
        container.querySelector('#new-task').addEventListener('click', () => {
            this.showNewTaskModal(container);
        });

        // Filter controls
        container.querySelector('#filter-status').addEventListener('change', (e) => {
            this.filterStatus = e.target.value;
            this.renderTasks(container);
        });

        container.querySelector('#filter-type').addEventListener('change', (e) => {
            this.filterType = e.target.value;
            this.renderTasks(container);
        });
    }

    async loadTasks(container) {
        try {
            const userId = window.app?.user?.id || 1;
            const response = await API.get(`/api/tasks/list/${userId}`);
            if (response.status === 'success') {
                this.currentTasks = response.data;
                this.renderTasks(container);
            } else {
                this.showError('Failed to load tasks');
            }
        } catch (error) {
            console.error('Error loading tasks:', error);
            this.showError('Error loading tasks');
        }
    }

    renderTasks(container) {
        const tasksContainer = container.querySelector('#tasks-container');
        if (!tasksContainer) return;
        
        // Filter tasks
        let filteredTasks = this.currentTasks.filter(task => {
            const statusMatch = this.filterStatus === 'all' || task.status === this.filterStatus;
            const typeMatch = this.filterType === 'all' || task.task_type === this.filterType;
            return statusMatch && typeMatch;
        });

        // Update count
        const countEl = container.querySelector('#task-count');
        if (countEl) countEl.textContent = `${filteredTasks.length} tasks`;

        if (filteredTasks.length === 0) {
            tasksContainer.innerHTML = `
                <div class="text-center py-12">
                    <i data-lucide="inbox" class="w-16 h-16 text-slate-300 mx-auto mb-4"></i>
                    <p class="text-slate-500 text-lg">No tasks found</p>
                    <p class="text-slate-400 text-sm mt-2">Try adjusting your filters or create a new task</p>
                </div>
            `;
            if (window.initIcons) window.initIcons();
            return;
        }

        // Sort by created date (newest first)
        filteredTasks.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));

        tasksContainer.innerHTML = filteredTasks.map(task => this.renderTaskCard(task)).join('');
        
        if (window.initIcons) window.initIcons();
    }

    renderTaskCard(task) {
        const statusColors = {
            pending: 'bg-yellow-100 text-yellow-800',
            running: 'bg-blue-100 text-blue-800',
            completed: 'bg-green-100 text-green-800',
            failed: 'bg-red-100 text-red-800',
            cancelled: 'bg-gray-100 text-gray-800'
        };

        const typeIcons = {
            research: 'book-open',
            kru_analysis: 'graduation-cap',
            debate_logic: 'users',
            edu_assessment: 'clipboard-check'
        };

        const progressWidth = task.progress || 0;

        return `
            <div class="bg-white rounded-lg border border-slate-200 p-6 hover:shadow-lg transition-shadow">
                <div class="flex items-start justify-between mb-4">
                    <div class="flex items-center space-x-3">
                        <i data-lucide="${typeIcons[task.task_type] || 'layers'}" class="w-5 h-5 text-slate-600"></i>
                        <div>
                            <h3 class="font-semibold text-slate-800">${this.getTaskTypeName(task.task_type)}</h3>
                            <p class="text-sm text-slate-500">Task ID: ${task.task_id.substring(0, 8)}...</p>
                        </div>
                    </div>
                    <div class="flex items-center space-x-2">
                        <span class="px-2 py-1 rounded-full text-xs font-medium ${statusColors[task.status]}">
                            ${task.status}
                        </span>
                        ${task.status === 'running' ? `
                            <button onclick="window.tasksPage.cancelTask('${task.task_id}')" class="text-red-600 hover:text-red-800">
                                <i data-lucide="x-circle" class="w-4 h-4"></i>
                            </button>
                        ` : ''}
                    </div>
                </div>

                <div class="space-y-3">
                    <div class="flex items-center justify-between text-sm">
                        <span class="text-slate-600">Progress</span>
                        <span class="font-medium">${progressWidth}%</span>
                    </div>
                    <div class="w-full bg-slate-200 rounded-full h-2">
                        <div class="bg-indigo-600 h-2 rounded-full transition-all duration-300" style="width: ${progressWidth}%"></div>
                    </div>
                    
                    <p class="text-sm text-slate-600">${task.message}</p>
                    
                    <div class="flex items-center justify-between text-xs text-slate-500">
                        <span>Created: ${new Date(task.created_at).toLocaleString()}</span>
                        ${task.completed_at ? `<span>Completed: ${new Date(task.completed_at).toLocaleString()}</span>` : ''}
                    </div>

                    ${task.status === 'completed' && task.result ? `
                        <div class="mt-4 pt-4 border-t border-slate-200">
                            <button onclick="window.tasksPage.showTaskResult('${task.task_id}')" class="text-indigo-600 hover:text-indigo-800 text-sm font-medium">
                                View Results →
                            </button>
                        </div>
                    ` : ''}
                    
                    ${task.status === 'failed' && task.error ? `
                        <div class="mt-4 pt-4 border-t border-slate-200">
                            <details class="text-sm">
                                <summary class="text-red-600 hover:text-red-800 cursor-pointer font-medium">Error Details</summary>
                                <p class="mt-2 text-slate-600 bg-red-50 p-3 rounded">${task.error}</p>
                            </details>
                        </div>
                    ` : ''}
                </div>
            </div>
        `;
    }

    getTaskTypeName(type) {
        const names = {
            research: 'Research Analysis',
            kru_analysis: 'KRU Analysis',
            debate_logic: 'Debate Logic',
            edu_assessment: 'Education Assessment'
        };
        return names[type] || type;
    }

    showNewTaskModal(container) {
        const modal = document.createElement('div');
        modal.className = 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50';
        modal.innerHTML = `
            <div class="bg-white rounded-lg p-6 w-full max-w-md">
                <h2 class="text-xl font-bold text-slate-800 mb-4">Create New Task</h2>
                
                <form id="new-task-form" class="space-y-4">
                    <div>
                        <label class="block text-sm font-medium text-slate-700 mb-1">Task Type</label>
                        <select name="task_type" required class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500">
                            <option value="">Select task type</option>
                            <option value="research">Research Analysis</option>
                            <option value="kru_analysis">KRU Analysis</option>
                            <option value="debate_logic">Debate Logic</option>
                        </select>
                    </div>
                    
                    <div>
                        <label class="block text-sm font-medium text-slate-700 mb-1">Project ID</label>
                        <input type="number" name="project_id" value="1" required class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500">
                    </div>
                    
                    <div>
                        <label class="block text-sm font-medium text-slate-700 mb-1">Priority</label>
                        <select name="priority" class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500">
                            <option value="low">Low</option>
                            <option value="medium" selected>Medium</option>
                            <option value="high">High</option>
                            <option value="urgent">Urgent</option>
                        </select>
                    </div>
                    
                    <div class="flex justify-end space-x-3 pt-4">
                        <button type="button" class="cancel-modal px-4 py-2 text-slate-600 hover:text-slate-800">
                            Cancel
                        </button>
                        <button type="submit" class="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700">
                            Create Task
                        </button>
                    </div>
                </form>
            </div>
        `;
        
        document.body.appendChild(modal);
        
        // Handle form submission
        modal.querySelector('#new-task-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            await this.submitNewTask(new FormData(e.target), container);
            modal.remove();
        });

        modal.querySelector('.cancel-modal').addEventListener('click', () => {
            modal.remove();
        });
    }

    async submitNewTask(formData, container) {
        try {
            const userId = window.app?.user?.id || 1;
            const taskData = {
                task_type: formData.get('task_type'),
                user_id: userId,
                project_id: parseInt(formData.get('project_id')),
                priority: formData.get('priority'),
                parameters: {}
            };

            const response = await API.post('/api/tasks/submit', taskData);
            
            if (response.task_id) {
                this.showSuccess('Task created successfully!');
                await this.loadTasks(container);
            } else {
                this.showError('Failed to create task');
            }
        } catch (error) {
            console.error('Error creating task:', error);
            this.showError('Error creating task');
        }
    }

    async cancelTask(taskId, container) {
        if (!confirm('Are you sure you want to cancel this task?')) {
            return;
        }

        try {
            const response = await API.post(`/api/tasks/cancel/${taskId}`);
            if (response.message) {
                this.showSuccess('Task cancelled successfully');
                if (container) await this.loadTasks(container);
            } else {
                this.showError('Failed to cancel task');
            }
        } catch (error) {
            console.error('Error cancelling task:', error);
            this.showError('Error cancelling task');
        }
    }

    showTaskResult(taskId) {
        const task = this.currentTasks.find(t => t.task_id === taskId);
        if (!task || !task.result) return;

        const modal = document.createElement('div');
        modal.className = 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50';
        modal.innerHTML = `
            <div class="bg-white rounded-lg p-6 w-full max-w-2xl max-h-[80vh] overflow-y-auto">
                <div class="flex justify-between items-center mb-4">
                    <h2 class="text-xl font-bold text-slate-800">Task Results</h2>
                    <button class="close-modal text-slate-400 hover:text-slate-600">
                        <i data-lucide="x" class="w-6 h-6"></i>
                    </button>
                </div>
                
                <div class="space-y-4">
                    ${Object.entries(task.result).map(([key, value]) => `
                        <div>
                            <h3 class="font-semibold text-slate-700 capitalize">${key.replace(/_/g, ' ')}</h3>
                            <p class="text-slate-600">${typeof value === 'object' ? JSON.stringify(value, null, 2) : value}</p>
                        </div>
                    `).join('')}
                </div>
                
                ${task.result.report_path ? `
                    <div class="mt-6 pt-4 border-t border-slate-200">
                        <a href="#" onclick="alert('Report download would be implemented here')" class="text-indigo-600 hover:text-indigo-800 font-medium">
                            📄 Download Full Report
                        </a>
                    </div>
                ` : ''}
            </div>
        `;
        
        document.body.appendChild(modal);
        modal.querySelector('.close-modal').addEventListener('click', () => {
            modal.remove();
        });
        if (window.initIcons) window.initIcons();
    }

    showSuccess(message) {
        this.showToast(message, 'success');
    }

    showError(message) {
        this.showToast(message, 'error');
    }

    showToast(message, type = 'info') {
        const toast = document.createElement('div');
        const bgColor = type === 'success' ? 'bg-green-500' : type === 'error' ? 'bg-red-500' : 'bg-blue-500';
        
        toast.className = `fixed top-4 right-4 ${bgColor} text-white px-6 py-3 rounded-lg shadow-lg z-50 transition-all transform translate-x-0`;
        toast.textContent = message;
        
        document.body.appendChild(toast);
        
        setTimeout(() => {
            toast.classList.add('translate-x-full', 'opacity-0');
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    startAutoRefresh(container) {
        // Refresh every 30 seconds for running tasks
        this.refreshInterval = setInterval(async () => {
            const hasRunningTasks = this.currentTasks.some(task => task.status === 'running');
            if (hasRunningTasks) {
                await this.loadTasks(container);
            }
        }, 30000);
    }

    destroy() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
        }
    }
}

// Export for ES6 modules
export { TasksPage };

