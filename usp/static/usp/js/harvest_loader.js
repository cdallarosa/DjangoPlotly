/**
 * Main Harvest Management Workflow
 * Handles modal display, form submission, and table refreshing
 */

// Bootstrap modal and toast instances
let harvestModal;

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // Initialize tables
    initUnharvestedTable();
    initHarvestQueueTable();

    // Initialize Bootstrap components
    harvestModal = new bootstrap.Modal(document.getElementById('harvest-modal'));

    // Load initial data
    loadUnharvestedVessels();

    // Set up event listeners
    setupEventListeners();
});

function setupEventListeners() {
    // Record Harvest button - opens modal with queue data
    document.getElementById('record-harvest-btn').addEventListener('click', openHarvestModal);

    // Submit Harvest button
    document.getElementById('submit-harvest-btn').addEventListener('click', submitHarvest);

    // Clear Queue button
    document.getElementById('clear-queue-btn').addEventListener('click', function() {
        if (confirm('Clear all vessels from harvest queue?')) {
            clearQueue();
            showSuccess('Harvest queue cleared');
        }
    });

    // Refresh button
    document.getElementById('refresh-btn').addEventListener('click', refreshTables);

    // Filter inputs (with debouncing)
    let filterTimeout;
    ['project-filter', 'vessel-search'].forEach(filterId => {
        const element = document.getElementById(filterId);
        if (element) {
            element.addEventListener('input', function() {
                clearTimeout(filterTimeout);
                filterTimeout = setTimeout(() => {
                    loadUnharvestedVessels();
                }, 500);
            });
        }
    });
}

function openHarvestModal() {
    const queueItems = getQueueItems();

    if (queueItems.length === 0) {
        showError('No vessels in harvest queue');
        return;
    }

    // Generate forms based on queue items
    const formsContainer = document.getElementById('harvest-forms-container');
    formsContainer.innerHTML = '';

    const today = new Date().toISOString().split('T')[0]; // YYYY-MM-DD format

    queueItems.forEach((queueItem, index) => {
        if (queueItem.is_pool) {
            // POOLED ENTRY
            const vesselList = queueItem.vessel_ids.map(v =>
                `<li><i class="fas fa-flask text-success"></i> ${v}</li>`
            ).join('');

            const formHtml = `
                <div class="harvest-form mb-4 p-3 border rounded bg-light" data-queue-id="${queueItem.queue_id}">
                    <div class="alert alert-warning mb-3">
                        <i class="fas fa-layer-group"></i>
                        <strong>Pooled Sample (${queueItem.vessel_ids.length} vessels)</strong>
                    </div>

                    <div class="mb-3">
                        <h6>Vessels in Pool:</h6>
                        <ul class="list-unstyled mb-0 small">
                            ${vesselList}
                        </ul>
                    </div>

                    <div class="row g-3">
                        <div class="col-md-6">
                            <label class="form-label">Harvest Date <span class="text-danger">*</span></label>
                            <input type="date" class="form-control harvest-date" value="${today}" required>
                        </div>

                        <div class="col-md-6">
                            <label class="form-label">Total Pool Volume (mL) <span class="text-danger">*</span></label>
                            <input type="number" class="form-control harvest-volume" step="1" min="0" placeholder="e.g., 4500" required>
                            <small class="text-muted">Total combined volume from all vessels</small>
                        </div>

                        <div class="col-md-6">
                            <label class="form-label">Pool Viability (%)</label>
                            <input type="number" class="form-control harvest-viability" step="0.1" min="0" max="100" placeholder="Optional">
                        </div>

                        <div class="col-md-6">
                            <label class="form-label">Pool VCD (cells/mL)</label>
                            <input type="number" class="form-control harvest-vcd" step="0.01" min="0" placeholder="Optional">
                        </div>

                        <div class="col-12">
                            <label class="form-label">Notes</label>
                            <textarea class="form-control harvest-notes" rows="2" placeholder="Additional notes..."></textarea>
                        </div>
                    </div>
                </div>
            `;

            formsContainer.insertAdjacentHTML('beforeend', formHtml);

        } else {
            // INDIVIDUAL ENTRY
            const vessel = queueItem.vessel;
            const formHtml = `
                <div class="harvest-form mb-3 p-3 border rounded" data-queue-id="${queueItem.queue_id}">
                    <h6 class="text-success mb-3">
                        <i class="fas fa-flask"></i> ${queueItem.vessel_id}
                        <span class="text-muted small">| ${queueItem.project_id || 'N/A'}</span>
                    </h6>

                    <div class="row g-3">
                        <div class="col-md-6">
                            <label class="form-label">Harvest Date <span class="text-danger">*</span></label>
                            <input type="date" class="form-control harvest-date" value="${today}" required>
                        </div>

                        <div class="col-md-6">
                            <label class="form-label">Harvest Volume (mL) <span class="text-danger">*</span></label>
                            <input type="number" class="form-control harvest-volume" step="1" min="0" placeholder="e.g., 1500" required>
                        </div>

                        <div class="col-md-6">
                            <label class="form-label">Harvest Viability (%)</label>
                            <input type="number" class="form-control harvest-viability" step="0.1" min="0" max="100" placeholder="Optional">
                        </div>

                        <div class="col-md-6">
                            <label class="form-label">Harvest VCD (cells/mL)</label>
                            <input type="number" class="form-control harvest-vcd" step="0.01" min="0" placeholder="Optional">
                        </div>

                        <div class="col-12">
                            <label class="form-label">Notes</label>
                            <textarea class="form-control harvest-notes" rows="2" placeholder="Additional notes..."></textarea>
                        </div>
                    </div>
                </div>
            `;

            formsContainer.insertAdjacentHTML('beforeend', formHtml);
        }
    });

    // Show the modal
    harvestModal.show();
}

function submitHarvest() {
    const analyst = document.getElementById('analyst-name').value.trim() || 'System';
    const forms = document.querySelectorAll('.harvest-form');
    const queueItems = getQueueItems();

    let allValid = true;
    let submissionData = [];

    forms.forEach((form, index) => {
        const queueId = form.dataset.queueId;
        const queueItem = queueItems.find(q => q.queue_id === queueId);

        if (!queueItem) return;

        const harvestDate = form.querySelector('.harvest-date').value;
        const harvestVolume = form.querySelector('.harvest-volume').value;
        const harvestViability = form.querySelector('.harvest-viability').value;
        const harvestVcd = form.querySelector('.harvest-vcd').value;
        const notes = form.querySelector('.harvest-notes').value.trim();

        // Validation
        if (!harvestDate || !harvestVolume) {
            allValid = false;
            form.classList.add('border-danger');
            return;
        }

        form.classList.remove('border-danger');

        if (queueItem.is_pool) {
            // Pooled submission
            submissionData.push({
                is_pool: true,
                vessel_ids: queueItem.vessel_ids,
                harvest_date: harvestDate,
                harvest_volume: parseFloat(harvestVolume),
                harvest_viability: harvestViability ? parseFloat(harvestViability) : null,
                harvest_vcd: harvestVcd ? parseFloat(harvestVcd) : null,
                notes: notes
            });
        } else {
            // Individual submission
            submissionData.push({
                is_pool: false,
                vessel_id: queueItem.vessel_id,
                harvest_date: harvestDate,
                harvest_volume: parseFloat(harvestVolume),
                harvest_viability: harvestViability ? parseFloat(harvestViability) : null,
                harvest_vcd: harvestVcd ? parseFloat(harvestVcd) : null,
                notes: notes
            });
        }
    });

    if (!allValid) {
        showError('Please fill in all required fields (marked with *)');
        return;
    }

    // Disable submit button
    const submitBtn = document.getElementById('submit-harvest-btn');
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Submitting...';

    // Process each submission
    Promise.all(submissionData.map(data => submitHarvestEntry(data, analyst)))
        .then(results => {
            const successes = results.filter(r => r.success);
            const failures = results.filter(r => !r.success);

            if (successes.length > 0) {
                const pdNumbers = successes.flatMap(r => r.pd_samples).join(', ');
                showSuccess(`Successfully created ${successes.length} harvest(s). PD#: ${pdNumbers}`);

                // Clear queue and close modal
                clearQueue();
                harvestModal.hide();

                // Refresh tables
                setTimeout(() => {
                    refreshTables();
                }, 500);
            }

            if (failures.length > 0) {
                const errorMsgs = failures.map(r => r.error).join('\n');
                showError(`Some harvests failed:\n${errorMsgs}`);
            }
        })
        .catch(error => {
            console.error('Submission error:', error);
            showError('Network error while submitting harvest');
        })
        .finally(() => {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="fas fa-save"></i> Submit Harvest';
        });
}

async function submitHarvestEntry(data, analyst) {
    // Convert to API format
    let harvestsData = [];

    if (data.is_pool) {
        // Create harvest entry for each vessel in pool
        data.vessel_ids.forEach(vesselId => {
            harvestsData.push({
                vessel_id: vesselId,
                harvest_date: data.harvest_date,
                harvest_volume: data.harvest_volume,
                harvest_viability: data.harvest_viability,
                harvest_vcd: data.harvest_vcd,
                notes: data.notes
            });
        });
    } else {
        harvestsData.push({
            vessel_id: data.vessel_id,
            harvest_date: data.harvest_date,
            harvest_volume: data.harvest_volume,
            harvest_viability: data.harvest_viability,
            harvest_vcd: data.harvest_vcd,
            notes: data.notes
        });
    }

    try {
        const response = await fetch('/usp/harvest/api/record-harvest/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({
                harvests: harvestsData,
                is_pool: data.is_pool,
                analyst: analyst
            })
        });

        const result = await response.json();

        if (result.success) {
            return {
                success: true,
                pd_samples: result.created_samples.map(s => s.pd_sample_id)
            };
        } else {
            return {
                success: false,
                error: result.error || 'Unknown error'
            };
        }
    } catch (error) {
        return {
            success: false,
            error: error.message
        };
    }
}

function refreshTables() {
    loadUnharvestedVessels();
    showSuccess('Tables refreshed successfully');
}

function getCookie(name) {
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
