"""
Callback Registration
Registers all callbacks for the image arrangement app
"""

# Handle both direct execution and module import
try:
    from . import table_management
    from . import image_generation
    from . import export_layout
    from . import set_management
except ImportError:
    import table_management
    import image_generation
    import export_layout
    import set_management


def register_all_callbacks(app):
    """
    Register all callbacks for the application

    Args:
        app: The DjangoDash app instance
    """
    table_management.register_callbacks(app)
    image_generation.register_callbacks(app)
    # comparison_mode.register_callbacks(app)  # Old comparison mode disabled
    export_layout.register_callbacks(app)
    set_management.register_callbacks(app)
