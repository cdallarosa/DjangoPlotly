from django.db import models


class EmpowerReport(models.Model):
    """
    Report model for Empower-based analytical data (SEC, Titer, etc.)
    Replaces the old Report model in plotly_integration with a cleaner structure
    """
    REPORT_TYPE_CHOICES = [
        ('SEC', 'Size Exclusion Chromatography'),
        ('TITER', 'Titer Analysis'),
        ('CE-SDS', 'Capillary Electrophoresis SDS'),
        ('CIEF', 'Capillary Isoelectric Focusing'),
    ]

    report_id = models.AutoField(primary_key=True)
    report_name = models.CharField(max_length=255, help_text="User-friendly report name")
    project_id = models.CharField(max_length=100, help_text="Project identifier (e.g., SI-54X1)")
    user_initials = models.CharField(max_length=10, help_text="Creator's initials")
    report_type = models.CharField(max_length=20, choices=REPORT_TYPE_CHOICES, default='SEC')

    # Sample data stored as JSON: [{"result_id": 123, "sample_name": "FB1429", "group": "Control"}]
    sample_data = models.JSONField(
        help_text="Array of sample objects with result_id, sample_name, and group"
    )

    # Plot settings stored as JSON: {"peak_mode": "height", "main_peak_rt": 10.5, "low_mw_cutoff": 12, ...}
    plot_settings = models.JSONField(
        null=True,
        blank=True,
        help_text="User-specific plot settings including peak detection mode, cutoffs, colors, etc."
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'empower_report'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['report_type']),
            models.Index(fields=['project_id']),
        ]

    def __str__(self):
        return f"{self.report_name} ({self.report_type}) - {self.report_id}"

    def get_result_ids(self):
        """Extract list of result IDs from sample_data"""
        if not self.sample_data:
            return []
        return [sample['result_id'] for sample in self.sample_data]

    def get_groups(self):
        """Get unique group names from sample_data"""
        if not self.sample_data:
            return []
        groups = set()
        for sample in self.sample_data:
            if 'group' in sample and sample['group']:
                groups.add(sample['group'])
        return sorted(list(groups))


# =============================================================================
# OPTIMIZED EMPOWER DATA MODELS
# =============================================================================
# These models use a unified_key (integer hash) for efficient joins
# Optimized for SEC application - only essential fields included
# =============================================================================

def generate_unified_key(system_name, identifier):
    """
    Generate deterministic integer hash for (system_name, identifier).

    This creates a unique composite key that simplifies database joins
    by replacing complex composite keys with a single integer column.

    Args:
        system_name: str - Instrument system name (e.g., 'UPLC1')
        identifier: int - Either result_id or injection_id

    Returns:
        int: 63-bit signed integer hash (MySQL BIGINT compatible)

    Example:
        >>> generate_unified_key('UPLC1', 12345)
        7234567890123456789
    """
    import hashlib
    combined = f"{system_name}:{identifier}"
    hash_obj = hashlib.sha256(combined.encode())
    # Convert first 8 bytes to integer, then mask to 63 bits (keep it positive for MySQL BIGINT)
    hash_val = int.from_bytes(hash_obj.digest()[:8], 'big', signed=False)
    # Mask to 63 bits to fit in signed BIGINT (max: 9,223,372,036,854,775,807)
    return hash_val & 0x7FFFFFFFFFFFFFFF


class EmpowerSampleMetadata(models.Model):
    """
    Optimized sample metadata for Empower analytical data.

    Links result_ids (from reports) to injection_ids (from raw instrument data).
    Contains comprehensive sample information for SEC and other analytical methods.

    Primary Key: unified_key_metadata (hash of result_id + system_name)
    Secondary Key: unified_key_timeseries (hash of injection_id + system_name)

    The dual-key design enables:
    - Report lookups via result_id+system_name (primary key)
    - Time series data linking via injection_id+system_name (foreign key)
    """

    # PRIMARY KEY: Hash of (result_id + system_name)
    unified_key_metadata = models.BigIntegerField(
        primary_key=True,
        help_text="Hash of (result_id, system_name) - primary identifier for reports"
    )

    # SECONDARY KEY: Hash of (injection_id + system_name) - links to TimeSeriesData
    unified_key_timeseries = models.BigIntegerField(
        db_index=True,
        help_text="Hash of (injection_id, system_name) - links to raw time series data"
    )

    # CORE IDENTIFIERS
    result_id = models.IntegerField(
        db_index=True,
        help_text="Empower result ID - links to EmpowerReport.sample_data"
    )
    system_name = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Instrument system name (e.g., 'UPLC1', 'UPLC2')"
    )
    injection_id = models.IntegerField(
        null=True,
        blank=True,
        help_text="Empower injection ID - maps to raw instrument data"
    )

    # SAMPLE INFORMATION
    sample_name = models.CharField(
        max_length=255,
        help_text="Sample name displayed in plots and tables"
    )
    dilution = models.FloatField(
        null=True,
        blank=True,
        help_text="Sample dilution factor"
    )
    sample_type = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Sample type classification"
    )

    # COLUMN INFORMATION
    column_id = models.IntegerField(
        null=True,
        blank=True,
        help_text="Column ID from Empower"
    )
    column_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Chromatography column name"
    )
    column_serial_number = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Column serial number"
    )

    # METHOD INFORMATION
    instrument_method_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Instrument method name"
    )
    instrument_method_id = models.IntegerField(
        null=True,
        blank=True,
        help_text="Instrument method ID"
    )
    processing_method = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Data processing method name"
    )
    processed_channel_description = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Description of processed channel"
    )

    # RUN INFORMATION
    injection_volume = models.FloatField(
        null=True,
        blank=True,
        help_text="Injection volume (µL)"
    )
    run_time = models.FloatField(
        null=True,
        blank=True,
        help_text="Run time in minutes"
    )
    date_acquired = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Timestamp when sample was acquired"
    )
    acquired_by = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="User who acquired the sample"
    )

    # PROJECT/SAMPLE SET INFORMATION
    project_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Project name from Empower"
    )
    sample_set_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Sample set name from Empower"
    )
    sample_set_id = models.IntegerField(
        null=True,
        blank=True,
        help_text="Sample set ID from Empower"
    )

    class Meta:
        db_table = 'empower_sample_metadata'
        indexes = [
            models.Index(fields=['unified_key_timeseries'], name='esm_ts_key_idx'),
            models.Index(fields=['result_id'], name='esm_result_id_idx'),
            models.Index(fields=['system_name', 'injection_id'], name='esm_sys_inj_idx'),
            models.Index(fields=['sample_name', '-date_acquired'], name='esm_name_date_idx'),
        ]
        verbose_name = 'Empower Sample Metadata'
        verbose_name_plural = 'Empower Sample Metadata'

    def __str__(self):
        return f"{self.sample_name} (Result: {self.result_id}, System: {self.system_name})"

    def save(self, *args, **kwargs):
        """Auto-generate both unified keys if not set"""
        if not self.unified_key_metadata:
            self.unified_key_metadata = generate_unified_key(self.system_name, self.result_id)
        if not self.unified_key_timeseries:
            self.unified_key_timeseries = generate_unified_key(self.system_name, self.injection_id)
        super().save(*args, **kwargs)


class EmpowerTimeSeriesData(models.Model):
    """
    Optimized time series chromatography data.

    Stores raw UV280, UV260, and Pressure traces from instrument.
    Links to EmpowerSampleMetadata via unified_key_timeseries (injection_id + system_name).

    Composite Unique: (unified_key_timeseries, time)
    """

    # FOREIGN KEY: Reference to EmpowerSampleMetadata via injection_id+system_name hash
    unified_key_timeseries = models.BigIntegerField(
        db_index=True,
        help_text="Hash of (injection_id, system_name) - links to EmpowerSampleMetadata.unified_key_timeseries"
    )

    # REFERENCE FIELDS (for backward compatibility and debugging)
    injection_id = models.IntegerField(
        null=True,  # Temporarily nullable for migration
        help_text="Empower injection ID - this is the actual injection ID, not result_id"
    )
    system_name = models.CharField(
        max_length=255,
        help_text="Instrument system name - reference field from parent metadata"
    )

    # TIME DIMENSION
    time = models.FloatField(
        help_text="Time in minutes (X-axis for chromatogram)"
    )

    # CHANNEL DATA
    channel_1 = models.FloatField(
        null=True,
        blank=True,
        help_text="UV280 absorbance (mAU)"
    )
    channel_2 = models.FloatField(
        null=True,
        blank=True,
        help_text="UV260 absorbance (mAU)"
    )
    channel_3 = models.FloatField(
        null=True,
        blank=True,
        help_text="Pressure (psi or bar)"
    )

    class Meta:
        db_table = 'empower_time_series_data'
        unique_together = ('unified_key_timeseries', 'time')
        indexes = [
            models.Index(fields=['unified_key_timeseries', 'time'], name='ets_key_time_idx'),
        ]
        verbose_name = 'Empower Time Series Data'
        verbose_name_plural = 'Empower Time Series Data'

    def __str__(self):
        return f"TimePoint(key={self.unified_key_timeseries}, t={self.time:.2f})"


class EmpowerPeakResults(models.Model):
    """
    Optimized peak detection results from Empower.

    Stores detected peaks with retention time, boundaries, area, and height.
    Used for HMW/Main/LMW percentage calculations in SEC analysis.

    Links to EmpowerSampleMetadata via unified_key_metadata (result_id + system_name).

    Primary Key: Auto-incrementing ID
    Foreign Key: unified_key_metadata for fast joins to EmpowerSampleMetadata
    """

    # PRIMARY KEY
    id = models.AutoField(
        primary_key=True,
        help_text="Auto-incrementing primary key"
    )

    # FOREIGN KEY: Reference to EmpowerSampleMetadata via result_id+system_name hash
    unified_key_metadata = models.BigIntegerField(
        db_index=True,
        help_text="Hash of (result_id, system_name) - links to EmpowerSampleMetadata.unified_key_metadata"
    )

    # REFERENCE FIELDS (for backward compatibility and direct queries)
    result_id = models.IntegerField(
        help_text="Empower result ID - reference field"
    )
    system_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Instrument system name - reference field"
    )

    # CHANNEL INFORMATION
    channel_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Channel name (e.g., 'UV280', 'UV260')"
    )

    # PEAK IDENTIFICATION
    peak_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Peak name from Empower"
    )
    peak_retention_time = models.FloatField(
        null=True,
        blank=True,
        help_text="Peak retention time in minutes"
    )

    # PEAK BOUNDARIES
    peak_start_time = models.FloatField(
        null=True,
        blank=True,
        help_text="Peak start time in minutes (for HMW boundary)"
    )
    peak_end_time = models.FloatField(
        null=True,
        blank=True,
        help_text="Peak end time in minutes (for LMW boundary)"
    )

    # PEAK METRICS
    area = models.IntegerField(
        null=True,
        blank=True,
        help_text="Peak area (for percentage calculations)"
    )
    percent_area = models.FloatField(
        null=True,
        blank=True,
        help_text="Percent of total area"
    )
    height = models.IntegerField(
        null=True,
        blank=True,
        help_text="Peak height (for peak mode='height' selection)"
    )

    # PEAK QUALITY METRICS
    asym_at_10 = models.FloatField(
        null=True,
        blank=True,
        help_text="Asymmetry at 10% height"
    )
    plate_count = models.FloatField(
        null=True,
        blank=True,
        help_text="Theoretical plate count"
    )
    res_hh = models.FloatField(
        null=True,
        blank=True,
        help_text="Resolution (half-height)"
    )

    class Meta:
        db_table = 'empower_peak_results'
        indexes = [
            models.Index(fields=['unified_key_metadata'], name='epr_key_idx'),
            models.Index(fields=['result_id', 'system_name'], name='epr_result_sys_idx'),
            models.Index(fields=['unified_key_metadata', 'peak_retention_time'], name='epr_key_rt_idx'),
        ]
        verbose_name = 'Empower Peak Result'
        verbose_name_plural = 'Empower Peak Results'

    def __str__(self):
        return f"Peak(Result: {self.result_id}, RT={self.peak_retention_time:.2f}, Area={self.area})"

class EmpowerManualPeakResults(models.Model):
    """
    Manual peak integration results using custom integration algorithms.

    Stores manually integrated peaks with retention time, boundaries, area, and height.
    Used for HMW/Main/LMW percentage calculations in SEC analysis with alternative
    integration methods (trapezoid, Simpson's, custom algorithms).

    Links to EmpowerSampleMetadata via unified_key_metadata (result_id + system_name).

    Primary Key: Auto-incrementing ID
    Foreign Key: unified_key_metadata for fast joins to EmpowerSampleMetadata
    """

    # PRIMARY KEY
    id = models.AutoField(
        primary_key=True,
        help_text="Auto-incrementing primary key"
    )

    # FOREIGN KEY: Reference to EmpowerSampleMetadata via result_id+system_name hash
    unified_key_metadata = models.BigIntegerField(
        db_index=True,
        help_text="Hash of (result_id, system_name) - links to EmpowerSampleMetadata.unified_key_metadata"
    )

    # REFERENCE FIELDS (for backward compatibility and direct queries)
    result_id = models.IntegerField(
        help_text="Empower result ID - reference field"
    )
    system_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Instrument system name - reference field"
    )

    # INTEGRATION METHOD
    integration_method = models.CharField(
        max_length=50,
        default='trapezoid',
        help_text="Integration algorithm used (trapezoid, simpson, custom)"
    )

    # CHANNEL INFORMATION
    channel_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Channel name (e.g., 'UV280', 'UV260')"
    )

    # PEAK IDENTIFICATION
    peak_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Peak name"
    )
    peak_retention_time = models.FloatField(
        null=True,
        blank=True,
        help_text="Peak retention time in minutes"
    )

    # PEAK BOUNDARIES
    peak_start_time = models.FloatField(
        null=True,
        blank=True,
        help_text="Peak start time in minutes (for HMW boundary)"
    )
    peak_end_time = models.FloatField(
        null=True,
        blank=True,
        help_text="Peak end time in minutes (for LMW boundary)"
    )

    # PEAK METRICS (calculated by integration algorithm)
    area = models.FloatField(
        null=True,
        blank=True,
        help_text="Peak area calculated by integration algorithm"
    )
    percent_area = models.FloatField(
        null=True,
        blank=True,
        help_text="Percent of total area"
    )
    height = models.FloatField(
        null=True,
        blank=True,
        help_text="Peak height (maximum intensity in peak region)"
    )

    # PEAK QUALITY METRICS
    asym_at_10 = models.FloatField(
        null=True,
        blank=True,
        help_text="Asymmetry at 10% height"
    )
    plate_count = models.FloatField(
        null=True,
        blank=True,
        help_text="Theoretical plate count"
    )
    res_hh = models.FloatField(
        null=True,
        blank=True,
        help_text="Resolution (half-height)"
    )

    # BASELINE AND INTEGRATION PARAMETERS
    baseline = models.FloatField(
        null=True,
        blank=True,
        help_text="Calculated baseline value used for integration"
    )
    baseline_method = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        default='linear',
        help_text="Baseline calculation method (minimum, linear, polynomial)"
    )
    baseline_window_size = models.IntegerField(
        null=True,
        blank=True,
        default=10,
        help_text="Window size for baseline calculation"
    )

    # ADVANCED QUALITY METRICS
    signal_to_noise = models.FloatField(
        null=True,
        blank=True,
        help_text="Signal-to-noise ratio (peak height / baseline noise std)"
    )
    width_at_half_height = models.FloatField(
        null=True,
        blank=True,
        help_text="Peak width at 50% height (minutes)"
    )
    width_at_base = models.FloatField(
        null=True,
        blank=True,
        help_text="Peak width at base (minutes)"
    )
    tailing_factor = models.FloatField(
        null=True,
        blank=True,
        help_text="USP tailing factor"
    )

    # AUDIT FIELDS
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when peak was created"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Timestamp when peak was last updated"
    )

    class Meta:
        db_table = 'empower_manual_peak_results'
        indexes = [
            models.Index(fields=['unified_key_metadata'], name='empr_key_idx'),
            models.Index(fields=['result_id', 'system_name'], name='empr_result_sys_idx'),
            models.Index(fields=['unified_key_metadata', 'peak_retention_time'], name='empr_key_rt_idx'),
            models.Index(fields=['integration_method'], name='empr_method_idx'),
        ]
        verbose_name = 'Empower Manual Peak Result'
        verbose_name_plural = 'Empower Manual Peak Results'

    def __str__(self):
        return f"ManualPeak(Result: {self.result_id}, RT={self.peak_retention_time:.2f}, Area={self.area}, Method={self.integration_method})"


class EmpowerChromMetadata(models.Model):
    """
    Chromatography run metadata and computed statistics.

    Stores aggregate statistics calculated from time series data for each injection.
    Links to EmpowerTimeSeriesData via unified_key_timeseries (injection_id + system_name).

    This table tracks pressure statistics, retention time ranges, and channel mappings
    for quality control and run validation.
    """

    # PRIMARY KEY: Hash of (injection_id + system_name)
    unified_key_timeseries = models.BigIntegerField(
        primary_key=True,
        help_text="Hash of (injection_id, system_name) - links to EmpowerTimeSeriesData"
    )

    # CORE IDENTIFIERS
    injection_id = models.IntegerField(
        db_index=True,
        null=True,  # Temporarily nullable for migration
        help_text="Empower injection ID - links to raw instrument data"
    )
    system_name = models.CharField(
        max_length=255,
        db_index=True,
        null=True,  # Temporarily nullable for migration
        help_text="Instrument system name (e.g., 'UPLC1', 'UPLC2')"
    )

    # SAMPLE INFORMATION
    sample_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Sample name from instrument"
    )
    sample_set_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Sample set name from Empower"
    )
    sample_set_id = models.IntegerField(
        null=True,
        blank=True,
        help_text="Sample set ID from Empower"
    )

    # CHANNEL MAPPING (which channels are present in this run)
    channel_1 = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Channel 1 name (e.g., 'UV280', 'Pressure')"
    )
    channel_2 = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Channel 2 name (e.g., 'UV260')"
    )
    channel_3 = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Channel 3 name (e.g., 'Conductivity')"
    )

    # COMPUTED STATISTICS (calculated from TimeSeriesData)
    average_pressure = models.FloatField(
        null=True,
        blank=True,
        help_text="Average pressure across the run"
    )
    max_pressure = models.FloatField(
        null=True,
        blank=True,
        help_text="Maximum pressure during the run"
    )
    min_pressure = models.FloatField(
        null=True,
        blank=True,
        help_text="Minimum pressure during the run"
    )
    pressure_variance = models.FloatField(
        null=True,
        blank=True,
        help_text="Pressure variance (quality metric)"
    )
    pressure_stddev = models.FloatField(
        null=True,
        blank=True,
        help_text="Pressure standard deviation"
    )
    retention_time_range = models.FloatField(
        null=True,
        blank=True,
        help_text="Total retention time range (max_time - min_time)"
    )
    peak_pressure_time = models.FloatField(
        null=True,
        blank=True,
        help_text="Time when maximum pressure occurred"
    )

    class Meta:
        db_table = 'empower_chrom_metadata'
        indexes = [
            models.Index(fields=['injection_id'], name='ecm_inj_idx'),
            models.Index(fields=['system_name', 'injection_id'], name='ecm_sys_inj_idx'),
        ]
        verbose_name = 'Empower Chromatography Metadata'
        verbose_name_plural = 'Empower Chromatography Metadata'

    def __str__(self):
        return f"ChromRun(Injection: {self.injection_id}, System: {self.system_name})"

    def save(self, *args, **kwargs):
        """Auto-generate unified_key_timeseries if not set"""
        if not self.unified_key_timeseries:
            self.unified_key_timeseries = generate_unified_key(self.system_name, self.injection_id)
        super().save(*args, **kwargs)


class EmpowerColumnLogbook(models.Model):
    """
    Column usage tracking for chromatography columns.

    Maintains a log of total injections and last use date for each column
    to track column lifetime and schedule maintenance/replacement.
    """

    id = models.AutoField(primary_key=True)
    column_serial_number = models.CharField(
        max_length=255,
        unique=True,
        help_text="Unique column serial number"
    )
    column_name = models.CharField(
        max_length=255,
        help_text="Column name/type"
    )
    total_injections = models.IntegerField(
        default=0,
        help_text="Total number of injections on this column"
    )
    most_recent_injection_date = models.DateField(
        null=True,
        blank=True,
        help_text="Date of most recent injection"
    )

    class Meta:
        db_table = 'empower_column_logbook'
        indexes = [
            models.Index(fields=['column_serial_number'], name='ecl_serial_idx'),
            models.Index(fields=['-most_recent_injection_date'], name='ecl_date_idx'),
        ]
        verbose_name = 'Empower Column Logbook'
        verbose_name_plural = 'Empower Column Logbook'

    def __str__(self):
        return f"{self.column_name} ({self.column_serial_number}) - {self.total_injections} injections"


class EmpowerSystemInformation(models.Model):
    """
    System configuration for Empower instruments.

    Maps instrument system names to their channel configurations.
    Used by import scripts to correctly assign channel data to database columns.
    """

    system_name = models.CharField(
        max_length=255,
        primary_key=True,
        help_text="Unique system name (e.g., 'UPLC1', 'UPLC2')"
    )
    channel_1 = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Channel 1 name (typically pressure or UV280)"
    )
    channel_2 = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Channel 2 name (typically UV260)"
    )
    channel_3 = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text="Channel 3 name (typically conductivity or other detector)"
    )

    class Meta:
        db_table = 'empower_system_information'
        verbose_name = 'Empower System Information'
        verbose_name_plural = 'Empower System Information'

    def __str__(self):
        return f"{self.system_name} - Ch1:{self.channel_1}, Ch2:{self.channel_2}, Ch3:{self.channel_3}"


# =============================================================================
# ANALYTICAL DSP SAMPLE MODELS
# =============================================================================
# These models support DSP workflows where upstream samples are assigned PD#
# identifiers and tracked through analytical testing.
# Designed to coexist with existing LIMS tables during transition.
# =============================================================================

STATUS_CHOICES = [
    ('in_progress', 'In Progress'),
    ('complete', 'Complete'),
    ('archived', 'Archived'),
    ('failed', 'Failed'),
]


class AnalyticalSampleAnalysis(models.Model):
    """
    Central hub for DSP analytical samples (PD# samples).

    Replaces the role of LimsSampleAnalysis for new DSP samples created
    when upstream samples are handed off to the DSP group.

    Links directly to USPVessel to track sample origin.
    OneToOne relationships to result tables for analytical data.

    Table: analytical_sample_analysis
    """

    # PRIMARY KEY
    sample_id = models.CharField(
        max_length=100,
        primary_key=True,
        help_text="Sample identifier (e.g., 'PD12345')"
    )

    # SAMPLE METADATA
    sample_date = models.DateField(
        null=True,
        blank=True,
        help_text="Date sample was created/collected"
    )
    project_id = models.CharField(
        max_length=100,
        help_text="Project identifier (e.g., 'SI-54X1')"
    )
    description = models.CharField(
        max_length=256,
        blank=True,
        help_text="Sample description"
    )
    analyst = models.CharField(
        max_length=100,
        help_text="Analyst who created/is responsible for the sample"
    )

    # ANALYTICAL DATA
    a280_result = models.FloatField(
        null=True,
        blank=True,
        help_text="A280 absorbance result (protein concentration indicator)"
    )

    # VESSEL LINK (supports pooling - multiple vessels per PD#)
    vessels = models.ManyToManyField(
        'plotly_integration.USPVessel',
        blank=True,
        related_name='analytical_samples',
        help_text="Link to upstream vessel(s) (UPFB#) this sample came from. Supports pooling."
    )

    # NOTES AND STATUS
    notes = models.TextField(
        blank=True,
        null=True,
        help_text="General notes about the sample"
    )
    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default='in_progress',
        help_text="Sample processing status"
    )

    # AUDIT FIELDS
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when sample was created"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Timestamp when sample was last updated"
    )

    class Meta:
        db_table = 'analytical_sample_analysis'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['project_id']),
            models.Index(fields=['status']),
            models.Index(fields=['-created_at']),
        ]
        verbose_name = 'Analytical Sample Analysis'
        verbose_name_plural = 'Analytical Sample Analyses'

    def __str__(self):
        return f"{self.sample_id} - {self.project_id}"


class AnalyticalTiterResult(models.Model):
    """
    Titer analysis results for analytical samples.

    Stores protein concentration/titer measurements.
    OneToOne relationship with AnalyticalSampleAnalysis.

    Table: analytical_titer_result
    """

    # PRIMARY KEY & FOREIGN KEY
    sample_id = models.OneToOneField(
        AnalyticalSampleAnalysis,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='titer_result',
        help_text="Link to parent sample"
    )

    # TITER DATA
    titer = models.FloatField(
        null=True,
        blank=True,
        help_text="Titer result (typically mg/mL or g/L)"
    )

    # QUALITY CONTROL
    qc_pass = models.BooleanField(
        default=True,
        help_text="Whether sample passed QC"
    )

    # STATUS
    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default='in_progress',
        help_text="Analysis status"
    )

    # AUDIT FIELDS
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'analytical_titer_result'
        verbose_name = 'Analytical Titer Result'
        verbose_name_plural = 'Analytical Titer Results'

    def __str__(self):
        return f"{self.sample_id.sample_id} - Titer: {self.titer}"


class AnalyticalSecResult(models.Model):
    """
    Size Exclusion Chromatography (SEC) results for analytical samples.

    Stores HMW, Main Peak, and LMW percentages plus raw peak data.
    OneToOne relationship with AnalyticalSampleAnalysis.

    Table: analytical_sec_result
    """

    # PRIMARY KEY & FOREIGN KEY
    sample_id = models.OneToOneField(
        AnalyticalSampleAnalysis,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='sec_result',
        help_text="Link to parent sample"
    )

    # SEC RESULTS
    main_peak = models.FloatField(
        blank=True,
        null=True,
        help_text="Main peak percentage"
    )
    hmw = models.FloatField(
        blank=True,
        null=True,
        help_text="High Molecular Weight percentage"
    )
    lmw = models.FloatField(
        blank=True,
        null=True,
        help_text="Low Molecular Weight percentage"
    )

    # RAW DATA
    peak_data = models.JSONField(
        blank=True,
        null=True,
        help_text="Raw peak data from instrument (JSON format)"
    )

    # QUALITY CONTROL
    qc_pass = models.BooleanField(
        default=True,
        help_text="Whether sample passed QC"
    )

    # STATUS
    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default='in_progress',
        help_text="Analysis status"
    )

    # AUDIT FIELDS
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'analytical_sec_result'
        verbose_name = 'Analytical SEC Result'
        verbose_name_plural = 'Analytical SEC Results'

    def __str__(self):
        return f"{self.sample_id.sample_id} - Main: {self.main_peak}%, HMW: {self.hmw}%, LMW: {self.lmw}%"


class AnalyticalHcpResult(models.Model):
    """
    Host Cell Protein (HCP) analysis results for analytical samples.

    Measures residual host cell proteins in purified samples.
    OneToOne relationship with AnalyticalSampleAnalysis.

    Table: analytical_hcp_result
    """

    # PRIMARY KEY & FOREIGN KEY
    sample_id = models.OneToOneField(
        AnalyticalSampleAnalysis,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='hcp_result',
        help_text="Link to parent sample"
    )

    # HCP DATA
    hcp_level = models.FloatField(
        help_text="Host Cell Protein level"
    )
    unit = models.CharField(
        max_length=20,
        default='ng/mg',
        help_text="Unit of measurement (e.g., ng/mg, ppm)"
    )

    # NOTES
    notes = models.TextField(
        blank=True,
        help_text="Additional notes about the analysis"
    )

    # STATUS
    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default='in_progress',
        help_text="Analysis status"
    )

    # AUDIT FIELDS
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'analytical_hcp_result'
        verbose_name = 'Analytical HCP Result'
        verbose_name_plural = 'Analytical HCP Results'

    def __str__(self):
        return f"{self.sample_id.sample_id} - HCP: {self.hcp_level} {self.unit}"


class AnalyticalCiefResult(models.Model):
    """
    Capillary Isoelectric Focusing (cIEF) results for analytical samples.

    Measures charge variants (acidic, main, basic) of therapeutic proteins.
    OneToOne relationship with AnalyticalSampleAnalysis.

    Table: analytical_cief_result
    """

    # PRIMARY KEY & FOREIGN KEY
    sample_id = models.OneToOneField(
        AnalyticalSampleAnalysis,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='cief_result',
        help_text="Link to parent sample"
    )

    # CIEF RESULTS
    main_peak = models.FloatField(
        help_text="Main peak percentage"
    )
    acidic_variants = models.FloatField(
        help_text="Acidic variants percentage"
    )
    basic_variants = models.FloatField(
        help_text="Basic variants percentage"
    )

    # RAW DATA
    band_pattern = models.JSONField(
        blank=True,
        null=True,
        help_text="Band pattern data (JSON format)"
    )

    # NOTES
    notes = models.TextField(
        blank=True,
        help_text="Additional notes about the analysis"
    )

    # STATUS
    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default='in_progress',
        help_text="Analysis status"
    )

    # AUDIT FIELDS
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'analytical_cief_result'
        verbose_name = 'Analytical cIEF Result'
        verbose_name_plural = 'Analytical cIEF Results'

    def __str__(self):
        return f"{self.sample_id.sample_id} - Main: {self.main_peak}%, Acidic: {self.acidic_variants}%, Basic: {self.basic_variants}%"


class AnalyticalCeSdsResult(models.Model):
    """
    Capillary Electrophoresis SDS (CE-SDS) results for analytical samples.

    Measures purity and degradation products under reducing/non-reducing conditions.
    OneToOne relationship with AnalyticalSampleAnalysis.

    Table: analytical_ce_sds_result
    """

    # PRIMARY KEY & FOREIGN KEY
    sample_id = models.OneToOneField(
        AnalyticalSampleAnalysis,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='ce_sds_result',
        help_text="Link to parent sample"
    )

    # CE-SDS RESULTS
    purity = models.FloatField(
        help_text="Purity percentage"
    )

    # RAW DATA
    band_pattern = models.JSONField(
        blank=True,
        null=True,
        help_text="Band pattern data (JSON format)"
    )

    # NOTES
    notes = models.TextField(
        blank=True,
        help_text="Additional notes about the analysis"
    )

    # STATUS
    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default='in_progress',
        help_text="Analysis status"
    )

    # AUDIT FIELDS
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'analytical_ce_sds_result'
        verbose_name = 'Analytical CE-SDS Result'
        verbose_name_plural = 'Analytical CE-SDS Results'

    def __str__(self):
        return f"{self.sample_id.sample_id} - Purity: {self.purity}%"


class AnalyticalProaResult(models.Model):
    """
    Protein A (ProA) residual analysis results for analytical samples.

    Measures residual Protein A from purification column.
    OneToOne relationship with AnalyticalSampleAnalysis.

    Table: analytical_proa_result
    """

    # PRIMARY KEY & FOREIGN KEY
    sample_id = models.OneToOneField(
        AnalyticalSampleAnalysis,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='proa_result',
        help_text="Link to parent sample"
    )

    # PROTEIN A DATA
    proa_level = models.FloatField(
        help_text="Protein A level"
    )
    unit = models.CharField(
        max_length=20,
        default='ng/mg',
        help_text="Unit of measurement (e.g., ng/mg, ppm)"
    )

    # NOTES
    notes = models.TextField(
        blank=True,
        help_text="Additional notes about the analysis"
    )

    # STATUS
    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default='in_progress',
        help_text="Analysis status"
    )

    # AUDIT FIELDS
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'analytical_proa_result'
        verbose_name = 'Analytical Protein A Result'
        verbose_name_plural = 'Analytical Protein A Results'

    def __str__(self):
        return f"{self.sample_id.sample_id} - ProA: {self.proa_level} {self.unit}"
