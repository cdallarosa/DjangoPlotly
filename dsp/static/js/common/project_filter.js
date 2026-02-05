/**
 * Project Filter Component
 * Reusable project dropdown filter for DSP apps
 */

(function() {
    'use strict';

    class ProjectFilter {
        constructor(selectElementId, onChangeCallback) {
            this.selectElement = document.getElementById(selectElementId);
            this.onChangeCallback = onChangeCallback;
            this.projects = [];

            if (!this.selectElement) {
                console.error(`Project filter element #${selectElementId} not found`);
                return;
            }

            this.init();
        }

        async init() {
            // Load projects from API
            await this.loadProjects();

            // Set up change listener
            this.selectElement.addEventListener('change', () => {
                const selectedProject = this.selectElement.value;
                if (this.onChangeCallback) {
                    this.onChangeCallback(selectedProject);
                }
                this.updateURL(selectedProject);
            });

            // Load from URL parameter if present
            const urlParams = new URLSearchParams(window.location.search);
            const projectParam = urlParams.get('project');
            if (projectParam) {
                this.selectElement.value = projectParam;
                if (this.onChangeCallback) {
                    this.onChangeCallback(projectParam);
                }
            }
        }

        async loadProjects() {
            try {
                const response = await DSPUtils.apiCall('/dsp/api/projects/');
                this.projects = response.data || [];
                this.render();
            } catch (error) {
                console.error('Failed to load projects:', error);
                DSPUtils.showToast('Failed to load projects', 'danger');
            }
        }

        render() {
            // Clear existing options except "All Projects"
            this.selectElement.innerHTML = '<option value="">All Projects</option>';

            // Add project options
            this.projects.forEach(project => {
                const option = document.createElement('option');
                option.value = project;
                option.textContent = project;
                this.selectElement.appendChild(option);
            });
        }

        updateURL(projectId) {
            const url = new URL(window.location);
            if (projectId) {
                url.searchParams.set('project', projectId);
            } else {
                url.searchParams.delete('project');
            }
            window.history.pushState({}, '', url);
        }

        getSelected() {
            return this.selectElement.value;
        }

        setSelected(projectId) {
            this.selectElement.value = projectId;
            if (this.onChangeCallback) {
                this.onChangeCallback(projectId);
            }
        }
    }

    // Export to window
    window.ProjectFilter = ProjectFilter;
})();
