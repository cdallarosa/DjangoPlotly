"""
Image Arrangement App
A Dash application for arranging and comparing molecular images with grouping and annotation capabilities.
"""

from dash import Dash
import dash_bootstrap_components as dbc

# Initialize the Dash app
app = Dash(
    __name__,
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,
        dbc.icons.BOOTSTRAP,
        dbc.icons.FONT_AWESOME
    ],
    suppress_callback_exceptions=True
)

# Set the title
app.title = "Image Arrangement Tool"

# Layout and callbacks will be imported and registered
# Use absolute imports to allow running app.py directly
try:
    # Try relative imports first (when imported as module)
    from .layout import create_layout
    from .callbacks import register_all_callbacks
except ImportError:
    # Fall back to absolute imports (when run directly)
    from layout import create_layout
    from callbacks import register_all_callbacks

app.layout = create_layout()
register_all_callbacks(app)

# This is needed for the callbacks to work
server = app.server

if __name__ == '__main__':
    app.run(debug=True, port=8050)
