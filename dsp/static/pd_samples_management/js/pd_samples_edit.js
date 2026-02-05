/**
 * PD Sample Edit Form Manager
 * Handles PD sample editing and DN linking
 */

class PDSampleEdit {
    constructor(sampleId) {
        this.sampleId = sampleId;
        this.sampleData = null;

        this.init();
    }

    init() {
        // Load sample data
        this.loadSampleData();

        // Set up save button
        document.getElementById('save-btn').addEventListener('click', () => {
            this.saveSample();
        });
    }

    async loadSampleData() {
        try {
            const response = await DSPUtils.apiCall(`/dsp/samples/api/get/${this.sampleId}/`);
            this.sampleData = response.data;
            console.log('Loaded sample data:', this.sampleData);
        } catch (error) {
            console.error('Failed to load sample data:', error);
            DSPUtils.showToast('Failed to load sample data', 'danger');
        }
    }

    async saveSample() {
        try {
            // Collect form data
            const data = {
                project_id: document.getElementById('project-id').value.trim(),
                sample_date: document.getElementById('sample-date').value || null,
                analyst: document.getElementById('analyst').value.trim(),
                status: document.getElementById('status').value,
                description: document.getElementById('description').value.trim(),
                a280_result: parseFloat(document.getElementById('a280-result').value) || null,
                notes: document.getElementById('notes').value.trim(),
                dn_id: document.getElementById('linked-dn').value.trim() || null
            };

            // Validate required fields
            if (!data.project_id) {
                DSPUtils.showToast('Please fill in Project ID', 'warning');
                return;
            }

            // Show loading
            const saveBtn = document.getElementById('save-btn');
            saveBtn.disabled = true;
            saveBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Saving...';

            // Save sample
            const response = await DSPUtils.apiCall(`/dsp/samples/api/update/${this.sampleId}/`, {
                method: 'PUT',
                body: JSON.stringify(data)
            });

            // Show success
            DSPUtils.showToast(response.data.message || 'Sample updated successfully', 'success');

            // Reload data
            await this.loadSampleData();

        } catch (error) {
            DSPUtils.showToast(error.message || 'Failed to save sample', 'danger');
        } finally {
            const saveBtn = document.getElementById('save-btn');
            saveBtn.disabled = false;
            saveBtn.innerHTML = '<i class="bi bi-save"></i> Save Changes';
        }
    }
}
