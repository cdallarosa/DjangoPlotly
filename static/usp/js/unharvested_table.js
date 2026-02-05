/**
 * Unharvested Vessels Table (Left Table)
 * Displays vessels that have not been harvested yet with selection capability
 */

let unharvestedTable;

function initUnharvestedTable() {
    unharvestedTable = new Tabulator("#unharvested-table", {
        layout: "fitColumns",
        height: "600px",
        selectable: true,
        selectableRangeMode: "click",
        placeholder: "No unharvested vessels found",

        columns: [
            {
                formatter: "rowSelection",
                titleFormatter: "rowSelection",
                hozAlign: "center",
                headerSort: false,
                width: 40,
                cellClick: function(e, cell) {
                    cell.getRow().toggleSelect();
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
                title: "Type",
                field: "vessel_type",
                width: 90,
                formatter: function(cell) {
                    const type = cell.getValue();
                    if (type) {
                        // Remove _BRX or _SF suffix for display
                        return type.replace('_BRX', '').replace('_SF', '');
                    }
                    return '';
                }
            },
            {
                title: "Inoc. Date",
                field: "inoculation_date",
                width: 110,
                sorter: "date",
                sorterParams: {
                    format: "YYYY-MM-DD"
                }
            },
            {
                title: "Days",
                field: "days_in_culture",
                width: 70,
                hozAlign: "center",
                formatter: function(cell) {
                    const inocDate = cell.getRow().getData().inoculation_date;
                    if (!inocDate) return '-';

                    const inoculation = new Date(inocDate);
                    const today = new Date();
                    const diffTime = today - inoculation;
                    const diffDays = Math.floor(diffTime / (1000 * 60 * 60 * 24));

                    // Color-code based on age
                    let color = 'text-muted';
                    if (diffDays > 14) color = 'text-danger';
                    else if (diffDays > 10) color = 'text-warning';
                    else if (diffDays > 7) color = 'text-info';

                    return `<span class="${color}">${diffDays}</span>`;
                },
                sorter: function(a, b, aRow, bRow) {
                    const aDate = aRow.getData().inoculation_date;
                    const bDate = bRow.getData().inoculation_date;
                    if (!aDate) return 1;
                    if (!bDate) return -1;
                    return new Date(aDate) - new Date(bDate);
                }
            },
            {
                title: "Status",
                field: "status",
                width: 80,
                hozAlign: "center",
                formatter: function(cell) {
                    const status = cell.getValue() || 'Active';
                    const badgeClass = status === 'Active' ? 'bg-primary' : 'bg-secondary';
                    return `<span class="badge ${badgeClass}">${status}</span>`;
                }
            }
        ],

        initialSort: [
            {column: "inoculation_date", dir: "asc"} // Oldest first
        ],

        rowSelectionChanged: function(data, rows) {
            updateSelectionInfo(rows.length);

            // Enable/disable "Record Harvest" button
            const recordBtn = document.getElementById('record-harvest-btn');
            recordBtn.disabled = (rows.length === 0);
        }
    });
}

function loadUnharvestedVessels() {
    // Get filter values
    const projectFilter = document.getElementById('project-filter').value;
    const cellLineFilter = document.getElementById('cell-line-filter').value;

    // Build query params
    let url = '/usp/harvest/api/list-unharvested/';
    const params = new URLSearchParams();
    if (projectFilter) params.append('project_id', projectFilter);
    if (cellLineFilter) params.append('cell_line', cellLineFilter);

    if (params.toString()) {
        url += '?' + params.toString();
    }

    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                unharvestedTable.setData(data.vessels);

                // Update count badge
                document.getElementById('unharvested-count').textContent = data.count;
            } else {
                console.error('Error loading unharvested vessels:', data.error);
                showError('Failed to load unharvested vessels');
            }
        })
        .catch(error => {
            console.error('Fetch error:', error);
            showError('Network error while loading vessels');
        });
}

function updateSelectionInfo(count) {
    const info = document.getElementById('selection-info');
    if (count === 0) {
        info.textContent = '';
    } else if (count === 1) {
        info.textContent = '1 vessel selected';
    } else {
        info.textContent = `${count} vessels selected`;
    }
}

function getSelectedVessels() {
    return unharvestedTable.getSelectedData();
}

function clearSelection() {
    unharvestedTable.deselectRow();
}
