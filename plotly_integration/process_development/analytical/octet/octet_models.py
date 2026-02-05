"""
Django Models for Octet Data
Designed to import from consolidated Excel file

All models have 'Octet' prefix as requested
Matches the 7 sheets in the consolidated Excel file
"""

from django.db import models
from django.contrib.postgres.fields import ArrayField


class OctetExperiment(models.Model):
    """
    Main experiment table - imported from 'Experiment Metadata' sheet
    One row per experiment (one per consolidated Excel file)
    """
    # Primary identifiers
    run_id = models.CharField(max_length=100, unique=True, help_text="UUID from manifest")
    experiment_name = models.CharField(max_length=255, db_index=True)

    # Experiment classification (from ExpMethod.fmf)
    experiment_type = models.CharField(
        max_length=50,
        db_index=True,
        help_text="KINETICS, QUANTITATION, SCREENING, EPITOPE"
    )
    experiment_subtype = models.CharField(
        max_length=50,
        blank=True,
        help_text="KBASIC, EPITOPE, etc."
    )
    description = models.TextField(blank=True)

    # Timing
    experiment_datetime = models.CharField(max_length=50, blank=True, help_text="From ExpMethod")
    start_datetime = models.DateTimeField(null=True, blank=True, help_text="From FRD files")

    # Instrument metadata
    machine_name = models.CharField(max_length=100, blank=True)
    instrument_type = models.CharField(max_length=50, blank=True)
    instrument_serial = models.CharField(max_length=50, blank=True)
    sensor_type = models.CharField(max_length=100, blank=True)

    # Experimental parameters
    temperature = models.FloatField(null=True, blank=True, help_text="°C")
    cycle_time_ms = models.IntegerField(null=True, blank=True)
    flow_rate_units = models.CharField(max_length=20, default='RPM')
    concentration_units = models.CharField(max_length=20, default='µg/ml')
    molar_conc_units = models.CharField(max_length=20, default='nM')

    # User & method info
    user_name = models.CharField(max_length=100, blank=True, db_index=True)
    method_template = models.CharField(max_length=500, blank=True)

    # File tracking
    consolidated_file_path = models.CharField(max_length=500, help_text="Path to consolidated Excel")
    original_folder_path = models.CharField(max_length=500, blank=True, help_text="Original data folder")

    # Import tracking
    date_imported = models.DateTimeField(auto_now_add=True)
    imported_by = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = 'octet_experiment'
        ordering = ['-start_datetime']
        indexes = [
            models.Index(fields=['run_id']),
            models.Index(fields=['experiment_name']),
            models.Index(fields=['experiment_type', 'experiment_subtype']),
            models.Index(fields=['start_datetime']),
            models.Index(fields=['user_name']),
        ]

    def __str__(self):
        return f"{self.experiment_name} ({self.experiment_type})"


class OctetSensorData(models.Model):
    """
    Results for each sensor - imported from 'Results Table' sheet
    One row per sensor (typically 8-96 per experiment)
    """
    # Foreign key to experiment
    experiment = models.ForeignKey(
        OctetExperiment,
        on_delete=models.CASCADE,
        related_name='sensors'
    )

    # Sensor identification
    sensor_location = models.CharField(max_length=10, help_text="A1, B1, etc.")
    sensor_type = models.CharField(max_length=100, blank=True)

    # Sample information
    sample_id = models.CharField(max_length=255, blank=True, db_index=True)
    loading_sample_id = models.CharField(max_length=255, blank=True)

    # Well locations (from Results Table)
    baseline_location = models.CharField(max_length=10, blank=True)
    loading_location = models.CharField(max_length=10, blank=True)
    association_location = models.CharField(max_length=10, blank=True)

    # Concentration
    concentration = models.FloatField(null=True, blank=True)
    concentration_units = models.CharField(max_length=20, blank=True)

    # Response (calculated binding)
    response = models.FloatField(null=True, blank=True, help_text="Binding response (nm)")

    # Quality flags (from Results Table)
    selected = models.CharField(max_length=5, default='x')
    include = models.CharField(max_length=5, default='x')
    cycle = models.IntegerField(default=1)

    class Meta:
        db_table = 'octet_sensor_data'
        ordering = ['sensor_location']
        unique_together = [['experiment', 'sensor_location', 'cycle']]
        indexes = [
            models.Index(fields=['experiment', 'sensor_location']),
            models.Index(fields=['sample_id']),
            models.Index(fields=['loading_sample_id']),
        ]

    def __str__(self):
        return f"{self.experiment.experiment_name} - {self.sensor_location}: {self.sample_id}"


class OctetStepData(models.Model):
    """
    Step-level data for each sensor - imported from 'Step Summary' sheet
    Multiple rows per sensor (one per experimental step)
    """
    # Foreign key to sensor
    sensor = models.ForeignKey(
        OctetSensorData,
        on_delete=models.CASCADE,
        related_name='steps'
    )

    # Step identification
    step_number = models.IntegerField()
    step_name = models.CharField(max_length=100, db_index=True)
    step_type = models.CharField(max_length=50)
    step_status = models.CharField(max_length=20, default='OK')

    # Sample info for this step
    sample_location = models.CharField(max_length=10)
    sample_id = models.CharField(max_length=255, blank=True)
    sample_group = models.CharField(max_length=100, blank=True)
    sample_row = models.CharField(max_length=5, blank=True)
    well_type = models.CharField(max_length=50, blank=True)

    # Concentration for this step
    concentration = models.CharField(max_length=50, blank=True)
    concentration_units = models.CharField(max_length=20, blank=True)

    # Timing
    start_time = models.FloatField(null=True, blank=True, help_text="Start time (s)")
    assay_time = models.FloatField(null=True, blank=True, help_text="Duration (s)")
    actual_time = models.FloatField(null=True, blank=True, help_text="Actual duration (s)")

    # Environmental
    temperature = models.FloatField(null=True, blank=True, help_text="°C")
    flow_rate = models.IntegerField(null=True, blank=True, help_text="RPM")

    # Statistics (calculated from time series)
    data_points = models.IntegerField(null=True, blank=True)
    mean_response = models.FloatField(null=True, blank=True, help_text="nm")
    final_response = models.FloatField(null=True, blank=True, help_text="nm")

    class Meta:
        db_table = 'octet_step_data'
        ordering = ['sensor', 'step_number']
        unique_together = [['sensor', 'step_number']]
        indexes = [
            models.Index(fields=['sensor', 'step_number']),
            models.Index(fields=['step_name']),
            models.Index(fields=['step_type']),
        ]

    def __str__(self):
        return f"{self.sensor.sensor_location} - Step {self.step_number}: {self.step_name}"


class OctetTimeSeriesData(models.Model):
    """
    Time series data points - imported from 'Time Series Data' sheet

    TWO STORAGE OPTIONS:
    1. Individual rows (one per time point) - CURRENT APPROACH
       - Pros: Easy to query specific time ranges
       - Cons: Many rows (51,200 for 16 sensors)

    2. ArrayField (PostgreSQL) - ALTERNATIVE (commented out below)
       - Pros: Much faster, fewer rows
       - Cons: Requires PostgreSQL, harder to query

    For now using individual rows for maximum compatibility
    """
    # Foreign key to step
    step = models.ForeignKey(
        OctetStepData,
        on_delete=models.CASCADE,
        related_name='time_series'
    )

    # Time series point
    time = models.FloatField(help_text="Time in seconds")
    response = models.FloatField(help_text="Response in nm")

    class Meta:
        db_table = 'octet_time_series_data'
        ordering = ['step', 'time']
        indexes = [
            models.Index(fields=['step', 'time']),
        ]

    def __str__(self):
        return f"{self.step} - t={self.time:.2f}s"


# ALTERNATIVE: ArrayField approach (PostgreSQL only)
# Uncomment this class and comment out OctetTimeSeriesData above if using PostgreSQL
"""
class OctetTimeSeriesData(models.Model):
    '''
    Time series stored as arrays - ONE ROW PER STEP
    Much more efficient for PostgreSQL
    '''
    step = models.OneToOneField(
        OctetStepData,
        on_delete=models.CASCADE,
        related_name='time_series'
    )

    # Arrays of time and response
    time_array = ArrayField(
        models.FloatField(),
        help_text="Time points in seconds"
    )
    response_array = ArrayField(
        models.FloatField(),
        help_text="Response values in nm"
    )

    points_count = models.IntegerField()

    class Meta:
        db_table = 'octet_time_series_data'

    def __str__(self):
        return f"{self.step} - {self.points_count} points"
"""


class OctetSensorLayout(models.Model):
    """
    Sensor plate layout - imported from 'Sensor Layout' sheet
    Defines which sensors are used and their types
    """
    experiment = models.ForeignKey(
        OctetExperiment,
        on_delete=models.CASCADE,
        related_name='sensor_layout'
    )

    sensor_location = models.CharField(max_length=10)
    sensor_state = models.IntegerField(help_text="0=unused, 1=active")
    sensor_type = models.CharField(max_length=100, blank=True)
    sensor_lot = models.CharField(max_length=100, blank=True)
    sensor_info = models.TextField(blank=True)

    class Meta:
        db_table = 'octet_sensor_layout'
        unique_together = [['experiment', 'sensor_location']]
        indexes = [
            models.Index(fields=['experiment', 'sensor_location']),
        ]

    def __str__(self):
        return f"{self.experiment.experiment_name} - {self.sensor_location}: {self.sensor_type}"


class OctetSampleLayout(models.Model):
    """
    Sample plate layout - imported from 'Sample Layout' sheet
    Defines what's in each well of the sample plate
    """
    experiment = models.ForeignKey(
        OctetExperiment,
        on_delete=models.CASCADE,
        related_name='sample_layout'
    )

    sample_location = models.CharField(max_length=10)
    sample_type = models.CharField(max_length=50, help_text="BUFFER, SAMPLE, KLOAD, etc.")
    sample_state = models.IntegerField(help_text="0=unused, 2=active")
    sample_id = models.CharField(max_length=255, blank=True)
    sample_group = models.CharField(max_length=100, blank=True)
    sample_conc = models.FloatField(null=True, blank=True)
    sample_info = models.TextField(blank=True)

    class Meta:
        db_table = 'octet_sample_layout'
        unique_together = [['experiment', 'sample_location']]
        indexes = [
            models.Index(fields=['experiment', 'sample_location']),
            models.Index(fields=['sample_id']),
        ]

    def __str__(self):
        return f"{self.experiment.experiment_name} - {self.sample_location}: {self.sample_id}"


class OctetStepSequence(models.Model):
    """
    Experimental step sequence - imported from 'Step Sequence' sheet
    Defines the method protocol (order of steps)
    """
    experiment = models.ForeignKey(
        OctetExperiment,
        on_delete=models.CASCADE,
        related_name='step_sequence'
    )

    step_name = models.CharField(max_length=100)
    step_order = models.IntegerField(help_text="Order in sequence")
    assay_time = models.FloatField(help_text="Duration in seconds")
    flow_rate = models.IntegerField(help_text="RPM")
    step_type = models.IntegerField(help_text="Numeric step type code")

    class Meta:
        db_table = 'octet_step_sequence'
        ordering = ['experiment', 'step_order']
        unique_together = [['experiment', 'step_order']]
        indexes = [
            models.Index(fields=['experiment', 'step_order']),
        ]

    def __str__(self):
        return f"{self.experiment.experiment_name} - {self.step_order}: {self.step_name}"


# ============================================================================
# ANALYSIS RESULTS MODELS (for storing curve fitting results)
# These are NOT imported from Excel - they're created by analysis dashboard
# ============================================================================

class OctetKineticAnalysis(models.Model):
    """
    Kinetic analysis results (curve fitting)
    Created by analysis dashboard, not from Excel import
    """
    sensor = models.ForeignKey(
        OctetSensorData,
        on_delete=models.CASCADE,
        related_name='kinetic_analyses'
    )

    # Analysis metadata
    analysis_method = models.CharField(
        max_length=100,
        choices=[
            ('1_TO_1_BINDING', '1:1 Binding'),
            ('2_TO_1_BINDING', '2:1 Heterogeneous Ligand'),
            ('STEADY_STATE', 'Steady-State Analysis'),
            ('MASS_TRANSPORT', 'Mass Transport Limitation'),
            ('CUSTOM', 'Custom Model'),
        ],
        default='1_TO_1_BINDING'
    )
    analysis_date = models.DateTimeField(auto_now_add=True)
    analyzed_by = models.CharField(max_length=100, blank=True)

    # Kinetic parameters
    KD = models.FloatField(null=True, blank=True, help_text="Dissociation constant (M)")
    kon = models.FloatField(null=True, blank=True, help_text="Association rate (1/Ms)")
    koff = models.FloatField(null=True, blank=True, help_text="Dissociation rate (1/s)")
    Rmax = models.FloatField(null=True, blank=True, help_text="Maximum response (nm)")

    # Intermediate parameters
    kobs = models.FloatField(null=True, blank=True, help_text="Observed rate (1/s)")
    Req = models.FloatField(null=True, blank=True, help_text="Equilibrium response (nm)")

    # Goodness of fit
    chi_squared = models.FloatField(null=True, blank=True)
    R_squared_assoc = models.FloatField(null=True, blank=True)
    R_squared_dissoc = models.FloatField(null=True, blank=True)

    # Steady-state specific
    SSG_KD = models.FloatField(null=True, blank=True)
    SSG_Rmax = models.FloatField(null=True, blank=True)
    SSG_R_squared = models.FloatField(null=True, blank=True)

    # Fit status
    fit_converged = models.BooleanField(default=False)
    fit_error_message = models.TextField(blank=True)

    # Fitted curves (optional - for plotting)
    # If using PostgreSQL, uncomment these:
    # fitted_time = ArrayField(models.FloatField(), null=True, blank=True)
    # fitted_response = ArrayField(models.FloatField(), null=True, blank=True)
    # residuals = ArrayField(models.FloatField(), null=True, blank=True)

    class Meta:
        db_table = 'octet_kinetic_analysis'
        ordering = ['-analysis_date']
        indexes = [
            models.Index(fields=['sensor']),
            models.Index(fields=['analysis_method']),
        ]

    def __str__(self):
        kd_str = f"KD={self.KD:.2e}" if self.KD else "KD=N/A"
        return f"{self.sensor} - {self.analysis_method} ({kd_str})"


# ============================================================================
# MODEL RELATIONSHIPS SUMMARY
# ============================================================================
"""
OctetExperiment (1 per Excel file)
    ├── OctetSensorData (16 sensors in your example)
    │       ├── OctetStepData (12 steps per sensor = 192 total)
    │       │       └── OctetTimeSeriesData (3,200 points per sensor = 51,200 total)
    │       └── OctetKineticAnalysis (created by analysis dashboard)
    │
    ├── OctetSensorLayout (96 rows - full sensor plate)
    ├── OctetSampleLayout (96 rows - full sample plate)
    └── OctetStepSequence (8 rows - method steps)

IMPORT ORDER:
1. OctetExperiment (from 'Experiment Metadata' sheet)
2. OctetSensorLayout (from 'Sensor Layout' sheet)
3. OctetSampleLayout (from 'Sample Layout' sheet)
4. OctetStepSequence (from 'Step Sequence' sheet)
5. OctetSensorData (from 'Results Table' sheet)
6. OctetStepData (from 'Step Summary' sheet)
7. OctetTimeSeriesData (from 'Time Series Data' sheet)

QUERY EXAMPLES:
--------------
# Get all experiments
experiments = OctetExperiment.objects.filter(experiment_type='KINETICS')

# Get sensors for an experiment
experiment = OctetExperiment.objects.get(experiment_name='...')
sensors = experiment.sensors.all()

# Get time series for a specific sensor and step
sensor = OctetSensorData.objects.get(id=1)
assoc_step = sensor.steps.get(step_name='Association')
time_series = assoc_step.time_series.all()

# Plot binding curve
import matplotlib.pyplot as plt
times = [ts.time for ts in time_series]
responses = [ts.response for ts in time_series]
plt.plot(times, responses)
"""
