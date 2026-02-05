"""
Callbacks for Plasma Stability SEC Analysis App
"""

from .template_upload import register_upload_callbacks
from .settings import register_settings_callbacks
from .analysis import register_analysis_callbacks
from .export import register_export_callbacks
from .sample_id_lookup import register_callbacks as register_sample_lookup_callbacks
from .summary_tables import register_callbacks as register_summary_tables_callbacks

__all__ = [
    'register_upload_callbacks',
    'register_settings_callbacks',
    'register_analysis_callbacks',
    'register_export_callbacks',
    'register_sample_lookup_callbacks',
    'register_summary_tables_callbacks',
]
