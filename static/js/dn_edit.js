/**
 * DN Edit Form Manager
 * Handles DN editing, mass balance calculations, and sample linking
 */

class DNEdit {
    constructor(dnId) {
        this.dnId = dnId;
        this.dnData = null;
        this.inputSampleAutocomplete = null;
        this.outputSampleAutocomplete = null;

        this.init();
    }

    init() {
        // Load DN data
        this.loadDNData();

        // Initialize sample autocomplete
        this.initSampleAutocomplete();

        // Set up mass balance listeners
        this.setupMassBalanceListeners();

        // Set up save button
        document.getElementById('save-btn').addEventListener('click', () => {
            this.saveDN();
        });

        // Calculate initial mass balance
        this.calculateMassBalance();
    }

    initSampleAutocomplete() {
        // Input sample autocomplete
        this.inputSampleAutocomplete = new SampleAutocomplete('input-sample', {
            sampleTypes: ['PD'],
            placeholder: 'Start typing PD sample ID...',
            onSelect: (sample) => {
                console.log('Selected input sample:', sample);
            }
        });

        // Output sample autocomplete
        this.outputSampleAutocomplete = new SampleAutocomplete('output-sample', {
            sampleTypes: ['PD'],
            placeholder: 'Start typing PD sample ID...',
            onSelect: (sample) => {
                console.log('Selected output sample:', sample);
            }
        });
    }

    setupMassBalanceListeners() {
        const massBalanceFields = [
            'input-volume',
            'input-concentration',
            'output-volume',
            'output-concentration'
        ];

        massBalanceFields.forEach(fieldId => {
            const field = document.getElementById(fieldId);
            if (field) {
                field.addEventListener('blur', () => {
                    this.calculateMassBalance();
                });
            }
        });
    }

    calculateMassBalance() {
        // Get input values
        const inputVolume = parseFloat(document.getElementById('input-volume').value) || null;
        const inputConc = parseFloat(document.getElementById('input-concentration').value) || null;
        const outputVolume = parseFloat(document.getElementById('output-volume').value) || null;
        const outputConc = parseFloat(document.getElementById('output-concentration').value) || null;

        // Calculate input protein (mg)
        let inputProtein = null;
        if (inputVolume && inputConc) {
            inputProtein = inputVolume * inputConc;
            document.getElementById('calc-input-protein').textContent = inputProtein.toFixed(2);
        } else {
            document.getElementById('calc-input-protein').textContent = '-';
        }

        // Calculate output protein (mg)
        let outputProtein = null;
        if (outputVolume && outputConc) {
            outputProtein = outputVolume * outputConc;
            document.getElementById('calc-output-protein').textContent = outputProtein.toFixed(2);
        } else {
            document.getElementById('calc-output-protein').textContent = '-';
        }

        // Calculate yield (%)
        if (inputProtein && outputProtein && inputProtein > 0) {
            const yield_pct = (outputProtein / inputProtein) * 100;
            const yieldElem = document.getElementById('calc-yield');
            yieldElem.textContent = yield_pct.toFixed(2);

            // Color code yield
            if (yield_pct >= 90) {
                yieldElem.className = 'ms-2 text-success fw-bold';
            } else if (yield_pct >= 80) {
                yieldElem.className = 'ms-2 text-warning fw-bold';
            } else {
                yieldElem.className = 'ms-2 text-danger fw-bold';
            }
        } else {
            document.getElementById('calc-yield').textContent = '-';
            document.getElementById('calc-yield').className = 'ms-2';
        }

        // Calculate concentration factor
        if (inputConc && outputConc && inputConc > 0) {
            const concFactor = outputConc / inputConc;
            document.getElementById('calc-conc-factor').textContent = concFactor.toFixed(2);
        } else {
            document.getElementById('calc-conc-factor').textContent = '-';
        }
    }

    async loadDNData() {
        try {
            const response = await DSPUtils.apiCall(`/dsp/dn/api/${this.dnId}/`);
            this.dnData = response.data;
            console.log('Loaded DN data:', this.dnData);
        } catch (error) {
            console.error('Failed to load DN data:', error);
            DSPUtils.showToast('Failed to load DN data', 'danger');
        }
    }

    async saveDN() {
        try {
            // Collect form data
            const data = {
                project_id: document.getElementById('project-id').value.trim(),
                unit_operation: document.getElementById('unit-operation').value,
                status: document.getElementById('status').value,
                created_by: document.getElementById('created-by').value.trim(),
                assigned_to: document.getElementById('assigned-to').value.trim(),
                scouting_details: document.getElementById('scouting-details').value.trim(),
                notes: document.getElementById('notes').value.trim(),
                input_pd_sample_id: document.getElementById('input-sample').value.trim() || null,
                output_pd_sample_id: document.getElementById('output-sample').value.trim() || null,
                input_volume: parseFloat(document.getElementById('input-volume').value) || null,
                input_concentration: parseFloat(document.getElementById('input-concentration').value) || null,
                output_volume: parseFloat(document.getElementById('output-volume').value) || null,
                output_concentration: parseFloat(document.getElementById('output-concentration').value) || null
            };

            // Validate required fields
            if (!data.project_id || !data.unit_operation) {
                DSPUtils.showToast('Please fill in Project ID and Unit Operation', 'warning');
                return;
            }

            // Show loading
            const saveBtn = document.getElementById('save-btn');
            saveBtn.disabled = true;
            saveBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Saving...';

            // Save DN
            const response = await DSPUtils.apiCall(`/dsp/dn/api/${this.dnId}/update/`, {
                method: 'PUT',
                body: JSON.stringify(data)
            });

            // Show success
            DSPUtils.showToast(response.message || 'DN updated successfully', 'success');

            // Reload data
            await this.loadDNData();

        } catch (error) {
            DSPUtils.showToast(error.message || 'Failed to save DN', 'danger');
        } finally {
            const saveBtn = document.getElementById('save-btn');
            saveBtn.disabled = false;
            saveBtn.innerHTML = '<i class="bi bi-save"></i> Save Changes';
        }
    }
}
