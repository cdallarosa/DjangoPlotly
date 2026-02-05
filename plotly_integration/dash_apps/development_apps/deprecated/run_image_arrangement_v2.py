"""
Run Script for Image Arrangement V2
This script adds the necessary paths and runs the v2 application
"""

import sys
from pathlib import Path

# Add the project root to Python path so imports work correctly
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Now import and run the app
from plotly_integration.dash_apps.development_apps.deprecated.image_arrangement_v2 import app

if __name__ == '__main__':
    print("="*60)
    print("  Molecular Image Arrangement Tool V2")
    print("="*60)
    print("\nStarting the Dash application...")
    print("Once running, open your browser and go to:")
    print("  -> http://127.0.0.1:8050")
    print("\nPress Ctrl+C to stop the server")
    print("="*60)
    print()

    app.app.run(debug=True, port=8060)
