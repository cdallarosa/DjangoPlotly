/**
 * Main Harvest Management Workflow
 * Handles modal display, form submission, and table refreshing
 */

// Bootstrap modal and toast instances
let harvestModal;
let successToast;
let errorToast;

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // Initialize tables
    initUnharvestedTable();
    initHarvestedTable();

    // Initialize Bootstrap components
    harvestModal = new bootstrap.Modal(document.getElementById('harvest-modal'));
    successToast = new bootstrap.Toast(document.getElementById('success-toast'));
    errorToast = new bootstrap.Toast(document.getElementById('error-toast'));

    // Load initial data
    loadUnharvestedVessels();
    loadHarvestedVessels();

    // Set up event listeners
    setupEventListeners();
});

function setupEventListeners() {
    // Record Harvest button
    document.getElementById('record-harvest-btn').addEventListener('click', openHarvestModal);

    // Submit Harvest button
    document.getElementById('submit-harvest-btn').addEventListener('click', submitHarvest);

    // Refresh button
    document.getElementById('refresh-btn').addEventListener('click', refreshTables);

    // Filter inputs (with debouncing)
    let filterTimeout;
    ['project-filter', 'cell-line-filter'].forEach(filterId => {
        document.getElementById(filterId).addEventListener('input', function() {
            clearTimeout(filterTimeout);
            filterTimeout = setTimeout(() => {
                loadUnharvestedVessels();
                loadHarvestedVessels();
            }, 500);
        });
    });
}

function openHarvestModal() {
    const selectedVessels = getSelectedVessels();

    if (selectedVessels.length === 0) {
        showError('Please select at least one vessel to harvest');
        return;
    }

    // Update modal title with count
    document.getElementById('modal-vessel-count').textContent = selectedVessels.length;

    // Generate forms for each selected vessel
    const formsContainer = document.getElementById('harvest-forms-container');
    formsContainer.innerHTML = '';

    const today = new Date().toISOString().split('T')[0]; // YYYY-MM-DD format

    selectedVessels.forEach((vessel, index) => {
        const formHtml = `
            <div class="vessel-harvest-form mb-4 p-3 border rounded" data-vessel-id="${vessel.vessel_id}">
                <h6 class="text-primary">
                    <i class="fas fa-flask"></i> ${vessel.vessel_id}
                    <span class="text-muted small">| ${vessel.cell_line || 'N/A'} | ${vessel.program || 'N/A'} | ${vessel.clone || 'N/A'}</span>
                </h6>

                <div class="row g-3">
                    <div class="col-md-6">
                        <label class="form-label">Harvest Date <span class="text-danger">*</span></label>
                        <input type="date" class="form-control harvest-date" value="${today}" required>
                    </div>

                    <div class="col-md-6">
                        <label class="form-label">Harvest Viability (%) <span class="text-danger">*</span></label>
                        <input type="number" class="form-control harvest-viability" step="0.1" min="0" max="100" placeholder="e.g., 95.2" required>
                    </div>

                    <div class="col-md-6">
                        <label class="form-label">Harvest VCD (cells/mL) <span class="text-danger">*</span></label>
                        <input type="number" class="form-control harvest-vcd" step="0.01" min="0" placeholder="e.g., 12500000" required>
                        <small class="text-muted">Enter in cells/mL (e.g., 12.5M = 12500000)</small>
                    </div>

                    <div class="col-md-6">
                        <label class="form-label">Harvest Volume (mL) <span class="text-danger">*</span></label>
                        <input type="number" class="form-control harvest-volume" step="1" min="0" placeholder="e.g., 1500" required>
                    </div>

                    <div class="col-12">
                        <label class="form-label">Notes (optional)</label>
                        <textarea class="form-control harvest-notes" rows="2" placeholder="Additional notes about this harvest..."></textarea>
                    </div>
                </div>
            </div>
        `;

        formsContainer.insertAdjacentHTML('beforeend', formHtml);
    });

    // Show the modal
    harvestModal.show();
}

function submitHarvest() {
    const analyst = document.getElementById('current-user').value.trim() || 'System';
    const forms = document.querySelectorAll('.vessel-harvest-form');

    // Collect harvest data from all forms
    const harvestsData = [];
    let isValid = true;

    forms.forEach(form => {
        const vesselId = form.dataset.vesselId;
        const harvestDate = form.querySelector('.harvest-date').value;
        const harvestViability = parseFloat(form.querySelector('.harvest-viability').value);
        const harvestVcd = parseFloat(form.querySelector('.harvest-vcd').value);
        const harvestVolume = parseFloat(form.querySelector('.harvest-volume').value);
        const notes = form.querySelector('.harvest-notes').value.trim();

        // Validation
        if (!harvestDate || isNaN(harvestViability) || isNaN(harvestVcd) || isNaN(harvestVolume)) {
            isValid = false;
            form.classList.add('border-danger');
            return;
        }

        form.classList.remove('border-danger');

        harvestsData.push({
            vessel_id: vesselId,
            harvest_date: harvestDate,
            harvest_viability: harvestViability,
            harvest_vcd: harvestVcd,
            harvest_volume: harvestVolume,
            notes: notes
        });
    });

    if (!isValid) {
        showError('Please fill in all required fields (marked with *)');
        return;
    }

    // Disable submit button to prevent double-submission
    const submitBtn = document.getElementById('submit-harvest-btn');
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Submitting...';

    // Submit to API
    fetch('/usp/harvest/api/record-harvest/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({
            harvests: harvestsData,
            analyst: analyst
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Build success message with PD#s
            const pdNumbers = data.created_samples.map(s => s.pd_sample_id).join(', ');
            const message = `Successfully harvested ${data.updated_count} vessel(s). Created PD#: ${pdNumbers}`;

            showSuccess(message);

            // Close modal
            harvestModal.hide();

            // Refresh both tables
            setTimeout(() => {
                refreshTables();
            }, 500);

        } else {
            // Show errors
            let errorMsg = 'Failed to record harvest:\n';
            if (data.errors && data.errors.length > 0) {
                errorMsg += data.errors.map(e => `${e.vessel_id}: ${e.error}`).join('\n');
            } else {
                errorMsg += data.error || 'Unknown error';
            }

            showError(errorMsg);
        }
    })
    .catch(error => {
        console.error('Fetch error:', error);
        showError('Network error while submitting harvest');
    })
    .finally(() => {
        // Re-enable submit button
        submitBtn.disabled = false;
        submitBtn.innerHTML = '<i class="fas fa-save"></i> Submit Harvest';
    });
}

function refreshTables() {
    // Clear selection
    clearSelection();

    // Reload both tables
    loadUnharvestedVessels();
    loadHarvestedVessels();

    showSuccess('Tables refreshed successfully');
}

function showSuccess(message) {
    document.getElementById('toast-message').textContent = message;
    successToast.show();
}

function showError(message) {
    document.getElementById('error-toast-message').textContent = message;
    errorToast.show();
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
