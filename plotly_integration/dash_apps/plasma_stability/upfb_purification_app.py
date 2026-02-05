"""
UPFB Purification Tracking Dashboard

This Dash application provides a comprehensive view of UPFB purification tracking,
showing the progression from UPFB vessels through Protein A and PSEC purification
steps to final PD samples with SEC analytical results.

Features:
- Display all UPFB records with their associated purification steps
- Automatically lookup and display ProA DN# and date
- Automatically lookup and display PSEC DN# and date
- Show output PD# with concentration and SEC metrics (%HMW, %MP, %LMW)
- Real-time data refresh capability
- Color-coded indicators for missing data
- Summary statistics cards

Author: Data Alchemy Team
Date: 2024
"""

from django_plotly_dash import DjangoDash
import dash_bootstrap_components as dbc

from .layout.upfb_layout import create_layout
from .callbacks.table_callbacks import register_callbacks


# Create the Dash app with Bootstrap theme and icons
app = DjangoDash(
    name="PlasmaStabilityDashboardApp",
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,
        dbc.icons.BOOTSTRAP,
    ],
    suppress_callback_exceptions=True,
    add_bootstrap_links=True,
)

# Set the app title
app.title = "UPFB Purification Tracking"

# Set the layout
app.layout = create_layout()

# Register all callbacks
register_callbacks(app)


# Export the app for URL registration
def get_app():
    """
    Get the Dash app instance.

    Returns:
        DjangoDash app instance
    """
    return app
