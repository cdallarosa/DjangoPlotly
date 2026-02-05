/**
 * Harvested Vessels Table (Right Table)
 * Displays vessels that have been harvested with their linked PD# samples
 */

let harvestedTable;

function initHarvestedTable() {
    harvestedTable = new Tabulator("#harvested-table", {
        layout: "fitColumns",
        height: "600px",
        placeholder: "No harvested vessels yet",

        columns: [
            {
                title: "PD#",
                field: "pd_sample_id",
                width: 130,
                headerFilter: "input",
                formatter: function(cell) {
                    const pdId = cell.getValue();
                    const rowData = cell.getRow().getData();
                    const status = rowData.pd_status;
                    const isPool = rowData.is_pool;

                    if (!pdId) {
                        return '<span class="badge bg-secondary">N/A</span>';
                    }

                    // Color-code by status
                    let badgeClass = 'bg-secondary';
                    if (status === 'complete') badgeClass = 'bg-success';
                    else if (status === 'in_progress') badgeClass = 'bg-warning';
                    else if (status === 'failed') badgeClass = 'bg-danger';

                    // Add pool icon if this is a pooled sample
                    const poolIcon = isPool ? '<i class="fas fa-layer-group" title="Pooled Sample"></i> ' : '';

                    return `<span class="badge ${badgeClass} pd-badge" style="cursor: pointer;" title="Click to view sample details">${poolIcon}${pdId}</span>`;
                },
                cellClick: function(e, cell) {
                    const pdId = cell.getValue();
                    if (pdId) {
                        // Link to analytical sample detail page (if it exists)
                        // For now, just show an alert - you can customize this
                        alert(`PD# ${pdId}\n\nThis would link to the analytical sample detail page.`);
                        // Future: window.location.href = `/analytical/sample/${pdId}/`;
                    }
                }
            },
            {
                title: "Vessel ID",
                field: "vessel_id",
                width: 100,
                headerFilter: "input"
            },
            {
                title: "Project",
                field: "project_id",
                width: 100,
                headerFilter: "input"
            },
            {
                title: "Cell Line",
                field: "cell_line",
                width: 120,
                headerFilter: "input"
            },
            {
                title: "Program",
                field: "program",
                width: 90
            },
            {
                title: "Clone",
                field: "clone",
                width: 70
            },
            {
                title: "Harvest Date",
                field: "harvest_date",
                width: 110,
                sorter: "date",
                sorterParams: {
                    format: "YYYY-MM-DD"
                }
            },
            {
                title: "Viability %",
                field: "harvest_viability",
                width: 100,
                hozAlign: "right",
                formatter: function(cell) {
                    const val = cell.getValue();
                    if (val === null || val === undefined) return '-';

                    // Color-code viability
                    let color = 'text-muted';
                    if (val >= 90) color = 'text-success';
                    else if (val >= 80) color = 'text-warning';
                    else if (val < 80) color = 'text-danger';

                    return `<span class="${color}">${val.toFixed(1)}%</span>`;
                }
            },
            {
                title: "VCD (M/mL)",
                field: "harvest_vcd",
                width: 110,
                hozAlign: "right",
                formatter: function(cell) {
                    const val = cell.getValue();
                    if (val === null || val === undefined) return '-';

                    // Convert to millions
                    const vcdMillions = val / 1e6;
                    return `<span>${vcdMillions.toFixed(2)}</span>`;
                }
            },
            {
                title: "Volume (mL)",
                field: "harvest_volume",
                width: 110,
                hozAlign: "right",
                formatter: function(cell) {
                    const val = cell.getValue();
                    if (val === null || val === undefined) return '-';

                    // Format with thousand separators
                    return val.toLocaleString('en-US', {
                        minimumFractionDigits: 0,
                        maximumFractionDigits: 0
                    });
                }
            }
        ],

        initialSort: [
            {column: "harvest_date", dir: "desc"} // Newest first
        ]
    });
}

function loadHarvestedVessels() {
    // Get filter values
    const projectFilter = document.getElementById('project-filter').value;

    // Build query params
    let url = '/usp/harvest/api/list-harvested/';
    const params = new URLSearchParams();
    if (projectFilter) params.append('project_id', projectFilter);

    if (params.toString()) {
        url += '?' + params.toString();
    }

    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                harvestedTable.setData(data.vessels);

                // Update count badge
                document.getElementById('harvested-count').textContent = data.count;
            } else {
                console.error('Error loading harvested vessels:', data.error);
                showError('Failed to load harvested vessels');
            }
        })
        .catch(error => {
            console.error('Fetch error:', error);
            showError('Network error while loading vessels');
        });
}
