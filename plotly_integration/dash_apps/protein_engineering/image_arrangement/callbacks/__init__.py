"""
Callback Registration
Registers all callbacks for the image arrangement app
"""

from . import table_management
from . import image_generation
from . import comparison_mode
from . import export_layout


def register_all_callbacks(app):
    """
    Register all callbacks for the application

    Args:
        app: The DjangoDash app instance
    """
    table_management.register_callbacks(app)
    image_generation.register_callbacks(app)
    comparison_mode.register_callbacks(app)
    export_layout.register_callbacks(app)
