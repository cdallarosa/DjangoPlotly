/**
 * DSP Common Utilities
 * Shared functions across all DSP apps
 */

(function() {
    'use strict';

    /**
     * Get CSRF token from cookie
     */
    function getCsrfToken() {
        const name = 'csrftoken';
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    /**
     * Show toast notification
     */
    function showToast(message, type = 'info') {
        const toastContainer = document.getElementById('toast-container') || createToastContainer();

        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-bg-${type} border-0`;
        toast.setAttribute('role', 'alert');
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">${message}</div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;

        toastContainer.appendChild(toast);
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();

        toast.addEventListener('hidden.bs.toast', () => toast.remove());
    }

    /**
     * Create toast container if it doesn't exist
     */
    function createToastContainer() {
        const container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container position-fixed top-0 end-0 p-3';
        container.style.zIndex = '1050';
        document.body.appendChild(container);
        return container;
    }

    /**
     * Format date for display
     */
    function formatDate(dateString) {
        if (!dateString) return '';
        const date = new Date(dateString);
        return date.toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        });
    }

    /**
     * Format number with specified decimal places
     */
    function formatNumber(value, decimals = 2) {
        if (value === null || value === undefined || value === '') return '';
        return parseFloat(value).toFixed(decimals);
    }

    /**
     * Debounce function for search/filter inputs
     */
    function debounce(func, wait = 300) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    /**
     * Simple API call wrapper
     */
    async function apiCall(url, options = {}) {
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            }
        };

        const response = await fetch(url, { ...defaultOptions, ...options });

        if (!response.ok) {
            const error = await response.json().catch(() => ({ error: 'Request failed' }));
            throw new Error(error.error || `HTTP ${response.status}`);
        }

        return await response.json();
    }

    /**
     * Normalize project ID to SI-XXXXX format
     */
    function normalizeProjectId(projectId) {
        if (!projectId) return '';
        projectId = projectId.toString().trim().toUpperCase();

        // If already has SI- prefix, return as-is
        if (projectId.startsWith('SI-')) return projectId;

        // Remove any existing prefix and add SI-
        projectId = projectId.replace(/^(SI|FD|PD)-?/, '');
        return `SI-${projectId}`;
    }

    /**
     * Validate sample ID format
     */
    function validateSampleId(sampleId, type) {
        if (!sampleId) return false;

        const patterns = {
            'PD': /^PD\d+$/i,
            'UP': /^UP\d+$/i,
            'FB': /^FB\d+$/i,
            'SM': /^SM\d+$/i,
            'DN': /^DN\d+$/i
        };

        const pattern = patterns[type];
        return pattern ? pattern.test(sampleId.trim()) : false;
    }

    /**
     * Show loading spinner
     */
    function showLoading(elementId) {
        const element = document.getElementById(elementId);
        if (!element) return;

        element.innerHTML = `
            <div class="text-center py-5">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
                <p class="mt-2 text-muted">Loading data...</p>
            </div>
        `;
    }

    /**
     * Show error message
     */
    function showError(elementId, message) {
        const element = document.getElementById(elementId);
        if (!element) return;

        element.innerHTML = `
            <div class="alert alert-danger" role="alert">
                <i class="bi bi-exclamation-triangle-fill me-2"></i>
                ${message}
            </div>
        `;
    }

    // Export to window
    window.DSPUtils = {
        getCsrfToken,
        showToast,
        formatDate,
        formatNumber,
        debounce,
        apiCall,
        normalizeProjectId,
        validateSampleId,
        showLoading,
        showError
    };
})();
