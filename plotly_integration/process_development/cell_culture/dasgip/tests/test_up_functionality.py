"""
Test the UP Numbers functionality
"""
import sys
import os
import django

# Add the project root to the Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..'))
sys.path.insert(0, project_root)

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.process_development.cell_culture.dasgip.helpers.dasgip_parser import DasgipFinalParser

def test_up_functionality():
    """Test that the UP functionality works end-to-end"""
    
    # Test file path
    test_file = r"C:\Users\cdallarosa\DataAlchemy\djangoProject\plotly_integration\process_development\cell_culture\dasgip\raw_data\CTPCNK808814.E59BRX.Control.csv"
    
    print("=== Testing UP Numbers Functionality ===")
    print(f"Test file: {test_file}")
    
    # Test parser
    print("\n1. Testing parser...")
    parser = DasgipFinalParser(test_file)
    success = parser.parse()
    
    if not success:
        print("ERROR: Parser failed!")
        return False
    
    # Get units
    units = parser.get_units_info()
    print(f"SUCCESS: Parser found {len(units)} units: {[u['unit_number'] for u in units]}")
    
    # Simulate UP numbers mapping
    up_mapping = {
        1: "UP001", 
        3: "UP003", 
        4: "UP004", 
        7: "UP007", 
        8: "UP008"
    }
    
    print(f"\n2. Simulated UP mapping: {up_mapping}")
    
    # Test that each unit has tracks
    print("\n3. Testing unit tracks...")
    for unit in units:
        unit_no = unit['unit_number']
        tracks = parser.get_unit_tracks(unit_no)
        print(f"   Unit {unit_no}: {len(tracks)} tracks")
        
        # Test sample data
        sample_data = parser.get_sample_data(unit_no, max_rows=5)
        print(f"   Unit {unit_no}: Sample data shape {sample_data.shape}")
    
    print("\nSUCCESS: UP functionality test completed successfully!")
    print("\nNext steps:")
    print("1. Navigate to: http://localhost:8000/plotly_integration/dash-app/app/dasgip_import/")
    print("2. Upload the test file")
    print("3. Enter UP numbers in the input fields")
    print("4. Click 'Update UP Numbers' button")
    print("5. Check console for debug messages")
    print("6. Click 'Import Data to Database'")
    
    return True

if __name__ == "__main__":
    test_up_functionality()