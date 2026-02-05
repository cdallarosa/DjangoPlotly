/**
 * Sample Autocomplete Component
 * Typeahead for sample IDs (UP, FB, PD samples)
 */

(function() {
    'use strict';

    class SampleAutocomplete {
        constructor(inputElementId, options = {}) {
            this.inputElement = document.getElementById(inputElementId);
            this.options = {
                sampleTypes: options.sampleTypes || ['UP', 'FB', 'PD'], // Which types to search
                minChars: 2,
                onSelect: options.onSelect || null,
                placeholder: options.placeholder || 'Start typing sample ID...',
                ...options
            };

            if (!this.inputElement) {
                console.error(`Sample autocomplete element #${inputElementId} not found`);
                return;
            }

            this.resultsElement = null;
            this.cache = new Map();
            this.currentQuery = '';
            this.selectedIndex = -1;

            this.init();
        }

        init() {
            // Set placeholder
            this.inputElement.placeholder = this.options.placeholder;

            // Create results dropdown
            this.resultsElement = document.createElement('div');
            this.resultsElement.className = 'autocomplete-results list-group position-absolute';
            this.resultsElement.style.cssText = 'z-index: 1000; max-height: 300px; overflow-y: auto; display: none;';
            this.inputElement.parentNode.style.position = 'relative';
            this.inputElement.parentNode.appendChild(this.resultsElement);

            // Event listeners
            this.inputElement.addEventListener('input', DSPUtils.debounce(
                (e) => this.handleInput(e),
                300
            ));

            this.inputElement.addEventListener('keydown', (e) => this.handleKeydown(e));

            this.inputElement.addEventListener('blur', () => {
                // Delay to allow click on results
                setTimeout(() => this.hideResults(), 200);
            });
        }

        async handleInput(e) {
            const query = e.target.value.trim().toUpperCase();

            if (query.length < this.options.minChars) {
                this.hideResults();
                return;
            }

            this.currentQuery = query;

            // Check cache first
            if (this.cache.has(query)) {
                this.displayResults(this.cache.get(query));
                return;
            }

            // Fetch from API
            try {
                const params = new URLSearchParams({
                    q: query,
                    types: this.options.sampleTypes.join(','),
                    limit: 20
                });

                const response = await DSPUtils.apiCall(
                    `/dsp/api/samples/autocomplete/?${params}`
                );

                const results = response.data || [];
                this.cache.set(query, results);
                this.displayResults(results);
            } catch (error) {
                console.error('Autocomplete search failed:', error);
            }
        }

        displayResults(results) {
            if (results.length === 0) {
                this.resultsElement.innerHTML = '<div class="list-group-item text-muted">No samples found</div>';
                this.showResults();
                return;
            }

            this.resultsElement.innerHTML = '';
            this.selectedIndex = -1;

            results.forEach((sample, index) => {
                const item = document.createElement('a');
                item.href = '#';
                item.className = 'list-group-item list-group-item-action';
                item.dataset.index = index;

                item.innerHTML = `
                    <div class="d-flex justify-content-between align-items-center">
                        <div>
                            <strong>${sample.sample_id}</strong>
                            ${sample.project_id ? `<span class="text-muted ms-2">${sample.project_id}</span>` : ''}
                        </div>
                        ${sample.description ? `<small class="text-muted">${sample.description}</small>` : ''}
                    </div>
                `;

                item.addEventListener('click', (e) => {
                    e.preventDefault();
                    this.selectResult(sample);
                });

                this.resultsElement.appendChild(item);
            });

            this.showResults();
        }

        handleKeydown(e) {
            const items = this.resultsElement.querySelectorAll('.list-group-item');

            if (items.length === 0) return;

            switch (e.key) {
                case 'ArrowDown':
                    e.preventDefault();
                    this.selectedIndex = Math.min(this.selectedIndex + 1, items.length - 1);
                    this.highlightItem();
                    break;

                case 'ArrowUp':
                    e.preventDefault();
                    this.selectedIndex = Math.max(this.selectedIndex - 1, 0);
                    this.highlightItem();
                    break;

                case 'Enter':
                    e.preventDefault();
                    if (this.selectedIndex >= 0) {
                        const selectedItem = items[this.selectedIndex];
                        const sampleId = selectedItem.querySelector('strong').textContent;
                        // Find sample in cache
                        const results = this.cache.get(this.currentQuery) || [];
                        const sample = results[this.selectedIndex];
                        if (sample) {
                            this.selectResult(sample);
                        }
                    }
                    break;

                case 'Escape':
                    this.hideResults();
                    break;
            }
        }

        highlightItem() {
            const items = this.resultsElement.querySelectorAll('.list-group-item');
            items.forEach((item, index) => {
                if (index === this.selectedIndex) {
                    item.classList.add('active');
                } else {
                    item.classList.remove('active');
                }
            });
        }

        selectResult(sample) {
            this.inputElement.value = sample.sample_id;
            this.hideResults();

            if (this.options.onSelect) {
                this.options.onSelect(sample);
            }
        }

        showResults() {
            this.resultsElement.style.display = 'block';
        }

        hideResults() {
            this.resultsElement.style.display = 'none';
            this.selectedIndex = -1;
        }

        clear() {
            this.inputElement.value = '';
            this.hideResults();
        }
    }

    // Export to window
    window.SampleAutocomplete = SampleAutocomplete;
})();
