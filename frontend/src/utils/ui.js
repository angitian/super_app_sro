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

/**
 * Displays a toast notification at the bottom-right of the screen.
 * @param {string} message - The message to display.
 * @param {string} type - 'success', 'error', or 'info' (default).
 */
export function showToast(message, type = 'info') {
    // Create the toast element
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;

    // Add it to the body
    document.body.appendChild(toast);

    // Style the toast dynamically (to avoid needing a separate CSS file for this)
    const style = document.createElement('style');
    style.innerHTML = `
        .toast {
            position: fixed;
            bottom: 20px;
            right: 20px;
            padding: 15px 25px;
            border-radius: 8px;
            color: white;
            font-size: 16px;
            font-weight: bold;
            z-index: 1000;
            opacity: 0;
            transform: translateY(20px);
            transition: opacity 0.3s ease, transform 0.3s ease;
        }
        .toast.show {
            opacity: 1;
            transform: translateY(0);
        }
        .toast-success { background-color: #28a745; }
        .toast-error { background-color: #dc3545; }
        .toast-info { background-color: #17a2b8; }
    `;
    document.head.appendChild(style);


    // Animate in
    setTimeout(() => {
        toast.classList.add('show');
    }, 10);

    // Automatically remove after 5 seconds
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => {
            toast.remove();
            style.remove(); // Clean up the style tag as well
        }, 300);
    }, 5000);
}