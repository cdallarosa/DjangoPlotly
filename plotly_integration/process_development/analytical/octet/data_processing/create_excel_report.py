"""
Recreate Octet ExcelReport.xls Results table from .frd files
This processes all .frd files and calculates binding responses
"""
import xml.etree.ElementTree as ET
import pandas as pd
import numpy as np
import base64
from pathlib import Path
import os


def decode_base64_array(base64_string):
    """Decode base64 encoded binary data to numpy array (float32)"""
    try:
        base64_string = base64_string.strip().replace('\n', '').replace('\r', '')
        decoded_bytes = base64.b64decode(base64_string)
        float_array = np.frombuffer(decoded_bytes, dtype=np.float32)
        return float_array
    except Exception as e:
        print(f"Error decoding base64 data: {e}")
        return None


def parse_manifest(manifest_path):
    """Parse manifest file to get list of FRD files and run info"""
    tree = ET.parse(manifest_path)
    root = tree.getroot()

    frd_files = [elem.text for elem in root.findall('DataFile')]
    run_id = root.findtext('RunID')

    return {
        'run_id': run_id,
        'frd_files': frd_files
    }


def calculate_response(y_data, step_name, step_type):
    """
    Calculate response value from time series data

    For association/loading steps: use max response
    For baseline steps: use average of last few points
    """
    if y_data is None or len(y_data) == 0:
        return None

    # For most steps, response is the average of last 5 seconds
    # This represents the steady-state binding
    response = np.mean(y_data[-25:])  # Last 25 points (~5 seconds at 0.2s intervals)

    return response


def find_key_steps(steps):
    """
    Find the key experimental steps:
    - Baseline before loading
    - Loading step (antibody capture)
    - Association step (antigen binding)

    Returns dict with step indices
    """
    key_steps = {
        'baseline': None,
        'loading': None,
        'association': None,
        'baseline_before_association': None
    }

    for i, step in enumerate(steps):
        step_name = step.findtext('StepName', '')
        step_type = step.findtext('StepType', '')
        common = step.find('CommonData')
        well_type = common.findtext('WellType', '')

        # Baseline (first one)
        if step_type == 'BASELINE' and key_steps['baseline'] is None:
            key_steps['baseline'] = i

        # Loading step (antibody)
        if step_type == 'LOADING' or well_type == 'KLOAD':
            key_steps['loading'] = i

        # Baseline before association
        if step_type == 'BASELINE' and key_steps['loading'] is not None and key_steps['association'] is None:
            key_steps['baseline_before_association'] = i

        # Association step (antigen binding)
        if step_type == 'ASSOC' or well_type in ['KSAMPLE', 'SAMPLE']:
            key_steps['association'] = i

    return key_steps


def parse_frd_for_results(frd_path):
    """
    Parse a single FRD file and extract result table information
    """
    try:
        tree = ET.parse(frd_path)
        root = tree.getroot()

        # Get experiment info
        exp_info = root.find('ExperimentInfo')
        sensor_location = exp_info.findtext('SensorName')
        sensor_type = exp_info.findtext('SensorType')
        plate_name = exp_info.findtext('PlateName')

        # Get all steps
        steps = root.findall('.//KineticsData/Step')

        # Find key steps
        key_steps = find_key_steps(steps)

        # Use association step for response calculation
        if key_steps['association'] is not None:
            assoc_step = steps[key_steps['association']]
            loading_step = steps[key_steps['loading']] if key_steps['loading'] is not None else None
            baseline_step = steps[key_steps['baseline_before_association']] if key_steps['baseline_before_association'] is not None else None
        else:
            # Fallback: use first step
            assoc_step = steps[0]
            loading_step = None
            baseline_step = None

        common_data = assoc_step.find('CommonData')

        # Get loading step info if available
        loading_sample_id = None
        loading_location = None
        if loading_step is not None:
            loading_common = loading_step.find('CommonData')
            loading_sample_id = loading_common.findtext('SampleID')
            loading_location = loading_common.findtext('SampleRow') + loading_common.findtext('SampleLocation')

        # Get baseline location if available
        baseline_location = None
        if baseline_step is not None:
            baseline_common = baseline_step.find('CommonData')
            baseline_location = baseline_common.findtext('SampleRow') + baseline_common.findtext('SampleLocation')

        # Extract Y data and calculate response
        assay_y_data = assoc_step.find('AssayYData')
        response = None

        if assay_y_data is not None and assay_y_data.text:
            y_data = decode_base64_array(assay_y_data.text)
            if y_data is not None:
                # Response is typically the steady-state binding value
                response = np.mean(y_data[-50:])  # Average of last 10 seconds

        # Get association location
        assoc_location = common_data.findtext('SampleRow') + common_data.findtext('SampleLocation')

        # Build result row
        result = {
            'Selected': 'x',
            'Include': 'x',
            'Index': None,  # Will be set later
            'Color': None,  # Can generate random colors
            'Sensor Location': sensor_location,
            'Sensor Type': sensor_type,
            'Sensor Info': None,
            'Replicate Group': None,
            'Baseline Loc.': baseline_location,
            'Assoc. (Sample) Loc.': assoc_location,
            'Sample ID': common_data.findtext('SampleID'),
            'Loading Well Location': loading_location,
            'Loading Sample ID': loading_sample_id,
            'Cycle': 1,
            'Conc. (nM)': None,  # Concentration in nM (would need from method file)
            'Response': response,
            'KD (M)': None,  # Kinetic analysis - would need curve fitting
            'RMax': None,
            'kobs(1/s)': None,
            'kobs Error': None,
            'Req': None,
            'Req Error': None,
            'Assoc X^2': None,
            'Assoc R^2': None,
            'SSG KD': None,
            'SSG Rmax': None,
            'SSG R^2': None
        }

        return result

    except Exception as e:
        print(f"Error parsing {frd_path}: {e}")
        return None


def create_result_table_from_folder(folder_path, output_path=None):
    """
    Create a Results table Excel file from all FRD files in a folder
    """
    folder = Path(folder_path)

    # Find manifest file
    manifest_files = list(folder.glob('*_Manifest.fmx'))

    if manifest_files:
        manifest_data = parse_manifest(manifest_files[0])
        frd_files = [folder / f for f in manifest_data['frd_files']]
    else:
        # No manifest, just get all FRD files
        frd_files = sorted(list(folder.glob('*.frd')))

    if not frd_files:
        print(f"No FRD files found in {folder_path}")
        return None

    print(f"Processing {len(frd_files)} FRD files...")

    # Process each FRD file
    results = []
    for i, frd_file in enumerate(frd_files):
        print(f"  Processing {frd_file.name}...")
        result = parse_frd_for_results(frd_file)
        if result:
            result['Index'] = i
            # Generate a color (simple hash-based color)
            color_hash = hash(frd_file.stem) % 16777216  # 24-bit color
            result['Color'] = -color_hash if color_hash > 0 else color_hash
            results.append(result)

    # Create DataFrame
    df = pd.DataFrame(results)

    # Determine output path
    if output_path is None:
        output_path = folder / "Results_Table_Reconstructed.xlsx"

    # Export to Excel
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Result Table', index=False)

    print(f"\nSuccessfully created: {output_path}")
    print(f"Total sensors: {len(df)}")
    print(f"\nSample distribution:")
    print(df['Sample ID'].value_counts())

    return output_path


if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python create_excel_report.py <folder_path>")
        sys.exit(1)

    folder_path = sys.argv[1]
    create_result_table_from_folder(folder_path)
