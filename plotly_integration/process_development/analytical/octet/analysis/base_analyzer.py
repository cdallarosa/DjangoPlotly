"""
Base Analyzer Module for Octet Analysis System

This module provides the abstract base class that all Octet analyzers must inherit from.
It enforces a consistent interface across all analysis types while allowing flexibility
in implementation.

Key Concepts:
- Analysis modules work on STEPS, not entire experiments
- Users create templates with configurable parameters
- Results are standardized for easy display and export
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime


class BaseOctetAnalyzer(ABC):
    """
    Abstract base class for all Octet analysis modules.

    All concrete analyzers must implement the abstract methods defined here.
    This ensures consistency across all analysis types and makes it easy to
    add new analysis methods to the system.

    Usage:
        class MyAnalyzer(BaseOctetAnalyzer):
            # Implement all abstract properties and methods
            pass

        analyzer = MyAnalyzer(experiment, sensors, template)
        is_valid, msg = analyzer.validate_data()
        if is_valid:
            results = analyzer.analyze()
            df = analyzer.get_results_table()
            figures = analyzer.get_plot_figures()
    """

    def __init__(self, experiment, sensors=None, template=None, parameters=None):
        """
        Initialize the analyzer with experiment data.

        Args:
            experiment: OctetExperiment instance
            sensors: List of OctetSensorData instances (None = all sensors)
            template: OctetAnalysisTemplate instance (optional)
            parameters: Dict of parameters (overrides template if both provided)
        """
        self.experiment = experiment
        self.sensors = sensors or self._get_all_sensors()
        self.template = template

        # Determine parameters: explicit > template > defaults
        if parameters:
            self.parameters = {**self.get_default_parameters(), **parameters}
        elif template:
            self.parameters = {**self.get_default_parameters(), **template.parameters}
        else:
            self.parameters = self.get_default_parameters()

        self.results = {}
        self.validation_errors = []

    # ============ Required Properties ============

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Display name for this analysis type.

        Example: "Asymmetric Analysis" or "1:1 Binding Kinetics"
        """
        pass

    @property
    @abstractmethod
    def analysis_type_key(self) -> str:
        """
        Unique identifier for this analysis type.

        Must match the choices in OctetAnalysisTemplate.analysis_type
        Example: 'ASYMMETRIC', 'KINETICS_1TO1'
        """
        pass

    @property
    @abstractmethod
    def required_steps(self) -> List[str]:
        """
        Step names or types required for this analysis.

        Return empty list if analysis doesn't require specific steps.

        Example: ['Association', 'Dissociation'] for kinetics
        Example: [] for asymmetric (uses continuous association)
        """
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """
        Brief description of what this analysis does.

        Shown to users when selecting analysis type.
        """
        pass

    # ============ Required Methods ============

    @abstractmethod
    def get_default_parameters(self) -> Dict[str, Any]:
        """
        Return default parameters for this analysis type.

        These are used when no template is provided or as fallback values.

        Returns:
            Dictionary with parameter names as keys and default values.

        Example:
            {
                'proa_start': 420,
                'proa_end': 430,
                'baseline_correction': True,
                'smoothing_window': 5
            }
        """
        pass

    @abstractmethod
    def get_parameter_schema(self) -> List[Dict]:
        """
        Return UI schema for parameter inputs.

        This defines how parameters should be displayed in the UI,
        including their types, labels, constraints, and help text.

        Returns:
            List of parameter sections, where each section contains:
            - section: Section name (string)
            - parameters: List of parameter definitions

        Each parameter definition should include:
            - id: parameter key (string)
            - label: display label (string)
            - type: 'numeric', 'text', 'checkbox', 'dropdown', 'slider'
            - default: default value
            - min/max: numeric constraints (optional)
            - step: increment for numeric inputs (optional)
            - options: list of {label, value} for dropdowns (optional)
            - help_text: tooltip text (optional)
            - unit: display unit (optional, e.g., 's', 'nm', '°C')

        Example:
            [
                {
                    'section': 'ProA Loading',
                    'parameters': [
                        {
                            'id': 'proa_start',
                            'label': 'Start Time',
                            'type': 'numeric',
                            'default': 420,
                            'min': 0,
                            'step': 1,
                            'unit': 's',
                            'help_text': 'Start of ProA loading window'
                        },
                        {
                            'id': 'proa_end',
                            'label': 'End Time',
                            'type': 'numeric',
                            'default': 430,
                            'min': 0,
                            'step': 1,
                            'unit': 's'
                        }
                    ]
                }
            ]
        """
        pass

    @abstractmethod
    def validate_data(self) -> Tuple[bool, str]:
        """
        Validate that experiment has required data for this analysis.

        Checks should include:
        - Required steps are present
        - Sensors have necessary data
        - Time ranges are valid
        - Any analysis-specific requirements

        Returns:
            Tuple of (is_valid, message)
            - is_valid: True if data is suitable, False otherwise
            - message: Success message or error description

        Example:
            return True, "Data valid for asymmetric analysis"
            return False, "Missing Association step required for analysis"
        """
        pass

    @abstractmethod
    def analyze(self) -> Dict[str, Any]:
        """
        Perform the analysis using current parameters.

        This is the core analysis logic. Implementation is completely
        flexible - use whatever approach is appropriate for your analysis.

        Store results in self.results for later retrieval.

        Returns:
            Dictionary of results. Format is analyzer-specific, but should
            be structured for easy access by get_results_table() and
            get_plot_figures().

        Example structure for asymmetric:
            {
                'samples': [
                    {
                        'sample_id': 'UPFB0001',
                        'sensor': 'A1',
                        'proa_slope': 0.0123,
                        'proa_r2': 0.998,
                        'kappa_slope': 0.0456,
                        'kappa_r2': 0.995
                    },
                    ...
                ],
                'proa_standards': [...],
                'kappa_standards': [...],
                'proa_curve': {...},
                'kappa_curve': {...}
            }
        """
        pass

    @abstractmethod
    def get_results_table(self) -> pd.DataFrame:
        """
        Format analysis results as a pandas DataFrame for display.

        This DataFrame will be shown to users in the results table.
        Column names should be user-friendly and include units where appropriate.

        Returns:
            DataFrame with analysis results. Return empty DataFrame if no results.

        Example columns:
            - Sample ID
            - Sensor
            - ProA Slope (nm/s)
            - ProA R²
            - ProA Conc (µg/mL)
        """
        pass

    @abstractmethod
    def get_plot_figures(self) -> Dict[str, go.Figure]:
        """
        Generate analysis-specific plots.

        Creates Plotly figures for visualizing results. Different analysis
        types will have different plots (standard curves, fitted curves,
        heatmaps, etc.)

        Returns:
            Dictionary mapping plot names to Plotly Figure objects.
            Return empty dict if no plots available.

        Example:
            {
                'standard_curve_proa': fig1,
                'standard_curve_kappa': fig2,
                'binding_curves': fig3
            }
        """
        pass

    # ============ Optional Methods (with default implementations) ============

    def save_results(self) -> bool:
        """
        Save analysis results to database.

        Default implementation does nothing. Override if you want to
        persist results to OctetKineticAnalysis or a custom table.

        Returns:
            True if save successful, False otherwise
        """
        return False

    def export_to_excel(self, file_path: str) -> bool:
        """
        Export results to Excel file.

        Default implementation exports the results table.
        Override for custom Excel formatting.

        Args:
            file_path: Path where Excel file should be saved

        Returns:
            True if export successful, False otherwise
        """
        try:
            df = self.get_results_table()
            if df.empty:
                return False

            df.to_excel(file_path, index=False)
            return True
        except Exception as e:
            print(f"Error exporting to Excel: {e}")
            return False

    def get_summary_stats(self) -> Dict[str, Any]:
        """
        Get summary statistics for the analysis.

        Default implementation returns basic stats from results table.
        Override for analysis-specific statistics.

        Returns:
            Dictionary of summary statistics
        """
        df = self.get_results_table()
        if df.empty:
            return {}

        stats = {
            'total_samples': len(df),
            'analyzed_at': datetime.now().isoformat()
        }

        # Add numeric column stats
        numeric_cols = df.select_dtypes(include=['number']).columns
        for col in numeric_cols:
            stats[f'{col}_mean'] = df[col].mean()
            stats[f'{col}_std'] = df[col].std()
            stats[f'{col}_min'] = df[col].min()
            stats[f'{col}_max'] = df[col].max()

        return stats

    # ============ Helper Methods ============

    def _get_all_sensors(self):
        """Get all sensors for this experiment"""
        from plotly_integration.models import OctetSensorData
        return list(OctetSensorData.objects.filter(experiment=self.experiment))

    def _get_time_series_data(self, sensor, step_number=None):
        """
        Helper to get time series data for a sensor.

        Args:
            sensor: OctetSensorData instance
            step_number: Specific step number, or None for all steps

        Returns:
            QuerySet of (time, response) tuples
        """
        from plotly_integration.models import OctetTimeSeriesData

        query = OctetTimeSeriesData.objects.filter(
            run_id=self.experiment.run_id,
            sensor_location=sensor.sensor_location
        )

        if step_number is not None:
            query = query.filter(step_number=step_number)

        return query.order_by('time').values_list('time', 'response')

    def _get_step_data(self, sensor, step_name=None, step_type=None):
        """
        Helper to get step-level data for a sensor.

        Args:
            sensor: OctetSensorData instance
            step_name: Filter by step name (e.g., 'Association')
            step_type: Filter by step type (e.g., 'ASSOC')

        Returns:
            QuerySet of OctetStepData
        """
        from plotly_integration.models import OctetStepData

        query = OctetStepData.objects.filter(sensor=sensor)

        if step_name:
            query = query.filter(step_name__icontains=step_name)
        if step_type:
            query = query.filter(step_type=step_type)

        return query

    def set_parameters(self, parameters: Dict[str, Any]):
        """
        Update analysis parameters.

        Args:
            parameters: Dictionary of parameter updates
        """
        self.parameters.update(parameters)

    def get_parameter(self, key: str, default=None):
        """
        Get a specific parameter value.

        Args:
            key: Parameter name
            default: Default value if parameter not found

        Returns:
            Parameter value
        """
        return self.parameters.get(key, default)

    def export_template(self, template_name: str, description: str = "",
                       created_by: str = "", is_default: bool = False):
        """
        Save current configuration as a template.

        Args:
            template_name: Name for the template
            description: Optional description
            created_by: Username of creator
            is_default: Whether this should be the default template

        Returns:
            Created OctetAnalysisTemplate instance
        """
        from plotly_integration.models import OctetAnalysisTemplate

        template, created = OctetAnalysisTemplate.objects.update_or_create(
            template_name=template_name,
            defaults={
                'analysis_type': self.analysis_type_key,
                'parameters': self.parameters,
                'description': description,
                'created_by': created_by,
                'is_default': is_default
            }
        )

        return template

    def __str__(self):
        return f"{self.name} - {self.experiment.experiment_name}"

    def __repr__(self):
        return f"<{self.__class__.__name__}(experiment={self.experiment.id}, sensors={len(self.sensors)})>"
