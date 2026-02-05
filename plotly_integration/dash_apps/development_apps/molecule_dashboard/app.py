"""
Main application file for the Molecule Stability Dashboard

This version uses:
- DjangoDash for Django integration
- Real project data from Excel file
- Network-based image URLs (no local image storage needed)
- Modular code structure
- Better state management with dcc.Store
- Type hints throughout
"""
from django_plotly_dash import DjangoDash
import dash_bootstrap_components as dbc
from dash import Output, Input

from .config import APP_TITLE
from .data_generator import create_enhanced_molecule_data
from .layout import create_app_layout
from .callbacks_module import register_all_callbacks

# Initialize app with Bootstrap theme
app = DjangoDash(
    "MoleculeDashboardApp",
    external_stylesheets=[dbc.themes.FLATLY],
    suppress_callback_exceptions=True
)
app.title = APP_TITLE

# Load real project data from Excel (or use demo data for presentation)
print("=" * 70)
print("Initializing Molecule Dashboard App...")
print("=" * 70)

# For presentation: Force use of demo data with real molecule IDs that have images
USE_DEMO_DATA_FOR_PRESENTATION = True

if USE_DEMO_DATA_FOR_PRESENTATION:
    from .data_generator import _create_demo_data
    df = _create_demo_data(12)
    print("→ Using demo data with real molecule IDs for presentation")
else:
    df = create_enhanced_molecule_data()

print(f"[OK] Successfully loaded {len(df)} molecules")

if len(df) > 0:
    print(f"  - Molecule IDs: {', '.join(df['Molecule ID'].head(5).tolist())}")
    print(f"  - Date range: {df['Start Date'].min()} to {df['Start Date'].max()}")
else:
    print("  [WARNING] No molecules loaded!")

# Set the layout
app.layout = create_app_layout(df)

# Register all callbacks
register_all_callbacks(app)

# Add callback to initialize data store
@app.callback(
    Output('molecules-data-store', 'data'),
    [Input('molecules-data-store', 'id')]
)
def initialize_data_store(_):
    """Initialize the molecules data store."""
    return df.to_dict('records')

print("=" * 70)
print("[OK] Molecule Dashboard App initialized successfully")
print(f"  Access via: #!/dev-apps/molecule-dashboard")
print("=" * 70)
