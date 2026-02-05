"""
Callbacks module initialization - registers all callbacks for the dashboard.
"""
from .modal_callbacks import register_modal_callbacks
from .comparison_callbacks import register_comparison_callbacks
from .table_callbacks import register_table_callbacks
from .chart_callbacks import register_chart_callbacks


def register_all_callbacks(app):
    """
    Register all callbacks for the application.

    Args:
        app: Dash application instance
    """
    register_modal_callbacks(app)
    register_comparison_callbacks(app)
    register_table_callbacks(app)
    register_chart_callbacks(app)
