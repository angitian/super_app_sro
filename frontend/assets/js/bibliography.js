// frontend/assets/js/bibliography.js - Clean version without API dependencies
// This file provides UI functionality only - API calls handled by page-specific files

let citations = [];
let papers = new Map();

export function initBibliography() {
    console.log('?? Bibliography UI initialized');
    // Initialize bibliography UI components
}

export function addCitation(citation) {
    citations.push(citation);
    console.log('Adding citation:', citation);
}

export function updateCitations(newCitations) {
    citations = newCitations;
    console.log('Updated citations:', newCitations);
}

export function getCitations() {
    return citations;
}

export function clearCitations() {
    citations = [];
    console.log('Cleared citations');
}
