"""
DSP (Downstream Processing) Models
These models are specific to the DSP apps and use dsp_ table prefix
They reference the existing LIMS models in plotly_integration
"""
from django.db import models
from django.contrib.auth.models import User
from plotly_integration.models import LimsSampleAnalysis


class DspDnAssignment(models.Model):
    """
    Development Number (DN) Assignment tracking
    Manages DSP experiments and their relationships to samples
    Table: dsp_dn_assignment
    """
    dn = models.BigIntegerField(primary_key=True)

    # Project and experiment details
    project_id = models.CharField(max_length=255, db_index=True)
    unit_operation = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        choices=[
            ('ProA', 'Protein A'),
            ('AEX', 'Anion Exchange'),
            ('CEX', 'Cation Exchange'),
            ('CHT', 'Ceramic Hydroxyapatite'),
            ('VI', 'Viral Inactivation'),
            ('UFDF', 'Ultrafiltration/Diafiltration'),
            ('DF', 'Diafiltration'),
        ]
    )
    study_name = models.CharField(max_length=255, blank=True)
    experiment_purpose = models.TextField(blank=True)
    scouting_details = models.CharField(max_length=255, null=True, blank=True)
    notes = models.TextField(null=True, blank=True)

    # Status tracking
    status = models.CharField(
        max_length=50,
        default="Pending",
        choices=[
            ('Pending', 'Pending'),
            ('In Progress', 'In Progress'),
            ('Completed', 'Completed'),
            ('Cancelled', 'Cancelled'),
        ]
    )

    # Assignment tracking
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="dsp_dns_created"
    )
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="dsp_dns_assigned"
    )

    # Sample linking (references LIMS samples)
    input_pd_sample = models.ForeignKey(
        LimsSampleAnalysis,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="dsp_dn_as_input",
        help_text="Input PD sample for this DN experiment"
    )
    output_pd_sample = models.ForeignKey(
        LimsSampleAnalysis,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="dsp_dn_as_output",
        help_text="Output PD sample for this DN experiment"
    )

    # Mass Balance fields
    input_volume = models.FloatField(null=True, blank=True, help_text="Input volume in mL")
    input_concentration = models.FloatField(null=True, blank=True, help_text="Input concentration in mg/mL")
    output_volume = models.FloatField(null=True, blank=True, help_text="Output volume in mL")
    output_concentration = models.FloatField(null=True, blank=True, help_text="Output concentration in mg/mL")
    load_volume = models.FloatField(null=True, blank=True, help_text="Load volume in mL")

    # Link to source material (if used)
    source_material = models.ForeignKey(
        'DspSourceMaterial',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="used_in_dns"
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'dsp_dn_assignment'
        ordering = ['-dn']
        indexes = [
            models.Index(fields=['project_id']),
            models.Index(fields=['status']),
            models.Index(fields=['unit_operation']),
        ]

    def __str__(self):
        return f"DN-{self.dn} ({self.project_id})"

    @property
    def input_protein_mg(self):
        """Calculate input protein amount in mg"""
        if self.input_volume and self.input_concentration:
            return self.input_volume * self.input_concentration
        return None

    @property
    def output_protein_mg(self):
        """Calculate output protein amount in mg"""
        if self.output_volume and self.output_concentration:
            return self.output_volume * self.output_concentration
        return None

    @property
    def yield_percentage(self):
        """Calculate yield percentage"""
        input_protein = self.input_protein_mg
        output_protein = self.output_protein_mg
        if input_protein and output_protein and input_protein > 0:
            return (output_protein / input_protein) * 100
        return None

    @property
    def concentration_factor(self):
        """Calculate concentration factor"""
        if self.input_concentration and self.output_concentration and self.input_concentration > 0:
            return self.output_concentration / self.input_concentration
        return None


class DspSourceMaterial(models.Model):
    """
    Source Material generation tracking
    Manages preparation of materials used in DN experiments
    Table: dsp_source_material
    """
    sm_id = models.BigIntegerField(primary_key=True)

    # Project details
    project_id = models.CharField(max_length=255, blank=True, null=True, db_index=True)
    name = models.CharField(max_length=255, blank=True, null=True)
    source_description = models.TextField(null=True, blank=True)
    notes = models.TextField(null=True, blank=True)

    # The resulting sample from this source material prep (references LIMS)
    resulting_sample = models.ForeignKey(
        LimsSampleAnalysis,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="dsp_source_material_record"
    )

    # Input samples used to create this source material (references LIMS)
    input_samples = models.ManyToManyField(
        LimsSampleAnalysis,
        related_name="dsp_used_in_source_materials",
        blank=True
    )

    # Process parameters
    source_volume = models.FloatField(null=True, blank=True, help_text="Source volume in mL")
    final_conductivity = models.FloatField(null=True, blank=True, help_text="Conductivity in mS/cm")
    final_pH = models.FloatField(null=True, blank=True)
    final_concentration = models.FloatField(null=True, blank=True, help_text="Concentration in mg/mL")
    final_total_volume = models.FloatField(null=True, blank=True, help_text="Total volume in mL")

    # Tracking
    created_by = models.ForeignKey(
        User,
        related_name="dsp_source_materials_created",
        on_delete=models.SET_NULL,
        null=True
    )
    updated_by = models.ForeignKey(
        User,
        related_name="dsp_source_materials_updated",
        on_delete=models.SET_NULL,
        null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'dsp_source_material'
        ordering = ['-sm_id']
        indexes = [
            models.Index(fields=['project_id']),
        ]

    def __str__(self):
        return f"SM-{self.sm_id} ({self.name or 'Unnamed'})"


class DspSourceMaterialStep(models.Model):
    """
    Individual process steps in source material generation
    Table: dsp_source_material_step
    """
    source_material = models.ForeignKey(
        DspSourceMaterial,
        on_delete=models.CASCADE,
        related_name='steps'
    )
    step_number = models.IntegerField()
    process = models.CharField(
        max_length=100,
        choices=[
            ('Concentration', 'Concentration'),
            ('Diafiltration', 'Diafiltration'),
            ('Buffer Exchange', 'Buffer Exchange'),
            ('Pooling', 'Pooling'),
            ('Dilution', 'Dilution'),
            ('pH Adjustment', 'pH Adjustment'),
            ('Other', 'Other'),
        ]
    )
    notes = models.TextField(blank=True)

    # Process parameters
    buffer_used = models.CharField(max_length=255, blank=True)
    start_volume = models.FloatField(null=True, blank=True, help_text="Starting volume in mL")
    end_volume = models.FloatField(null=True, blank=True, help_text="Ending volume in mL")

    class Meta:
        db_table = 'dsp_source_material_step'
        ordering = ['source_material', 'step_number']
        unique_together = [['source_material', 'step_number']]

    def __str__(self):
        return f"SM-{self.source_material.sm_id} Step {self.step_number}: {self.process}"


class DspPdSample(models.Model):
    """
    Extended metadata for PD samples specific to DSP workflows

    Supports dual-system approach during transition:
    - Legacy samples link via 'sample' (LimsSampleAnalysis)
    - New samples link via 'analytical_sample' (AnalyticalSampleAnalysis)

    Table: dsp_pd_sample
    """
    # NEW: Link to analytical app sample (for new PD# samples)
    analytical_sample = models.OneToOneField(
        'analytical.AnalyticalSampleAnalysis',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='dsp_metadata',
        help_text="Link to new analytical sample (preferred for new PD# samples)"
    )

    # LEGACY: Link to the core LIMS sample (for existing samples)
    # Note: This is now nullable to support the dual-system approach
    sample = models.OneToOneField(
        LimsSampleAnalysis,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='dsp_metadata_legacy',
        help_text="Link to legacy LIMS sample (for backward compatibility)"
    )

    # DSP-specific metadata
    storage_location = models.CharField(max_length=255, blank=True)
    storage_conditions = models.CharField(max_length=255, blank=True)

    # Quality flags
    is_qualified = models.BooleanField(default=False)
    qualification_date = models.DateField(null=True, blank=True)

    # Genealogy tracking
    parent_dn = models.ForeignKey(
        DspDnAssignment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='child_samples'
    )

    # Custom notes for DSP team
    dsp_notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'dsp_pd_sample'

    def __str__(self):
        if self.analytical_sample:
            return f"DSP metadata for {self.analytical_sample.sample_id}"
        elif self.sample:
            return f"DSP metadata for {self.sample.sample_id}"
        return f"DSP PD Sample"

    def get_sample_id(self):
        """Helper method to get sample_id from either source"""
        if self.analytical_sample:
            return self.analytical_sample.sample_id
        elif self.sample:
            return self.sample.sample_id
        return None
