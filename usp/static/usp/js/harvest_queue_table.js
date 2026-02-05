/**
 * Harvest Queue Table (Right Table)
 * Displays vessels added to harvest queue, grouped by individual vs pooled
 */

let harvestQueueTable;
let harvestQueue = []; // In-memory queue

function initHarvestQueueTable() {
    harvestQueueTable = new Tabulator("#harvest-queue-table", {
        layout: "fitColumns",
        height: "100%",
        placeholder: "No vessels in harvest queue. Click vessels on the left to add.",
        data: [],

        columns: [
            {
                title: "",
                field: "remove",
                width: 40,
                hozAlign: "center",
                headerSort: false,
                formatter: function(cell) {
                    return '<i class="bi bi-trash remove-btn" title="Remove from queue"></i>';
                },
                cellClick: function(e, cell) {
                    const rowData = cell.getRow().getData();
                    removeFromQueue(rowData.queue_id);
                }
            },
            {
                title: "Vessel ID",
                field: "vessel_id",
                minWidth: 120,
                formatter: function(cell) {
                    const rowData = cell.getRow().getData();
                    if (rowData.is_pool) {
                        return `<span class="pool-badge"><i class="fas fa-layer-group"></i> POOL</span> ${rowData.vessel_ids.join(', ')}`;
                    }
                    return rowData.vessel_id;
                }
            },
            {
                title: "Project ID",
                field: "project_id",
                minWidth: 150
            },
            {
                title: "Inoc. Date",
                field: "inoculation_date",
                minWidth: 120
            },
            {
                title: "Type",
                field: "vessel_type",
                minWidth: 100,
                formatter: function(cell) {
                    const type = cell.getValue();
                    if (type) {
                        return type.replace('_BRX', '').replace('_SF', '');
                    }
                    return '';
                }
            }
        ]
    });
}

function addToQueue(vessels, isPool = false) {
    if (!Array.isArray(vessels)) {
        vessels = [vessels];
    }

    if (isPool && vessels.length > 1) {
        // Add as pooled entry
        const queueEntry = {
            queue_id: generateQueueId(),
            is_pool: true,
            vessel_ids: vessels.map(v => v.vessel_id),
            vessels: vessels,
            project_id: vessels[0].project_id || '',
            inoculation_date: vessels[0].inoculation_date || '',
            vessel_type: 'Pool'
        };
        harvestQueue.push(queueEntry);
    } else {
        // Add individual vessels
        vessels.forEach(vessel => {
            // Check if already in queue
            if (!harvestQueue.find(q => q.vessel_id === vessel.vessel_id && !q.is_pool)) {
                harvestQueue.push({
                    queue_id: generateQueueId(),
                    is_pool: false,
                    vessel_id: vessel.vessel_id,
                    vessel: vessel,
                    project_id: vessel.project_id || '',
                    inoculation_date: vessel.inoculation_date || '',
                    vessel_type: vessel.vessel_type || ''
                });
            }
        });
    }

    updateQueueTable();
}

function removeFromQueue(queueId) {
    harvestQueue = harvestQueue.filter(q => q.queue_id !== queueId);
    updateQueueTable();
}

function clearQueue() {
    harvestQueue = [];
    updateQueueTable();
}

function getQueueItems() {
    return harvestQueue;
}

function updateQueueTable() {
    harvestQueueTable.setData(harvestQueue);

    // Update count badge
    document.getElementById('queue-count').textContent = harvestQueue.length;

    // Enable/disable buttons
    const hasItems = harvestQueue.length > 0;
    document.getElementById('record-harvest-btn').disabled = !hasItems;
    document.getElementById('clear-queue-btn').disabled = !hasItems;
}

function generateQueueId() {
    return 'queue_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
}
