/**
 * DN Assignment Table Manager
 * Handles DN list, filtering, and batch creation
 */

class DNTable {
    constructor(tableElementId, createTableElementId) {
        this.tableElementId = tableElementId;
        this.createTableElementId = createTableElementId;
        this.table = null;
        this.createTable = null;
        this.filters = {
            project: '',
            status: '',
            unit_operation: '',
            search: ''
        };

        this.init();
    }

    init() {
        // Initialize project filter
        this.projectFilter = new ProjectFilter('project-filter', (project) => {
            this.filters.project = project;
            this.loadData();
        });

        // Initialize other filters
        this.setupFilterListeners();

        // Initialize main table
        this.initMainTable();

        // Initialize create modal
        this.initCreateModal();

        // Load initial data
        this.loadData();
    }

    setupFilterListeners() {
        // Status filter
        document.getElementById('status-filter').addEventListener('change', (e) => {
            this.filters.status = e.target.value;
            this.loadData();
        });

        // Unit operation filter
        document.getElementById('unit-op-filter').addEventListener('change', (e) => {
            this.filters.unit_operation = e.target.value;
            this.loadData();
        });

        // Search input with debounce
        document.getElementById('search-input').addEventListener('input',
            DSPUtils.debounce((e) => {
                this.filters.search = e.target.value;
                this.loadData();
            }, 300)
        );

        // Clear filters
        document.getElementById('clear-filters-btn').addEventListener('click', () => {
            this.clearFilters();
        });
    }

    initMainTable() {
        this.table = new Tabulator(`#${this.tableElementId}`, {
            height: '600px',
            layout: 'fitColumns',
            placeholder: 'No DN assignments found',
            columns: [
                {
                    title: 'DN#',
                    field: 'dn',
                    width: 100,
                    headerFilter: 'number',
                    headerFilterPlaceholder: 'Filter DN...',
                    formatter: (cell) => {
                        const dn = cell.getValue();
                        return `<strong>DN-${dn}</strong>`;
                    }
                },
                {
                    title: 'Project',
                    field: 'project_id',
                    width: 120,
                    headerFilter: 'input',
                    headerFilterPlaceholder: 'Filter project...'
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
                    title: 'Status',
                    field: 'status',
                    width: 120,
                    headerFilter: 'list',
                    headerFilterParams: {
                        values: ['', 'Pending', 'In Progress', 'Completed'],
                        clearable: true
                    },
                    headerFilterPlaceholder: 'All',
                    formatter: (cell) => {
                        const status = cell.getValue();
                        const badges = {
                            'Pending': 'warning',
                            'In Progress': 'primary',
                            'Completed': 'success'
                        };
                        const badge = badges[status] || 'secondary';
                        return `<span class="badge bg-${badge}">${status}</span>`;
                    }
                },
                {
                    title: 'Scouting Details',
                    field: 'scouting_details',
                    widthGrow: 2,
                    headerFilter: 'input',
                    headerFilterPlaceholder: 'Filter...'
                },
                {
                    title: 'Created',
                    field: 'created_date',
                    width: 120,
                    headerFilter: 'input',
                    headerFilterPlaceholder: 'Filter date...',
                    formatter: (cell) => {
                        const date = cell.getValue();
                        return date ? DSPUtils.formatDate(date) : '';
                    }
                },
                {
                    title: 'Actions',
                    width: 150,
                    headerSort: false,
                    formatter: (cell) => {
                        const dn = cell.getRow().getData().dn;
                        return `
                            <div class="btn-group btn-group-sm">
                                <a href="/dsp/dn/${dn}/edit/" class="btn btn-sm btn-outline-primary">
                                    <i class="bi bi-pencil"></i> Edit
                                </a>
                                <a href="/dsp/dn/${dn}/lineage/" class="btn btn-sm btn-outline-secondary">
                                    <i class="bi bi-diagram-3"></i>
                                </a>
                            </div>
                        `;
                    }
                }
            ],
            initialSort: [
                { column: 'dn', dir: 'desc' }
            ]
        });
    }

    initCreateModal() {
        // Modal triggers
        document.getElementById('create-dn-btn').addEventListener('click', () => {
            this.openCreateModal();
        });

        // Add row button
        document.getElementById('add-row-btn').addEventListener('click', () => {
            this.createTable.addRow({
                project_id: '',
                unit_operation: '',
                status: 'Pending',
                scouting_details: '',
                notes: '',
                created_by: '',
                assigned_to: ''
            });
        });

        // Clear all button
        document.getElementById('clear-all-btn').addEventListener('click', () => {
            this.createTable.clearData();
        });

        // Save button
        document.getElementById('save-dns-btn').addEventListener('click', () => {
            this.saveDNs();
        });

        // Initialize create table
        this.initCreateTable();
    }

    initCreateTable() {
        this.createTable = new Tabulator(`#${this.createTableElementId}`, {
            height: '400px',
            layout: 'fitColumns',
            placeholder: 'Click "Add Row" to create DN entries',
            columns: [
                {
                    title: 'Project ID',
                    field: 'project_id',
                    editor: 'input',
                    validator: 'required',
                    width: 120
                },
                {
                    title: 'Unit Op',
                    field: 'unit_operation',
                    editor: 'list',
                    editorParams: {
                        values: ['ProA', 'AEX', 'CEX', 'CHT', 'VI', 'UFDF', 'DF']
                    },
                    validator: 'required',
                    width: 100
                },
                {
                    title: 'Status',
                    field: 'status',
                    editor: 'list',
                    editorParams: {
                        values: ['Pending', 'In Progress', 'Completed']
                    },
                    width: 120
                },
                {
                    title: 'Scouting Details',
                    field: 'scouting_details',
                    editor: 'input',
                    widthGrow: 2
                },
                {
                    title: 'Notes',
                    field: 'notes',
                    editor: 'input',
                    widthGrow: 2
                },
                {
                    title: 'Created By',
                    field: 'created_by',
                    editor: 'input',
                    width: 120
                },
                {
                    title: 'Assigned To',
                    field: 'assigned_to',
                    editor: 'input',
                    width: 120
                },
                {
                    formatter: 'buttonCross',
                    width: 50,
                    align: 'center',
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

        // Add one empty row
        this.createTable.addRow({
            project_id: '',
            unit_operation: 'ProA',
            status: 'Pending',
            scouting_details: '',
            notes: '',
            created_by: '',
            assigned_to: ''
        });

        // Show modal
        const modal = new bootstrap.Modal(document.getElementById('create-dn-modal'));
        modal.show();
    }

    async saveDNs() {
        try {
            const data = this.createTable.getData();

            if (data.length === 0) {
                DSPUtils.showToast('Please add at least one DN to create', 'warning');
                return;
            }

            // Validate required fields
            const invalid = data.filter(row => !row.project_id || !row.unit_operation);
            if (invalid.length > 0) {
                DSPUtils.showToast('Please fill in Project ID and Unit Operation for all rows', 'danger');
                return;
            }

            // Show loading
            const saveBtn = document.getElementById('save-dns-btn');
            saveBtn.disabled = true;
            saveBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Creating...';

            // Create DNs
            const response = await DSPUtils.apiCall('/dsp/dn/api/create/', {
                method: 'POST',
                body: JSON.stringify({ dns: data })
            });

            // Close modal
            bootstrap.Modal.getInstance(document.getElementById('create-dn-modal')).hide();

            // Show success message
            DSPUtils.showToast(response.message || 'DNs created successfully', 'success');

            // Reload table
            this.loadData();

        } catch (error) {
            DSPUtils.showToast(error.message || 'Failed to create DNs', 'danger');
        } finally {
            const saveBtn = document.getElementById('save-dns-btn');
            saveBtn.disabled = false;
            saveBtn.innerHTML = '<i class="bi bi-save"></i> Create DN(s)';
        }
    }

    async loadData() {
        try {
            // Build query params
            const params = new URLSearchParams();
            if (this.filters.project) params.append('project', this.filters.project);
            if (this.filters.status) params.append('status', this.filters.status);
            if (this.filters.unit_operation) params.append('unit_operation', this.filters.unit_operation);
            if (this.filters.search) params.append('search', this.filters.search);

            // Fetch data
            const response = await DSPUtils.apiCall(`/dsp/dn/api/list/?${params}`);

            // Update table
            this.table.setData(response.data.dns);

            // Update count
            document.getElementById('dn-count').textContent = `${response.data.total_count} DNs`;

        } catch (error) {
            console.error('Failed to load DN data:', error);
            DSPUtils.showToast('Failed to load DN assignments', 'danger');
        }
    }

    clearFilters() {
        this.filters = {
            project: '',
            status: '',
            unit_operation: '',
            search: ''
        };

        document.getElementById('status-filter').value = '';
        document.getElementById('unit-op-filter').value = '';
        document.getElementById('search-input').value = '';
        this.projectFilter.setSelected('');

        this.loadData();
    }
}
