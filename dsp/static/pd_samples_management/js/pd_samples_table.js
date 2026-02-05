/**
 * PD Samples Table Manager
 * Handles PD samples list and batch creation with auto-save
 */

class PDSamplesTable {
    constructor(tableElementId, createTableElementId) {
        this.tableElementId = tableElementId;
        this.createTableElementId = createTableElementId;
        this.table = null;
        this.createTable = null;
        this.autoSaveInterval = null;
        this.pendingChanges = new Map(); // Track pending changes by sample_id

        this.init();
    }

    init() {
        // Initialize refresh button
        this.setupRefreshButton();

        // Initialize main table
        this.initMainTable();

        // Initialize create modal
        this.initCreateModal();

        // Setup auto-save every minute
        this.setupAutoSave();

        // Load initial data
        this.loadData();
    }

    setupRefreshButton() {
        // Refresh button
        document.getElementById('refresh-btn').addEventListener('click', () => {
            this.refreshData();
        });
    }

    setupAutoSave() {
        // Auto-save every 60 seconds
        this.autoSaveInterval = setInterval(() => {
            this.saveAllPendingChanges();
        }, 60000);
    }

    /**
     * Normalize DN input - accepts "DN123" or "123" and returns just the number
     */
    normalizeDN(value) {
        if (!value) return null;
        const str = String(value).trim();
        // Extract number from "DN123" or just use "123"
        const match = str.match(/(?:DN)?(\d+)/i);
        return match ? match[1] : null;
    }

    initMainTable() {
        this.table = new Tabulator(`#${this.tableElementId}`, {
            height: '600px',
            layout: 'fitColumns',
            placeholder: 'No PD samples found',
            columns: [
                {
                    title: 'PD#',
                    field: 'sample_id',
                    width: 120,
                    headerFilter: 'input',
                    headerFilterPlaceholder: 'Filter...',
                    formatter: (cell) => {
                        const sampleId = cell.getValue();
                        return `<strong>${sampleId}</strong>`;
                    }
                },
                {
                    title: 'Project ID',
                    field: 'project_id',
                    width: 120,
                    headerFilter: 'input',
                    headerFilterPlaceholder: 'Filter project...',
                    editor: 'input',
                    cellEdited: (cell) => this.onCellEdited(cell)
                },
                {
                    title: 'Linked DN',
                    field: 'dn',
                    width: 100,
                    headerFilter: 'input',
                    headerFilterPlaceholder: 'Filter...',
                    editor: 'input',
                    editorParams: {
                        elementAttributes: {
                            placeholder: 'DN### or ###'
                        }
                    },
                    formatter: (cell) => {
                        const dn = cell.getValue();
                        if (dn) {
                            return `<span class="badge bg-secondary">DN${dn}</span>`;
                        }
                        return '';
                    },
                    cellEdited: (cell) => {
                        // Normalize DN input
                        const normalized = this.normalizeDN(cell.getValue());
                        cell.setValue(normalized, true);
                        this.onCellEdited(cell);
                    }
                },
                {
                    title: 'Description',
                    field: 'description',
                    widthGrow: 2,
                    headerFilter: 'input',
                    headerFilterPlaceholder: 'Filter...',
                    editor: 'input',
                    cellEdited: (cell) => this.onCellEdited(cell)
                },
                {
                    title: 'Sample Date',
                    field: 'sample_date',
                    width: 120,
                    headerFilter: 'input',
                    headerFilterPlaceholder: 'Filter date...',
                    editor: 'date',
                    formatter: (cell) => {
                        const date = cell.getValue();
                        return date ? DSPUtils.formatDate(date) : '';
                    },
                    cellEdited: (cell) => this.onCellEdited(cell)
                },
                {
                    title: 'A280 (mg/mL)',
                    field: 'a280_result',
                    width: 120,
                    headerFilter: 'number',
                    headerFilterPlaceholder: 'Filter...',
                    editor: 'number',
                    editorParams: {
                        step: 0.001
                    },
                    formatter: (cell) => {
                        const value = cell.getValue();
                        return value ? DSPUtils.formatNumber(value, 3) : '';
                    },
                    cellEdited: (cell) => this.onCellEdited(cell)
                },
                {
                    title: 'Analyst',
                    field: 'analyst',
                    width: 120,
                    headerFilter: 'input',
                    headerFilterPlaceholder: 'Filter...',
                    editor: 'input',
                    cellEdited: (cell) => this.onCellEdited(cell)
                },
                {
                    title: 'Status',
                    field: 'status',
                    width: 120,
                    headerFilter: 'list',
                    headerFilterParams: {
                        values: ['', 'Active', 'In Progress', 'Completed', 'Archived'],
                        clearable: true
                    },
                    headerFilterPlaceholder: 'All',
                    editor: 'list',
                    editorParams: {
                        values: ['Active', 'In Progress', 'Completed', 'Archived']
                    },
                    formatter: (cell) => {
                        const status = cell.getValue();
                        const badges = {
                            'Active': 'success',
                            'In Progress': 'primary',
                            'Completed': 'info',
                            'Archived': 'secondary'
                        };
                        const badge = badges[status] || 'secondary';
                        return status ? `<span class="badge bg-${badge}">${status}</span>` : '';
                    },
                    cellEdited: (cell) => this.onCellEdited(cell)
                },
                {
                    title: 'Notes',
                    field: 'notes',
                    widthGrow: 1,
                    headerFilter: 'input',
                    headerFilterPlaceholder: 'Filter...',
                    editor: 'input',
                    cellEdited: (cell) => this.onCellEdited(cell)
                },
                {
                    title: 'Actions',
                    width: 150,
                    headerSort: false,
                    formatter: (cell) => {
                        const rowData = cell.getRow().getData();
                        const dn = rowData.dn;

                        let buttons = `
                            <div class="btn-group btn-group-sm">`;

                        if (dn) {
                            buttons += `
                                <a href="/dsp/dn/${dn}/edit/" class="btn btn-sm btn-outline-primary">
                                    <i class="bi bi-eye"></i> View DN
                                </a>`;
                        }

                        buttons += `
                                <a href="/dsp/samples/${rowData.sample_id}/lineage/" class="btn btn-sm btn-outline-secondary">
                                    <i class="bi bi-diagram-3"></i>
                                </a>
                            </div>
                        `;

                        return buttons;
                    }
                }
            ],
            initialSort: [
                { column: 'sample_date', dir: 'desc' },
                { column: 'sample_id', dir: 'desc' }
            ]
        });
    }

    /**
     * Handle cell edit - track changes and save immediately
     */
    onCellEdited(cell) {
        const row = cell.getRow();
        const sampleId = row.getData().sample_id;

        // Track this row for changes
        this.pendingChanges.set(sampleId, row.getData());

        // Save immediately
        this.saveSample(sampleId, row.getData(), cell);
    }

    /**
     * Save a single sample
     */
    async saveSample(sampleId, data, cell = null) {
        try {
            await DSPUtils.apiCall(`/dsp/samples/api/update/${sampleId}/`, {
                method: 'POST',
                body: JSON.stringify(data)
            });

            // Remove from pending changes
            this.pendingChanges.delete(sampleId);

            // Flash green on successful save
            if (cell) {
                const cellElement = cell.getElement();
                cellElement.style.backgroundColor = '#d4edda';
                setTimeout(() => {
                    cellElement.style.backgroundColor = '';
                }, 1000);
            }

        } catch (error) {
            console.error(`Failed to save sample ${sampleId}:`, error);
            DSPUtils.showToast(`Failed to save ${sampleId}`, 'danger');

            // Flash red on error
            if (cell) {
                const cellElement = cell.getElement();
                cellElement.style.backgroundColor = '#f8d7da';
                setTimeout(() => {
                    cellElement.style.backgroundColor = '';
                }, 1000);
            }
        }
    }

    /**
     * Save all pending changes (called by auto-save interval)
     */
    async saveAllPendingChanges() {
        if (this.pendingChanges.size === 0) return;

        const saves = [];
        for (const [sampleId, data] of this.pendingChanges.entries()) {
            saves.push(this.saveSample(sampleId, data));
        }

        await Promise.all(saves);

        if (saves.length > 0) {
            console.log(`Auto-saved ${saves.length} sample(s)`);
        }
    }

    initCreateModal() {
        // Modal triggers
        document.getElementById('create-sample-btn').addEventListener('click', () => {
            this.openCreateModal();
        });

        // Add row button
        document.getElementById('add-row-btn').addEventListener('click', () => {
            this.createTable.addRow({
                project_id: '',
                linked_dn: '',
                description: '',
                sample_date: new Date().toISOString().split('T')[0],
                a280_result: '',
                analyst: '',
                status: 'Active',
                notes: ''
            });
        });

        // Clear all button
        document.getElementById('clear-all-btn').addEventListener('click', () => {
            this.createTable.clearData();
        });

        // Save button
        document.getElementById('save-samples-btn').addEventListener('click', () => {
            this.saveSamples();
        });

        // Initialize create table
        this.initCreateTable();
    }

    initCreateTable() {
        this.createTable = new Tabulator(`#${this.createTableElementId}`, {
            height: '400px',
            layout: 'fitColumns',
            placeholder: 'Click "Add Row" to create sample entries',
            columns: [
                {
                    title: 'Project ID *',
                    field: 'project_id',
                    editor: 'input',
                    validator: 'required',
                    width: 120
                },
                {
                    title: 'Linked DN',
                    field: 'linked_dn',
                    editor: 'input',
                    width: 100
                },
                {
                    title: 'Description',
                    field: 'description',
                    editor: 'input',
                    widthGrow: 2
                },
                {
                    title: 'Sample Date',
                    field: 'sample_date',
                    editor: 'date',
                    width: 130
                },
                {
                    title: 'A280 (mg/mL)',
                    field: 'a280_result',
                    editor: 'number',
                    editorParams: {
                        step: 0.001
                    },
                    width: 120
                },
                {
                    title: 'Analyst',
                    field: 'analyst',
                    editor: 'input',
                    width: 120
                },
                {
                    title: 'Status',
                    field: 'status',
                    editor: 'list',
                    editorParams: {
                        values: ['Active', 'In Progress', 'Completed', 'Archived']
                    },
                    width: 120
                },
                {
                    title: 'Notes',
                    field: 'notes',
                    editor: 'input',
                    widthGrow: 1
                },
                {
                    formatter: 'buttonCross',
                    width: 50,
                    hozAlign: 'center',
                    cellClick: (e, cell) => {
                        cell.getRow().delete();
                    }
                }
            ]
        });
    }

    openCreateModal() {
        // Clear previous data
        this.createTable.clearData();

        // Add one empty row with today's date
        this.createTable.addRow({
            project_id: '',
            linked_dn: '',
            description: '',
            sample_date: new Date().toISOString().split('T')[0],
            a280_result: '',
            analyst: '',
            status: 'Active',
            notes: ''
        });

        // Show modal
        const modal = new bootstrap.Modal(document.getElementById('create-sample-modal'));
        modal.show();
    }

    async saveSamples() {
        try {
            const data = this.createTable.getData();

            if (data.length === 0) {
                DSPUtils.showToast('Please add at least one sample to create', 'warning');
                return;
            }

            // Validate required fields (only project_id is required)
            const invalid = data.filter(row => !row.project_id);
            if (invalid.length > 0) {
                DSPUtils.showToast('Please fill in Project ID for all rows', 'danger');
                return;
            }

            // Show loading
            const saveBtn = document.getElementById('save-samples-btn');
            saveBtn.disabled = true;
            saveBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Creating...';

            // Create samples
            const response = await DSPUtils.apiCall('/dsp/samples/api/create/', {
                method: 'POST',
                body: JSON.stringify({ samples: data })
            });

            // Close modal
            bootstrap.Modal.getInstance(document.getElementById('create-sample-modal')).hide();

            // Show success message
            const successMsg = response.data.created_count > 0
                ? `Created ${response.data.created_count} sample(s) successfully`
                : 'No samples created';

            if (response.data.errors && response.data.errors.length > 0) {
                DSPUtils.showToast(successMsg + ' (with some errors)', 'warning');
                console.warn('Creation errors:', response.data.errors);
            } else {
                DSPUtils.showToast(successMsg, 'success');
            }

            // Reload table
            this.loadData();

        } catch (error) {
            DSPUtils.showToast(error.message || 'Failed to create samples', 'danger');
        } finally {
            const saveBtn = document.getElementById('save-samples-btn');
            saveBtn.disabled = false;
            saveBtn.innerHTML = '<i class="bi bi-save"></i> Create Sample(s)';
        }
    }

    async loadData() {
        try {
            // Fetch all data without pagination or filters
            const response = await DSPUtils.apiCall('/dsp/samples/api/list/');

            // Update table
            this.table.setData(response.data.samples);

            // Update count
            document.getElementById('sample-count').textContent = `${response.data.total_count} Samples`;

        } catch (error) {
            console.error('Failed to load sample data:', error);
            DSPUtils.showToast('Failed to load PD samples', 'danger');
        }
    }

    async refreshData() {
        const refreshBtn = document.getElementById('refresh-btn');
        const icon = refreshBtn.querySelector('i');

        // Add spinning animation
        icon.classList.add('spin');
        refreshBtn.disabled = true;

        try {
            await this.loadData();
            DSPUtils.showToast('Data refreshed successfully', 'success');
        } catch (error) {
            DSPUtils.showToast('Failed to refresh data', 'danger');
        } finally {
            // Remove spinning animation
            setTimeout(() => {
                icon.classList.remove('spin');
                refreshBtn.disabled = false;
            }, 500);
        }
    }
}
