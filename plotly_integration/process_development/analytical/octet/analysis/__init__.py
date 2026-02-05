"""
Octet Analysis Engine

Modular analysis system for different Octet assay types.

Available Analyzers:
- AsymmetricAnalyzer: ProA/Kappa quantification for asymmetric molecules
- OneToOneBindingAnalyzer: 1:1 binding kinetics
- SteadyStateAnalyzer: Steady-state kinetic analysis
- TiterAnalyzer: Titer quantification using standard curves

Usage:
    from .analysis_manager import AnalysisManager
    from .template_manager import AnalysisTemplateManager

    # Create analyzer
    analyzer = AnalysisManager.create_analyzer(
        analysis_type='ASYMMETRIC',
        experiment=experiment_instance,
        sensors=sensor_list,
        template=template_instance  # optional
    )

    # Run analysis
    results = analyzer.analyze()

    # Get results
    df = analyzer.get_results_table()
    figures = analyzer.get_plot_figures()

    # Save/load templates
    template = AnalysisTemplateManager.save_template(
        template_name='My Config',
        analysis_type='ASYMMETRIC',
        parameters={'proa_start': 420, ...}
    )
"""

from .base_analyzer import BaseOctetAnalyzer
from .analysis_manager import AnalysisManager
from .template_manager import AnalysisTemplateManager

__all__ = [
    'BaseOctetAnalyzer',
    'AnalysisManager',
    'AnalysisTemplateManager'
]
