/**
 * Unharvested Vessels Table (Left Table)
 * Displays vessels that have not been harvested yet
 * Click to add to queue, Shift+Click for range, Alt+Click to pool
 */

let unharvestedTable;
let isAltPressed = false;

// Track Alt key state
document.addEventListener('keydown', function(e) {
    if (e.key === 'Alt') {
        isAltPressed = true;
    }
});

document.addEventListener('keyup', function(e) {
    if (e.key === 'Alt') {
        isAltPressed = false;
    }
});

// Clear selection on Escape
document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
        if (unharvestedTable) {
            unharvestedTable.deselectRow();
        }
    }
});

function initUnharvestedTable() {
    unharvestedTable = new Tabulator("#unharvested-table", {
        layout: "fitColumns",
        height: "100%",
        selectable: true,
        selectableRangeMode: "click",  // Enable Shift+Click range selection
        placeholder: "No unharvested vessels found",

        columns: [
            {
                title: "Vessel ID",
                field: "vessel_id",
                headerFilter: "input",
                minWidth: 120
            },
            {
                title: "Project ID",
                field: "project_id",
                headerFilter: "input",
                minWidth: 150
            },
            {
                title: "Inoculation Date",
                field: "inoculation_date",
                sorter: "date",
                sorterParams: {
                    format: "YYYY-MM-DD"
                },
                minWidth: 150
            },
            {
                title: "Type",
                field: "vessel_type",
                headerFilter: "input",
                minWidth: 120,
                formatter: function(cell) {
                    const type = cell.getValue();
                    if (type) {
                        // Remove _BRX or _SF suffix for display
                        return type.replace('_BRX', '').replace('_SF', '');
                    }
                    return '';
                }
            }
        ],

        initialSort: [
            {column: "inoculation_date", dir: "asc"} // Oldest first
        ],

        rowClick: function(e, row) {
            const selectedRows = unharvestedTable.getSelectedRows();

            if (isAltPressed && selectedRows.length > 1) {
                // Alt+Click with multiple selections: Pool them
                const selectedData = selectedRows.map(r => r.getData());
                addToQueue(selectedData, true); // Pool mode
                unharvestedTable.deselectRow(); // Clear selection
                showSuccess(`Added ${selectedData.length} vessels to pool in harvest queue`);
            } else if (selectedRows.length > 0) {
                // Regular click or shift-click: Add individually
                const selectedData = selectedRows.map(r => r.getData());
                addToQueue(selectedData, false); // Individual mode
                unharvestedTable.deselectRow(); // Clear selection

                if (selectedData.length === 1) {
                    showSuccess(`Added ${selectedData[0].vessel_id} to harvest queue`);
                } else {
                    showSuccess(`Added ${selectedData.length} vessels to harvest queue`);
                }
            } else {
                // Single click with no prior selection - just select the row
                row.toggleSelect();
            }
        }
    });
}

function loadUnharvestedVessels() {
    // Get filter values
    const projectFilter = document.getElementById('project-filter').value;
    const vesselSearch = document.getElementById('vessel-search').value;

    // Build query params
    let url = '/usp/harvest/api/list-unharvested/';
    const params = new URLSearchParams();
    if (projectFilter) params.append('project_id', projectFilter);
    if (vesselSearch) params.append('vessel_id', vesselSearch);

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

function clearSelection() {
    unharvestedTable.deselectRow();
}

// Helper function to show success messages
function showSuccess(message) {
    const toastEl = document.getElementById('success-toast');
    const toastBody = document.getElementById('toast-message');
    toastBody.textContent = message;
    const toast = new bootstrap.Toast(toastEl);
    toast.show();
}

// Helper function to show error messages
function showError(message) {
    const toastEl = document.getElementById('error-toast');
    const toastBody = document.getElementById('error-toast-message');
    toastBody.textContent = message;
    const toast = new bootstrap.Toast(toastEl);
    toast.show();
}
