"""
Analysis Manager - Registry for all Octet analysis types

This module provides the central registry for all available analysis types.
It acts as a factory for creating analyzer instances and provides utilities
for discovering available analyses.
"""

from typing import Dict, List, Optional, Type
from .base_analyzer import BaseOctetAnalyzer


class AnalysisManager:
    """
    Central registry for all Octet analysis types.

    This class maintains a registry of all available analyzer classes and
    provides factory methods for creating instances.

    Usage:
        # Get list of available analyses
        analyses = AnalysisManager.get_available_analyses()

        # Create an analyzer instance
        analyzer = AnalysisManager.create_analyzer(
            analysis_type='ASYMMETRIC',
            experiment=experiment,
            sensors=sensors,
            template=template
        )

        # Get analyzer class
        analyzer_class = AnalysisManager.get_analyzer_class('ASYMMETRIC')
    """

    # Registry of analyzer classes (will be populated as analyzers are imported)
    _analyzers: Dict[str, Type[BaseOctetAnalyzer]] = {}

    @classmethod
    def register(cls, analysis_type_key: str):
        """
        Decorator to register an analyzer class.

        Usage:
            @AnalysisManager.register('ASYMMETRIC')
            class AsymmetricAnalyzer(BaseOctetAnalyzer):
                ...
        """
        def decorator(analyzer_class: Type[BaseOctetAnalyzer]):
            cls._analyzers[analysis_type_key] = analyzer_class
            return analyzer_class
        return decorator

    @classmethod
    def register_analyzer(cls, analyzer_class: Type[BaseOctetAnalyzer]):
        """
        Manually register an analyzer class.

        Args:
            analyzer_class: Analyzer class to register (must inherit from BaseOctetAnalyzer)
        """
        if not issubclass(analyzer_class, BaseOctetAnalyzer):
            raise TypeError(f"{analyzer_class.__name__} must inherit from BaseOctetAnalyzer")

        # Use the analyzer's analysis_type_key class attribute
        try:
            # Get the key from the class attribute
            analysis_type_key = analyzer_class.analysis_type_key
        except AttributeError:
            raise ValueError(f"{analyzer_class.__name__} must define analysis_type_key attribute")

        cls._analyzers[analysis_type_key] = analyzer_class

    @classmethod
    def get_analyzer_class(cls, analysis_type: str) -> Optional[Type[BaseOctetAnalyzer]]:
        """
        Get analyzer class by type key.

        Args:
            analysis_type: Analysis type key (e.g., 'ASYMMETRIC')

        Returns:
            Analyzer class, or None if not found
        """
        return cls._analyzers.get(analysis_type)

    @classmethod
    def create_analyzer(cls, analysis_type: str, experiment, sensors=None,
                       template=None, parameters=None) -> BaseOctetAnalyzer:
        """
        Factory method to create an analyzer instance.

        Args:
            analysis_type: Analysis type key (e.g., 'ASYMMETRIC')
            experiment: OctetExperiment instance
            sensors: List of OctetSensorData instances (optional)
            template: OctetAnalysisTemplate instance (optional)
            parameters: Dict of parameters to override template/defaults (optional)

        Returns:
            Analyzer instance

        Raises:
            ValueError: If analysis_type is not registered
        """
        analyzer_class = cls.get_analyzer_class(analysis_type)

        if not analyzer_class:
            available = ', '.join(cls._analyzers.keys())
            raise ValueError(
                f"Unknown analysis type: '{analysis_type}'. "
                f"Available types: {available}"
            )

        return analyzer_class(
            experiment=experiment,
            sensors=sensors,
            template=template,
            parameters=parameters
        )

    @classmethod
    def get_available_analyses(cls, experiment=None) -> List[Dict]:
        """
        Get list of all available analysis types.

        Args:
            experiment: Optional OctetExperiment to check compatibility

        Returns:
            List of dicts with analysis information:
            [
                {
                    'key': 'ASYMMETRIC',
                    'name': 'Asymmetric Analysis',
                    'description': '...',
                    'class': AsymmetricAnalyzer,
                    'compatible': True  # Only if experiment provided
                },
                ...
            ]
        """
        analyses = []

        for key, analyzer_class in cls._analyzers.items():
            info = {
                'type_key': key,
                'name': analyzer_class.name,  # Get class attribute
                'description': analyzer_class.description,
                'class': analyzer_class
            }

            # Check compatibility if experiment provided
            if experiment:
                try:
                    # Create temporary instance to validate
                    temp_analyzer = analyzer_class(experiment=experiment)
                    is_valid, message = temp_analyzer.validate_data()
                    info['compatible'] = is_valid
                    info['validation_message'] = message
                except Exception as e:
                    info['compatible'] = False
                    info['validation_message'] = str(e)

            analyses.append(info)

        return analyses

    @classmethod
    def get_compatible_analyses(cls, experiment) -> List[Dict]:
        """
        Get only analyses that are compatible with the given experiment.

        Args:
            experiment: OctetExperiment instance

        Returns:
            List of compatible analysis info dicts
        """
        all_analyses = cls.get_available_analyses(experiment)
        return [a for a in all_analyses if a.get('compatible', False)]

    @classmethod
    def list_registered_types(cls) -> List[str]:
        """
        Get list of all registered analysis type keys.

        Returns:
            List of analysis type keys
        """
        return list(cls._analyzers.keys())

    @classmethod
    def is_registered(cls, analysis_type: str) -> bool:
        """
        Check if an analysis type is registered.

        Args:
            analysis_type: Analysis type key

        Returns:
            True if registered, False otherwise
        """
        return analysis_type in cls._analyzers

    @classmethod
    def unregister(cls, analysis_type: str) -> bool:
        """
        Unregister an analysis type.

        Useful for testing or dynamic plugin management.

        Args:
            analysis_type: Analysis type key to remove

        Returns:
            True if unregistered, False if not found
        """
        if analysis_type in cls._analyzers:
            del cls._analyzers[analysis_type]
            return True
        return False

    @classmethod
    def get_analysis_info(cls, analysis_type: str) -> Optional[Dict]:
        """
        Get detailed information about a specific analysis type.

        Args:
            analysis_type: Analysis type key

        Returns:
            Dict with analysis information, or None if not found
        """
        analyzer_class = cls.get_analyzer_class(analysis_type)

        if not analyzer_class:
            return None

        # Create temp instance to get methods
        temp_instance = analyzer_class(experiment=None)

        return {
            'key': analysis_type,
            'name': analyzer_class.name,
            'description': analyzer_class.description,
            'required_steps': analyzer_class.required_steps,
            'default_parameters': temp_instance.get_default_parameters(),
            'parameter_schema': temp_instance.get_parameter_schema(),
            'class': analyzer_class
        }


# Auto-import and register analyzers when this module is imported
def _auto_register_analyzers():
    """
    Automatically discover and register all analyzer classes.

    This function is called when the module is imported.
    It looks for analyzer modules and registers them.
    """
    try:
        # Import asymmetric analyzer
        from .asymmetric.asymmetric_analyzer import AsymmetricAnalyzer
        AnalysisManager.register_analyzer(AsymmetricAnalyzer)
    except ImportError:
        pass  # Analyzer not yet implemented

    # Import other analyzers as they're created
    # try:
    #     from .kinetics.one_to_one_binding import OneToOneBindingAnalyzer
    #     AnalysisManager.register_analyzer(OneToOneBindingAnalyzer)
    # except ImportError:
    #     pass

    # try:
    #     from .quantitation.titer_analyzer import TiterAnalyzer
    #     AnalysisManager.register_analyzer(TiterAnalyzer)
    # except ImportError:
    #     pass


# Run auto-registration on import
_auto_register_analyzers()
