import { API } from '../../core/api.js';

let selectedSources = new Set();
let projectThreads = [];
let isCollapsed = false;
let sidebarWidth = 320;

export async function initSidebar() {
    const sidebar = document.getElementById('app-sidebar');
    if (!sidebar) return;

    // Load persisted settings
    const savedWidth = localStorage.getItem('research_sidebar_width');
    const savedCollapsed = localStorage.getItem('research_sidebar_collapsed');
    
    if (savedWidth) sidebarWidth = parseInt(savedWidth);
    if (savedCollapsed === 'true') isCollapsed = true;

    // Window-level listeners only once
    if (!window.sidebarInitialized) {
        window.addEventListener('chatThreadCreated', (e) => {
            loadThreads();
        });

        window.addEventListener('projectChanged', async (e) => {
            const newProjectId = e.detail.projectId;
            if (newProjectId) {
                loadThreads();
                await loadFiles();
                // Update dropdown selection
                const selector = document.getElementById('project-selector');
                if (selector) {
                    selector.value = newProjectId;
                }
            }
        });
        window.sidebarInitialized = true;
    }

    const wrapper = document.getElementById('sidebar-wrapper');
    if (wrapper) {
        wrapper.style.width = isCollapsed ? '64px' : `${sidebarWidth}px`;
        const toggleBtn = document.getElementById('sidebar-toggle');
        if (toggleBtn) {
            toggleBtn.style.transform = isCollapsed ? 'rotate(180deg)' : 'rotate(0deg)';
        }
    }

    renderSidebarContent();
    setupEventListeners();
    setupResizing();
    
    // Load projects to dropdown
    await loadProjectsToDropdown();

    const projectId = window.app?.selectedProjectId;
    if (projectId) {
        await loadThreads();
        await loadFiles();
    }
}

function renderSidebarContent() {
    console.log("sidebar.js: renderSidebarContent started, isCollapsed:", isCollapsed);
    const sidebar = document.getElementById('app-sidebar');
    if (!sidebar) return;

    if (isCollapsed) {
        sidebar.innerHTML = `
            <div class="flex flex-col h-full bg-slate-50 border-r items-center py-4 gap-4">
                <!-- Top: New Chat -->
                <button id="new-chat-btn" class="w-10 h-10 bg-indigo-600 hover:bg-indigo-700 text-white rounded-full flex items-center justify-center transition-colors shadow-sm tooltip" title="สร้างแชทใหม่">
                    <i data-lucide="plus" class="w-6 h-6"></i>
                </button>
                <div class="w-8 h-[1px] bg-slate-200"></div>
                
                <!-- Middle: Recent Research Icons -->
                <div id="recent-threads-list" class="flex-1 flex flex-col items-center gap-3 overflow-y-auto w-full px-2 custom-scrollbar">
                    <i data-lucide="loader-2" class="w-5 h-5 text-slate-400 animate-spin"></i>
                </div>

                <!-- Bottom: Files/System Icons -->
                <div class="w-8 h-[1px] bg-slate-200 mt-auto"></div>
                <div class="pb-6 flex flex-col items-center gap-4">
                    <button id="manage-projects-btn-collapsed" class="p-2 hover:bg-slate-200 rounded-lg text-slate-400 tooltip" title="จัดการโปรเจกต์">
                        <i data-lucide="settings" class="w-5 h-5"></i>
                    </button>
                    <button class="p-2 hover:bg-slate-200 rounded-lg text-slate-400 tooltip" title="ไฟล์ในโปรเจกต์">
                        <i data-lucide="file-text" class="w-5 h-5"></i>
                    </button>
                </div>
            </div>
        `;
    } else {
        sidebar.innerHTML = `
            <div class="flex flex-col h-full bg-slate-50 border-r overflow-hidden">
                <!-- New Chat Button -->
                <div class="p-4 border-b bg-white shrink-0">
                    <button id="new-chat-btn" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-2 px-4 rounded-lg flex items-center justify-center gap-2 transition-colors shadow-sm">
                        <i data-lucide="plus-circle" class="w-4 h-4"></i>
                        <span>สร้างแชทใหม่ (New Chat)</span>
                    </button>
                </div>

                <!-- Recent Chats Section (Middle - Flexible) -->
                <div class="flex flex-col flex-1 min-h-0 border-b overflow-hidden">
                    <div class="p-4 pb-2 shrink-0">
                        <div class="flex items-center justify-between mb-2">
                            <h3 class="text-xs font-semibold text-slate-500 uppercase tracking-wider">แชทล่าสุด (Recent Research)</h3>
                            <button id="manage-projects-btn" class="p-1.5 hover:bg-slate-200 rounded-lg text-slate-400 transition-colors tooltip" title="จัดการโปรเจกต์">
                                <i data-lucide="settings" class="w-3.5 h-3.5"></i>
                            </button>
                        </div>
                        <!-- Project Selector -->
                        <div class="mb-2">
                            <select id="project-selector" class="w-full text-xs bg-white border border-slate-200 rounded px-2 py-1.5 focus:outline-none focus:ring-2 focus:ring-indigo-500">
                                <option value="">เลือกโปรเจกต์...</option>
                            </select>
                        </div>
                    </div>
                    <ul id="recent-threads-list" class="flex-1 overflow-y-auto px-2 space-y-1 mb-2 custom-scrollbar">
                        <li class="px-3 py-2 text-sm text-slate-400 italic text-center">กำลังโหลด...</li>
                    </ul>
                </div>

                <div class="flex flex-col shrink-0 max-h-80 border-t bg-white overflow-hidden">
                    <div class="p-4 pb-2 shrink-0">
                        <div class="flex items-center justify-between mb-2">
                            <h3 class="text-xs font-semibold text-slate-500 uppercase tracking-wider">ไฟล์วิจัย (Sources)</h3>
                            <div class="flex gap-1">
                                <input type="file" id="sidebar-file-upload" multiple accept=".pdf" class="hidden">
                                <button id="sidebar-upload-btn" class="p-1 hover:bg-slate-100 rounded text-indigo-600 tooltip" title="อัปโหลด PDF">
                                    <i data-lucide="upload-cloud" class="w-3.5 h-3.5"></i>
                                </button>
                            </div>
                        </div>
                        <div class="flex gap-2">
                            <button id="select-all" class="text-[10px] bg-slate-200 hover:bg-slate-300 text-slate-700 px-1.5 py-0.5 rounded transition-colors">ทั้งหมด</button>
                            <button id="select-none" class="text-[10px] bg-slate-200 hover:bg-slate-300 text-slate-700 px-1.5 py-0.5 rounded transition-colors">ไม่เลือก</button>
                        </div>
                    </div>
                    <ul id="file-list" class="flex-1 overflow-y-auto px-2 space-y-1 custom-scrollbar">
                        <li class="px-3 py-2 text-sm text-slate-400 italic text-center">กำลังโหลดไฟล์...</li>
                    </ul>
                    
                    <div class="p-4 bg-white border-t shrink-0">
                        <button id="start-chat" class="w-full bg-green-600 hover:bg-green-700 text-white font-medium py-2.5 rounded-lg transition-all disabled:bg-slate-300 shadow-sm" disabled>
                            เริ่มแชท (เลือกแล้ว 0 ไฟล์)
                        </button>
                    </div>
                </div>
            </div>
        `;
    }

    if (window.lucide) window.lucide.createIcons();
}

function setupEventListeners() {
    const newChatBtn = document.getElementById('new-chat-btn');
    if (newChatBtn) newChatBtn.onclick = () => startNewChat();

    const manageBtn = document.getElementById('manage-projects-btn');
    if (manageBtn) manageBtn.onclick = () => window.app.navigate('manage');

    const manageBtnCollapsed = document.getElementById('manage-projects-btn-collapsed');
    if (manageBtnCollapsed) manageBtnCollapsed.onclick = () => window.app.navigate('manage');

    const uploadBtn = document.getElementById('sidebar-upload-btn');
    const fileInput = document.getElementById('sidebar-file-upload');
    if (uploadBtn && fileInput) {
        uploadBtn.onclick = () => fileInput.click();
        fileInput.onchange = async (e) => {
            const files = Array.from(e.target.files);
            await uploadFiles(files);
            fileInput.value = '';
        };
    }

    const extractBtn = document.getElementById('sidebar-extract-btn');
    if (extractBtn) {
        extractBtn.onclick = async () => {
            const projectId = window.app?.selectedProjectId;
            if (!projectId) return;
            try {
                await API.post(`/process/start?project_id=${projectId}&user_id=${window.app.user.id}`, {});
                alert("เริ่มการสกัดข้อมูลแล้ว ระบบกำลังทำงานในพื้นหลัง...");
                await loadFiles(projectId);
            } catch (err) {
                alert("เกิดข้อผิดพลาดในการสกัดข้อมูล: " + err.message);
            }
        };
    }

    const startChatBtn = document.getElementById('start-chat');
    if (startChatBtn) startChatBtn.onclick = () => startChat();

    const selectAllBtn = document.getElementById('select-all');
    if (selectAllBtn) {
        selectAllBtn.onclick = () => {
            document.querySelectorAll('.source-checkbox').forEach(cb => {
                cb.checked = true;
                selectedSources.add(parseInt(cb.dataset.sourceId));
            });
            updateSelectionState();
            syncSourcesToCurrentThread();
        };
    }

    const selectNoneBtn = document.getElementById('select-none');
    if (selectNoneBtn) {
        selectNoneBtn.onclick = () => {
            document.querySelectorAll('.source-checkbox').forEach(cb => cb.checked = false);
            selectedSources.clear();
            updateSelectionState();
            syncSourcesToCurrentThread();
        };
    }

    const toggleBtn = document.getElementById('sidebar-toggle');
    if (toggleBtn) {
        toggleBtn.onclick = () => {
            isCollapsed = !isCollapsed;
            localStorage.setItem('research_sidebar_collapsed', isCollapsed);
            
            const wrapper = document.getElementById('sidebar-wrapper');
            if (wrapper) {
                wrapper.style.width = isCollapsed ? '64px' : `${sidebarWidth}px`;
                toggleBtn.style.transform = isCollapsed ? 'rotate(180deg)' : 'rotate(0deg)';
                
                // Re-render content after transition starts
                setTimeout(() => {
                    renderSidebarContent();
                    setupEventListeners();
                    const projectId = window.app?.selectedProjectId;
                    if (projectId) {
                        loadThreads();
                        loadFiles();
                    }
                    // Load projects to dropdown
                    loadProjectsToDropdown();
                }, 150);
            }
        };
    }
}

function setupResizing() {
    const resizer = document.getElementById('sidebar-resizer');
    const wrapper = document.getElementById('sidebar-wrapper');
    if (!resizer || !wrapper) return;

    let isResizing = false;

    // Use named functions for window listeners so we can remove them if needed
    // or just ensure they are only added once.
    // However, since they depend on local variables in this scope, 
    // it's better to manage a global flag or check.
    
    resizer.onmousedown = (e) => {
        if (isCollapsed) return;
        isResizing = true;
        document.body.style.cursor = 'col-resize';
        document.body.style.userSelect = 'none';
        wrapper.classList.remove('transition-[width]'); 
    };

    if (!window.resizingInitialized) {
        window.addEventListener('mousemove', (e) => {
            if (!isResizing) return;
            
            let newWidth = e.clientX;
            if (newWidth < 200) newWidth = 200;
            if (newWidth > 600) newWidth = 600;
            
            sidebarWidth = newWidth;
            const currentWrapper = document.getElementById('sidebar-wrapper');
            if (currentWrapper) currentWrapper.style.width = `${sidebarWidth}px`;
        });

        window.addEventListener('mouseup', () => {
            if (!isResizing) return;
            isResizing = false;
            document.body.style.cursor = '';
            document.body.style.userSelect = '';
            
            const currentWrapper = document.getElementById('sidebar-wrapper');
            if (currentWrapper) {
                currentWrapper.classList.add('transition-[width]');
            }
            localStorage.setItem('research_sidebar_width', sidebarWidth);
        });
        
        window.resizingInitialized = true;
    }
}

let currentThreadId = null;

async function loadThreads(projectId = null) {
    try {
        // Load global threads for recent research (no project filter)
        const result = await API.get(`/research/chat/threads`);
        projectThreads = result.data || [];
        const threadsList = document.getElementById('recent-threads-list');
        if (!threadsList) return;
        
        if (projectThreads.length === 0) {
            threadsList.innerHTML = isCollapsed 
                ? '' 
                : '<li class="px-3 py-2 text-sm text-slate-400 italic text-center">ไม่มีแชทล่าสุด</li>';
            return;
        }

        if (isCollapsed) {
            threadsList.innerHTML = projectThreads.map(t => {
                const isActive = t.id === currentThreadId;
                return `
                    <div class="thread-item-collapsed p-2 rounded-lg cursor-pointer transition-colors ${isActive ? 'bg-indigo-100 text-indigo-600' : 'text-slate-400 hover:bg-indigo-50 hover:text-indigo-500'} tooltip" 
                         title="${t.title || 'แชทที่ไม่มีชื่อ'} (${t.source_count || 0} sources)" data-thread-id="${t.id}">
                        <i data-lucide="message-square" class="w-5 h-5"></i>
                    </div>
                `;
            }).join('');
        } else {
            threadsList.innerHTML = projectThreads.map(t => {
                const isActive = t.id === currentThreadId;
                return `
                    <li class="thread-item px-3 py-2 text-sm ${isActive ? 'bg-indigo-100 border-indigo-200 text-indigo-900 font-medium' : 'text-slate-700 hover:bg-indigo-50 border-transparent'} rounded-md cursor-pointer transition-colors border group flex items-center justify-between gap-2" 
                        data-thread-id="${t.id}">
                        <div class="flex items-center gap-2 min-w-0 flex-1">
                            <i data-lucide="message-square" class="w-3.5 h-3.5 shrink-0 ${isActive ? 'text-indigo-600' : 'text-slate-400 group-hover:text-indigo-500'}"></i>
                            <span class="truncate thread-title" title="${t.title || 'แชทที่ไม่มีชื่อ'}">${t.title || 'แชทที่ไม่มีชื่อ'}</span>
                            <input type="text" class="thread-rename-input hidden w-full bg-white border border-indigo-300 rounded px-1 py-0.5 text-xs outline-none" value="${t.title || 'แชทที่ไม่มีชื่อ'}">
                        </div>
                        <div class="flex items-center gap-1">
                            <span class="text-[9px] text-slate-400">${t.source_count || 0} sources</span>
                            <button class="rename-thread-btn p-1 hover:text-indigo-600" data-thread-id="${t.id}" title="เปลี่ยนชื่อ">
                                <i data-lucide="edit-3" class="w-3 h-3 pointer-events-none"></i>
                            </button>
                            <button class="delete-thread-btn p-1 hover:text-red-600" data-thread-id="${t.id}" title="ลบ">
                                <i data-lucide="trash-2" class="w-3 h-3 pointer-events-none"></i>
                            </button>
                        </div>
                    </li>
                `;
            }).join('');
        }

        if (window.lucide) window.lucide.createIcons();

        // Add click handlers for threads
        const items = isCollapsed ? threadsList.querySelectorAll('.thread-item-collapsed') : threadsList.querySelectorAll('.thread-item');
        items.forEach(item => {
            item.onclick = (e) => {
                if (!isCollapsed && (e.target.closest('.delete-thread-btn') || e.target.closest('.rename-thread-btn') || e.target.closest('.thread-rename-input'))) return;
                loadThread(parseInt(item.dataset.threadId));
            };
        });

        // Add rename handlers
        threadsList.querySelectorAll('.rename-thread-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                e.preventDefault();
                
                const item = btn.closest('.thread-item');
                const titleSpan = item.querySelector('.thread-title');
                const renameInput = item.querySelector('.thread-rename-input');
                
                console.log("Rename clicked for thread:", btn.dataset.threadId);
                
                // Hide span, show input
                titleSpan.classList.add('hidden');
                renameInput.classList.remove('hidden');
                renameInput.focus();
                renameInput.select();

                let isSaving = false;

                const handleRename = async () => {
                    if (isSaving) return;
                    const newTitle = renameInput.value.trim();
                    const oldTitle = titleSpan.textContent;
                    
                    if (newTitle && newTitle !== oldTitle) {
                        isSaving = true;
                        const threadId = parseInt(btn.dataset.threadId);
                        
                        // Update UI immediately for responsiveness
                        titleSpan.textContent = newTitle;
                        titleSpan.title = newTitle;
                        
                        try {
                            console.log(`Renaming thread ${threadId} to: ${newTitle}`);
                            const success = await renameThread(threadId, newTitle);
                            if (!success) {
                                // Rollback on failure
                                titleSpan.textContent = oldTitle;
                                titleSpan.title = oldTitle;
                                alert("ไม่สามารถเปลี่ยนชื่อแชทได้ กรุณาลองใหม่อีกครั้ง");
                            }
                        } catch (err) {
                            console.error("Rename failed:", err);
                            titleSpan.textContent = oldTitle;
                            titleSpan.title = oldTitle;
                        }
                    }
                    titleSpan.classList.remove('hidden');
                    renameInput.classList.add('hidden');
                };

                // Remove existing listeners before adding new ones
                renameInput.onblur = handleRename;
                renameInput.onkeydown = (e) => {
                    if (e.key === 'Enter') {
                        e.preventDefault();
                        handleRename();
                    }
                    if (e.key === 'Escape') {
                        e.preventDefault();
                        renameInput.value = titleSpan.textContent;
                        titleSpan.classList.remove('hidden');
                        renameInput.classList.add('hidden');
                    }
                };
            });
        });

        // Add delete handlers
        threadsList.querySelectorAll('.delete-thread-btn').forEach(btn => {
            btn.onclick = async (e) => {
                e.stopPropagation();
                const threadId = parseInt(btn.dataset.threadId);
                if (confirm('คุณแน่ใจหรือไม่ว่าต้องการลบเซสชันการแชทนี้?')) {
                    await deleteThread(threadId);
                }
            };
        });
    } catch (err) {
        console.error("Error loading threads:", err);
    }
}

async function renameThread(threadId, newTitle) {
    try {
        const result = await API.patch(`/research/chat/thread/${threadId}/rename`, { title: newTitle });
        if (result.status === 'success') {
            // Update local state so it persists across local re-renders
            const thread = projectThreads.find(t => t.id === threadId);
            if (thread) thread.title = newTitle;
            return true;
        }
        return false;
    } catch (err) {
        console.error("Error renaming thread:", err);
        return false;
    }
}

async function loadProjectsToDropdown() {
    const selector = document.getElementById('project-selector');
    if (!selector) return;
    
    try {
        const result = await API.get(`/projects?user_id=${window.app.user.id}`);
        if (result.status === 'success') {
            selector.innerHTML = '<option value="">เลือกโปรเจกต์...</option>';
            result.data.forEach(project => {
                const option = document.createElement('option');
                option.value = project.id;
                option.textContent = project.project_name;
                if (project.id == window.app?.selectedProjectId) {
                    option.selected = true;
                }
                selector.appendChild(option);
            });
            
            // Add event listener
            selector.onchange = (e) => {
                const projectId = e.target.value;
                if (projectId) {
                    window.app.setSelectedProject(parseInt(projectId));
                }
            };
        }
    } catch (err) {
        console.error("Error loading projects to dropdown:", err);
    }
}

async function loadFiles() {
    try {
        const list = document.getElementById('file-list');
        if (!list) return;
        
        // Get all projects with their sources
        const result = await API.get(`/projects/tree?user_id=${window.app.user.id}`);
        const projects = result.data || [];
        
        if (!projects || projects.length === 0) {
            list.innerHTML = '<li class="p-3 text-gray-500 text-sm italic text-center">ไม่พบโปรเจกต์</li>';
            return;
        }
        
        // Filter out projects with no sources
        const projectsWithSources = projects.filter(p => p.sources && p.sources.length > 0);
        
        if (projectsWithSources.length === 0) {
            list.innerHTML = '<li class="p-3 text-gray-500 text-sm italic text-center">ไม่มีไฟล์ในโปรเจกต์<br><button class="mt-2 text-xs bg-indigo-600 text-white pxomb-2 rounded" onclick="window.app.navigate(\'manage\')">อัปโหลดไฟล์</button></li>';
            return;
        }
        
        list.innerHTML = '';
        
        projectsWithSources.forEach(project => {
            const projectId = project.id;
            const projectName = project.project_name;
            const sources = project.sources;
            
            // Create project container
            const projectLi = document.createElement('li');
            projectLi.className = 'project-group mb-2';
            
            // Count selected sources in this project
            const selectedInProject = sources.filter(s => selectedSources.has(s.id ?? s.source_id)).length;
            
            projectLi.innerHTML = `
                <div class="project-header px-2 py-1.5 bg-slate-100 rounded-md cursor-pointer hover:bg-slate-200 transition-colors" data-project-id="${projectId}">
                    <div class="flex items-center justify-between">
                        <div class="flex items-center gap-2">
                            <i data-lucide="chevron-right" class="w-3.5 h-3.5 text-slate-500 transition-transform project-chevron"></i>
                            <i data-lucide="folder" class="w-3.5 h-3.5 text-blue-500"></i>
                            <span class="text-xs font-medium text-slate-700">${projectName}</span>
                            <span class="text-[9px] text-slate-500">(${sources.length} ไฟล์)</span>
                        </div>
                        <div class="text-[9px] text-indigo-600 font-medium">
                            ${selectedInProject > 0 ? `เลือก ${selectedInProject}` : ''}
                        </div>
                    </div>
                </div>
                <div class="project-sources hidden" data-project-id="${projectId}">
                    ${sources.map(source => {
                        const sourceId = source.id ?? source.source_id;
                        const status = source.status || 'pending';
                        const isProcessing = status === 'processing';
                        const isSelected = selectedSources.has(sourceId);
                        
                        return `
                            <label class="flex items-start cursor-pointer gap-2 px-3 py-1 hover:bg-white hover:shadow-sm rounded-md transition-all border border-transparent hover:border-slate-200 group">
                                <input type="checkbox" class="source-checkbox mt-1 form-checkbox h-3.5 w-3.5 text-indigo-600 rounded border-slate-300" data-source-id="${sourceId}" ${status !== 'completed' ? 'disabled' : ''} ${isSelected ? 'checked' : ''}>
                                <div class="flex-1 min-w-0">
                                    <div class="font-semibold text-slate-700 text-xs truncate group-hover:text-indigo-600">${source.ai_title || source.filename || 'Untitled'}</div>
                                    <div class="flex items-center gap-1.5 mt-0.5">
                                        <div class="text-[9px] text-slate-400 truncate font-mono flex-1">${source.filename}</div>
                                        ${isProcessing ? `
                                            <div class="flex items-center gap-1 text-[9px] text-blue-500 font-bold animate-pulse">
                                                <i data-lucide="loader-2" class="w-2.5 h-2.5 animate-spin"></i>
                                                <span>Processing...</span>
                                            </div>
                                        ` : `<div class="text-[9px] ${status === 'completed' ? 'text-emerald-500' : 'text-amber-500'} font-bold uppercase">${status}</div>`}
                                    </div>
                                </div>
                            </label>
                        `;
                    }).join('')}
                </div>
            `;
            
            list.appendChild(projectLi);
        });
        
        // Add event listeners for project expansion
        document.querySelectorAll('.project-header').forEach(header => {
            header.onclick = () => {
                const projectId = header.dataset.projectId;
                const sourcesDiv = document.querySelector(`.project-sources[data-project-id="${projectId}"]`);
                const chevron = header.querySelector('.project-chevron');
                
                if (sourcesDiv.classList.contains('hidden')) {
                    sourcesDiv.classList.remove('hidden');
                    chevron.style.transform = 'rotate(90deg)';
                } else {
                    sourcesDiv.classList.add('hidden');
                    chevron.style.transform = 'rotate(0deg)';
                }
            };
        });
        
        // Add event listeners for source checkboxes
        document.querySelectorAll('.source-checkbox').forEach(checkbox => {
            checkbox.onchange = () => {
                const sourceId = parseInt(checkbox.dataset.sourceId);
                if (checkbox.checked) {
                    selectedSources.add(sourceId);
                } else {
                    selectedSources.delete(sourceId);
                }
                updateSelectionState();
                updateProjectSelectionCounts();
            };
        });
        
        if (window.lucide) window.lucide.createIcons();
        
        // Auto-expand first project
        const firstProjectHeader = document.querySelector('.project-header');
        if (firstProjectHeader) {
            firstProjectHeader.click();
        }
        
        updateSelectionState();

    } catch (err) {
        console.error("Sidebar Files Error:", err);
        const list = document.getElementById('file-list');
        if (list) {
            list.innerHTML = '<li class="p-3 text-red-500 text-sm">เกิดข้อผิดพลาดในการโหลดไฟล์</li>';
        }
    }
}

function updateProjectSelectionCounts() {
    document.querySelectorAll('.project-group').forEach(projectGroup => {
        const projectId = projectGroup.querySelector('.project-header').dataset.projectId;
        const checkboxes = projectGroup.querySelectorAll('.source-checkbox');
        const selectedCount = Array.from(checkboxes).filter(cb => cb.checked).length;
        const countSpan = projectGroup.querySelector('.project-header .text-indigo-600');
        if (countSpan) {
            countSpan.textContent = selectedCount > 0 ? `เลือก ${selectedCount}` : '';
        }
    });
}

async function uploadFiles(files) {
    if (!files.length) return;
    const projectId = window.app?.selectedProjectId;
    if (!projectId) return;

    const pdfFiles = files.filter((f) => f.name.toLowerCase().endsWith('.pdf'));
    if (!pdfFiles.length) {
        alert("กรุณาอัปโหลดไฟล์ PDF เท่านั้น");
        return;
    }

    const formData = new FormData();
    pdfFiles.forEach(f => formData.append('files', f));
    formData.append('project_id', projectId);
    formData.append('user_id', window.app.user.id);

    try {
        await API.upload('/upload', formData);
        await loadFiles();
    } catch (err) {
        alert("อัปโหลดไม่สำเร็จ: " + err.message);
    }
}

async function deleteThread(threadId) {
    try {
        const result = await API.delete(`/research/chat/thread/${threadId}`);
        if (result.status === 'success') {
            if (currentThreadId === threadId) {
                startNewChat();
            }
            await loadThreads();
        }
    } catch (err) {
        console.error("Error deleting thread:", err);
    }
}

async function loadThread(threadId) {
    currentThreadId = threadId;
    // Update active state in sidebar immediately for UX
    document.querySelectorAll('.thread-item').forEach(item => {
        const isActive = parseInt(item.dataset.threadId) === threadId;
        item.classList.toggle('bg-indigo-100', isActive);
        item.classList.toggle('border-indigo-200', isActive);
        item.classList.toggle('text-indigo-900', isActive);
        item.classList.toggle('font-medium', isActive);
    });

    try {
        const result = await API.get(`/research/chat/thread/${threadId}`);
        if (result.status === 'success') {
            const { thread, history } = result;
            
            // 1. Update source selection
            const savedSourceIds = thread.selected_source_ids || [];
            
            // Fix potential id confusion and restore checkboxes
            selectedSources.clear();
            savedSourceIds.forEach(id => selectedSources.add(parseInt(id)));

            document.querySelectorAll('.source-checkbox').forEach(cb => {
                cb.checked = selectedSources.has(parseInt(cb.dataset.sourceId));
            });
            updateSelectionState();

            // 2. Dispatch event to load history in chat window
            window.dispatchEvent(new CustomEvent('loadChatThread', {
                detail: {
                    threadId: thread.id,
                    history: history,
                    selectedSourceIds: Array.from(selectedSources)
                }
            }));

            // 3. Switch to chat tab
            const chatTab = document.querySelector('[data-tab="chat"]');
            if (chatTab) chatTab.click();
        }
    } catch (err) {
        console.error("Error loading thread details:", err);
    }
}

function startNewChat() {
    currentThreadId = null;
    // Reset state for new chat
    selectedSources.clear();
    document.querySelectorAll('.source-checkbox').forEach(cb => {
        cb.checked = true;
        selectedSources.add(parseInt(cb.dataset.sourceId));
    });
    updateSelectionState();

    window.dispatchEvent(new CustomEvent('startNewChat'));
    
    const chatTab = document.querySelector('[data-tab="chat"]');
    if (chatTab) chatTab.click();
}

function syncSourcesToCurrentThread() {
    // If we are in an active thread, we might want to auto-update backend
    // but the route_request logic in dispatcher already handles updating thread sources
    // if they change in the request. For pure UI consistency, we can notify chat component.
    window.dispatchEvent(new CustomEvent('sourcesSelected', {
        detail: {
            sourceIds: Array.from(selectedSources)
        }
    }));
}

function updateSelectionState() {
    const startButton = document.getElementById('start-chat');
    if (!startButton) return;
    const count = selectedSources.size;
    startButton.textContent = `เริ่มแชท (เลือกแล้ว ${count} ไฟล์)`;
    startButton.disabled = count === 0;
}

function startChat() {
    if (selectedSources.size === 0) {
        alert("กรุณาเลือกไฟล์อย่างน้อย 1 ไฟล์เพื่อเริ่มแชท");
        return;
    }
    
    window.dispatchEvent(new CustomEvent('sourcesSelected', {
        detail: {
            sourceIds: Array.from(selectedSources)
        }
    }));
    
    const chatTab = document.querySelector('[data-tab="chat"]');
    if (chatTab) chatTab.click();
}

export { selectedSources };
