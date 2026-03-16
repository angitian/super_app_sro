/**
 * utils/ui.js
 * Global UI helper functions
 */

export function closeModal(id) {
    const modal = document.getElementById(id);
    if (modal) modal.classList.add('hide');
}

export function openModal(id) {
    const modal = document.getElementById(id);
    if (modal) modal.classList.remove('hide');
}

// Attach to window so HTML inline handlers (onclick="") can call them
window.closeModal = closeModal;
window.openModal = openModal;
