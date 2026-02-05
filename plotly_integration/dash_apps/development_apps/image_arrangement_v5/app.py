"""
Image Arrangement App
A Dash application for arranging and comparing molecular images with grouping and annotation capabilities.
"""

from django_plotly_dash import DjangoDash
import dash_bootstrap_components as dbc

# Initialize the Dash app
app = DjangoDash(
    "ImageArrangementV5App",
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
from .layout import create_layout
from .callbacks import register_all_callbacks

app.layout = create_layout()
register_all_callbacks(app)
