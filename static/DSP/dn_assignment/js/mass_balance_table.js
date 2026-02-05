/**
 * Mass Balance Table Manager
 * Handles mass balance data entry, calculations, and auto-save
 */

class MassBalanceTable {
    constructor(tableElementId) {
        this.tableElementId = tableElementId;
        this.table = null;
        this.saveTimeout = null;
        this.changedRows = new Set();

        // Auto-refresh properties
        this.autoRefreshInterval = null;
        this.autoRefreshDelay = 60000; // 1 minute in milliseconds
        this.isUserEditing = false;
        this.lastUpdateTime = null;

        this.init();
    }

    init() {
        // Initialize table
        this.initTable();

        // Load data
        this.loadData();

        // Setup auto-refresh toggle
        this.setupAutoRefreshToggle();

        // Start auto-refresh
        this.startAutoRefresh();
    }

    initTable() {
        this.table = new Tabulator(`#${this.tableElementId}`, {
            height: '700px',
            layout: 'fitColumns',
            placeholder: 'Loading mass balance data...',
            clipboard: true,  // Enable clipboard
            clipboardPasteAction: 'replace',  // Replace cell values on paste
            columns: [
                {
                    title: 'DN#',
                    field: 'dn',
                    width: 100,
                    frozen: true,
                    headerFilter: 'number',
                    headerFilterPlaceholder: 'Filter...',
                    formatter: (cell) => {
                        const dn = cell.getValue();
                        const paddedDn = String(dn).padStart(4, '0');
                        return `<strong>DN${paddedDn}</strong>`;
                    }
                },
                {
                    title: 'Project',
                    field: 'project_id',
                    width: 120,
                    headerFilter: 'input',
                    headerFilterPlaceholder: 'Filter...'
                },
                {
                    title: 'Unit Op',
                    field: 'unit_operation',
                    width: 100,
                    headerFilter: 'list',
                    headerFilterParams: {
                        values: ['', 'ProA', 'AEX', 'CEX', 'CHT', 'VI', 'UFDF', 'DF', 'SMG', 'PSEC', 'MM-AEX'],
                        clearable: true
                    },
                    headerFilterPlaceholder: 'All'
                },
                {
                    title: 'Input Vol (mL)',
                    field: 'input_volume',
                    width: 130,
                    editor: 'number',
                    editorParams: { min: 0, step: 0.1 },
                    headerFilter: 'number',
                    headerFilterPlaceholder: 'Filter...',
                    titleFormatter: function() {
                        return '<div style="line-height: 1.2; text-align: center;">Input<br>Vol (mL)</div>';
                    },
                    formatter: (cell) => {
                        const value = cell.getValue();
                        return value !== null && value !== undefined ? parseFloat(value).toFixed(1) : '';
                    },
                    cellEdited: (cell) => {
                        this.onCellEdit(cell);
                    }
                },
                {
                    title: 'Input Conc (mg/mL)',
                    field: 'input_concentration',
                    width: 150,
                    editor: 'number',
                    editorParams: { min: 0, step: 0.01 },
                    headerFilter: 'number',
                    headerFilterPlaceholder: 'Filter...',
                    titleFormatter: function() {
                        return '<div style="line-height: 1.2; text-align: center;">Input<br>Conc (mg/mL)</div>';
                    },
                    formatter: (cell) => {
                        const value = cell.getValue();
                        return value !== null && value !== undefined ? parseFloat(value).toFixed(2) : '';
                    },
                    cellEdited: (cell) => {
                        this.onCellEdit(cell);
                    }
                },
                {
                    title: 'Output Vol (mL)',
                    field: 'output_volume',
                    width: 130,
                    editor: 'number',
                    editorParams: { min: 0, step: 0.1 },
                    headerFilter: 'number',
                    headerFilterPlaceholder: 'Filter...',
                    titleFormatter: function() {
                        return '<div style="line-height: 1.2; text-align: center;">Output<br>Vol (mL)</div>';
                    },
                    formatter: (cell) => {
                        const value = cell.getValue();
                        return value !== null && value !== undefined ? parseFloat(value).toFixed(1) : '';
                    },
                    cellEdited: (cell) => {
                        this.onCellEdit(cell);
                    }
                },
                {
                    title: 'Output Conc (mg/mL)',
                    field: 'output_concentration',
                    width: 150,
                    editor: 'number',
                    editorParams: { min: 0, step: 0.01 },
                    headerFilter: 'number',
                    headerFilterPlaceholder: 'Filter...',
                    titleFormatter: function() {
                        return '<div style="line-height: 1.2; text-align: center;">Output<br>Conc (mg/mL)</div>';
                    },
                    formatter: (cell) => {
                        const value = cell.getValue();
                        return value !== null && value !== undefined ? parseFloat(value).toFixed(2) : '';
                    },
                    cellEdited: (cell) => {
                        this.onCellEdit(cell);
                    }
                },
                {
                    title: 'Input Amount (mg)',
                    field: 'input_amount',
                    width: 140,
                    headerFilter: 'number',
                    headerFilterPlaceholder: 'Filter...',
                    titleFormatter: function() {
                        return '<div style="line-height: 1.2; text-align: center;">Input<br>Amount (mg)</div>';
                    },
                    formatter: (cell) => {
                        const value = cell.getValue();
                        return value !== null && value !== undefined ? parseFloat(value).toFixed(2) : '';
                    },
                    cssClass: 'calculated-field'
                },
                {
                    title: 'Output Amount (mg)',
                    field: 'output_amount',
                    width: 140,
                    headerFilter: 'number',
                    headerFilterPlaceholder: 'Filter...',
                    titleFormatter: function() {
                        return '<div style="line-height: 1.2; text-align: center;">Output<br>Amount (mg)</div>';
                    },
                    formatter: (cell) => {
                        const value = cell.getValue();
                        return value !== null && value !== undefined ? parseFloat(value).toFixed(2) : '';
                    },
                    cssClass: 'calculated-field'
                },
                {
                    title: 'Yield (%)',
                    field: 'yield_pct',
                    width: 120,
                    headerFilter: 'number',
                    headerFilterPlaceholder: 'Filter...',
                    formatter: (cell) => {
                        const value = cell.getValue();
                        if (value === null || value === undefined) return '';

                        const yieldValue = parseFloat(value);
                        const formattedValue = yieldValue.toFixed(1) + '%';

                        // Color coding based on yield
                        let bgColor, textColor;
                        if (yieldValue >= 80) {
                            bgColor = '#d1e7dd';
                            textColor = '#0f5132';
                        } else if (yieldValue >= 60) {
                            bgColor = '#fff3cd';
                            textColor = '#856404';
                        } else {
                            bgColor = '#f8d7da';
                            textColor = '#842029';
                        }

                        cell.getElement().style.backgroundColor = bgColor;
                        cell.getElement().style.color = textColor;
                        cell.getElement().style.fontWeight = 'bold';

                        return formattedValue;
                    },
                    cssClass: 'calculated-field'
                }
            ],
            initialSort: [
                { column: 'dn', dir: 'desc' }
            ]
        });

        // Add custom CSS for calculated fields
        const style = document.createElement('style');
        style.textContent = `
            .calculated-field {
                background-color: #e8f4f8 !important;
                font-style: italic;
            }
        `;
        document.head.appendChild(style);
    }

    onCellEdit(cell) {
        const row = cell.getRow();
        const rowData = row.getData();

        // Mark as editing
        this.isUserEditing = true;

        // Recalculate values
        this.recalculateRow(row);

        // Track this row for saving
        this.changedRows.add(rowData.dn);

        // Debounced auto-save
        clearTimeout(this.saveTimeout);
        this.saveTimeout = setTimeout(() => {
            this.autoSave();
            this.isUserEditing = false;
        }, 500);
    }

    recalculateRow(row) {
        const data = row.getData();

        // Calculate input amount
        const inputAmount = (data.input_volume && data.input_concentration)
            ? data.input_volume * data.input_concentration
            : null;

        // Calculate output amount
        const outputAmount = (data.output_volume && data.output_concentration)
            ? data.output_volume * data.output_concentration
            : null;

        // Calculate yield
        const yieldPct = (inputAmount && outputAmount && inputAmount > 0)
            ? (outputAmount / inputAmount) * 100
            : null;

        // Update the row data
        row.update({
            input_amount: inputAmount,
            output_amount: outputAmount,
            yield_pct: yieldPct
        });
    }

    async loadData() {
        try {
            const response = await fetch('/dsp/dn/api/mass-balance/list/');
            const result = await response.json();

            if (result.status === 'success') {
                this.table.setData(result.data);

                // Update count
                document.getElementById('mb-count').textContent = `${result.data.length} DNs`;

                // Update last refresh time
                this.updateLastRefreshTime();
            } else {
                DSPUtils.showToast('Failed to load mass balance data', 'error');
            }
        } catch (error) {
            console.error('Error loading mass balance data:', error);
            DSPUtils.showToast('Error loading mass balance data', 'error');
        }
    }

    async autoSave() {
        if (this.changedRows.size === 0) {
            return;
        }

        try {
            // Show saving status
            this.showSaveStatus('Saving...', 'info');

            // Get all changed rows
            const updates = [];
            this.changedRows.forEach(dn => {
                const row = this.table.getRow(dn);
                if (row) {
                    const data = row.getData();
                    updates.push({
                        dn: data.dn,
                        input_volume: data.input_volume,
                        input_concentration: data.input_concentration,
                        output_volume: data.output_volume,
                        output_concentration: data.output_concentration
                    });
                }
            });

            // Send to server
            const response = await fetch('/dsp/dn/api/mass-balance/update/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': DSPUtils.getCsrfToken()
                },
                body: JSON.stringify({ updates })
            });

            const result = await response.json();

            if (result.status === 'success') {
                this.changedRows.clear();

                const timestamp = new Date().toLocaleTimeString();
                this.showSaveStatus(
                    `✓ Saved ${result.data.updated_count} DN(s) at ${timestamp}`,
                    'success'
                );

                // Auto-dismiss success message
                setTimeout(() => {
                    this.clearSaveStatus();
                }, 3000);

            } else {
                this.showSaveStatus(`Error: ${result.error}`, 'error');
            }

        } catch (error) {
            console.error('Error saving mass balance data:', error);
            this.showSaveStatus('Error saving changes', 'error');
        }
    }

    showSaveStatus(message, type) {
        const statusDiv = document.getElementById('save-status');
        const alertClass = type === 'success' ? 'alert-success' :
                          type === 'error' ? 'alert-danger' : 'alert-info';

        statusDiv.innerHTML = `
            <div class="alert ${alertClass} mb-0">
                <i class="bi bi-${type === 'success' ? 'check-circle' :
                               type === 'error' ? 'exclamation-triangle' : 'info-circle'}"></i>
                ${message}
            </div>
        `;
    }

    clearSaveStatus() {
        document.getElementById('save-status').innerHTML = '';
    }

    startAutoRefresh() {
        // Clear any existing interval
        if (this.autoRefreshInterval) {
            clearInterval(this.autoRefreshInterval);
        }

        // Set up new interval
        this.autoRefreshInterval = setInterval(() => {
            // Only refresh if user is not currently editing
            if (!this.isUserEditing && this.changedRows.size === 0) {
                console.log('Auto-refreshing mass balance data...');
                this.loadData();
            } else {
                console.log('Skipping auto-refresh (user is editing)');
            }
        }, this.autoRefreshDelay);

        console.log('Auto-refresh started (interval: 1 minute)');
    }

    stopAutoRefresh() {
        if (this.autoRefreshInterval) {
            clearInterval(this.autoRefreshInterval);
            this.autoRefreshInterval = null;
            console.log('Auto-refresh stopped');
        }
    }

    updateLastRefreshTime() {
        this.lastUpdateTime = new Date();
        const timeElement = document.getElementById('last-update-time');
        if (timeElement) {
            timeElement.textContent = `Last updated: ${this.lastUpdateTime.toLocaleTimeString()}`;
        }
    }

    setupAutoRefreshToggle() {
        const toggle = document.getElementById('auto-refresh-toggle');
        if (toggle) {
            toggle.addEventListener('change', (e) => {
                if (e.target.checked) {
                    this.startAutoRefresh();
                    DSPUtils.showToast('Auto-refresh enabled', 'success');
                } else {
                    this.stopAutoRefresh();
                    DSPUtils.showToast('Auto-refresh disabled', 'info');
                }
            });
        }
    }
}
