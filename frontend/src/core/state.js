/**
 * core/state.js
 * Centralized application state - single source of truth.
 * All modules import from here to share state.
 */

export const state = {
    currentUser: null,
    selectedProjects: [], // Array of selected Project IDs
    selectedSources: [],   // Array of selected Source IDs for fine-grained context
    selectedProjectId: null // Currently selected project ID
};

