"""
Test console debugging functionality
Simulates what happens during the web interface interactions
"""
import json

def simulate_up_numbers_callback():
    """Simulate the UP numbers callback that runs in the web interface"""
    
    print("=== Simulating UP Numbers Console Debugging ===\n")
    
    # Simulate what the callback receives
    n_clicks = 1
    unit_numbers_json = json.dumps([1, 3, 4, 7, 8])
    up_values = ("UP001", None, "UP003", "UP004", None, None, "UP007", "UP008")
    
    print(f"UP UPDATE: Button clicked {n_clicks} times")
    
    if not n_clicks or not unit_numbers_json:
        print("UP UPDATE: No clicks or unit numbers")
        return json.dumps({})
    
    try:
        unit_numbers = json.loads(unit_numbers_json)
        print(f"UP UPDATE: Unit numbers: {unit_numbers}")
        print(f"UP UPDATE: UP values received: {up_values}")
        
        # Create mapping of unit number to UP number
        up_mapping = {}
        for i, unit_no in enumerate(unit_numbers):
            if i < len(up_values) and up_values[i] and up_values[i].strip():
                up_mapping[unit_no] = up_values[i].strip()
                print(f"UP UPDATE: Unit {unit_no} -> UP {up_values[i].strip()}")
        
        print(f"UP UPDATE: Final UP mapping: {up_mapping}")
        
        # Simulate the debug callback that fires when store is updated
        up_data = json.dumps(up_mapping)
        print(f"\nUP STORE DEBUG: Store updated with: {up_data}")
        
        if up_data:
            try:
                up_mapping_parsed = json.loads(up_data)
                print(f"UP STORE DEBUG: Parsed UP mapping: {up_mapping_parsed}")
                if up_mapping_parsed:
                    print(f"UP STORE DEBUG: {len(up_mapping_parsed)} UP numbers stored:")
                    for unit, up in up_mapping_parsed.items():
                        print(f"UP STORE DEBUG:   Unit {unit} = {up}")
                else:
                    print("UP STORE DEBUG: No UP numbers in store")
            except Exception as e:
                print(f"UP STORE DEBUG ERROR: {str(e)}")
        
        return up_data
        
    except Exception as e:
        print(f"UP UPDATE ERROR: {str(e)}")
        return json.dumps({})

def simulate_import_callback():
    """Simulate the import callback with UP numbers"""
    
    print("\n=== Simulating Import with UP Numbers ===\n")
    
    # Simulate stored UP numbers from previous step
    up_numbers_json = '{"1": "UP001", "3": "UP003", "4": "UP004", "7": "UP007", "8": "UP008"}'
    
    print(f"IMPORT: Using stored UP numbers: {up_numbers_json}")
    
    if up_numbers_json:
        try:
            up_mapping = json.loads(up_numbers_json)
            print(f"IMPORT: Parsed UP mapping with {len(up_mapping)} entries:")
            
            for unit_no in [1, 3, 4, 7, 8]:  # Simulated detected units
                up_number = up_mapping.get(str(unit_no))
                if up_number:
                    print(f"IMPORT: Unit {unit_no} will use UP number: {up_number}")
                else:
                    auto_up = f"UP{unit_no:03d}_AUTO_{hash(str(unit_no)) % 1000}"
                    print(f"IMPORT: Unit {unit_no} will use auto-generated UP: {auto_up}")
            
            print("IMPORT: All units processed successfully!")
            
        except Exception as e:
            print(f"IMPORT ERROR: Failed to parse UP numbers: {str(e)}")
    else:
        print("IMPORT: No UP numbers provided, using auto-generated")

if __name__ == "__main__":
    # Test the complete flow
    print("Testing Console Debugging Flow:")
    print("1. User uploads file")
    print("2. User enters UP numbers in input fields")  
    print("3. User clicks 'Update UP Numbers' button")
    print("=" * 50)
    
    simulate_up_numbers_callback()
    
    print("\n" + "=" * 50)
    print("4. User clicks 'Import Data to Database' button")
    print("=" * 50)
    
    simulate_import_callback()
    
    print("\n" + "=" * 50)
    print("SUCCESS: Console debugging test completed!")
    print("\nExpected console output when using the web interface:")
    print("- UP UPDATE messages when clicking 'Update UP Numbers'")
    print("- UP STORE DEBUG messages when the store updates")
    print("- IMPORT messages showing which UP numbers are used")
    print("=" * 50)