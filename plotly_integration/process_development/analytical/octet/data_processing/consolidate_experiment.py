"""
Octet Experiment Consolidator - Phase 2

Consolidates all experiment data into a single Excel file:
- Parses ExpMethod.fmf for metadata
- Processes all .frd files
- Creates comprehensive Excel workbook with:
  1. Experiment Metadata
  2. Results Table
  3. Time Series Data
  4. Step Summary
  5. Method Information

This single file can then be imported to database as a complete set.
"""

import xml.etree.ElementTree as ET
import pandas as pd
import numpy as np
import base64
from pathlib import Path
import os
from datetime import datetime


def detect_group_from_path(folder_path):
    """
    Detect group from folder path
    Returns: 'PD', 'PE', 'CLD', 'IO', or None
    """
    path_str = str(folder_path).lower().replace('\\', '/')

    if 'process development' in path_str or '/pd/' in path_str or '\\pd\\' in str(folder_path).lower():
        return 'PD'
    elif 'protein engineering' in path_str or '/pe/' in path_str or '\\pe\\' in str(folder_path).lower():
        return 'PE'
    elif 'cell science' in path_str or '/cld/' in path_str or '\\cld\\' in str(folder_path).lower():
        return 'CLD'
    elif '/io/' in path_str or '\\io\\' in str(folder_path).lower():
        return 'IO'

    return None


def detect_assay_type_from_path(folder_path):
    """
    Detect assay type from folder path
    Returns: 'Asymmetric', 'Binding Kinetics', 'HCP', 'Octet Titer', or None
    """
    path_str = str(folder_path).lower().replace('\\', '/')

    if '/asymmetric' in path_str or '\\asymmetric' in str(folder_path).lower():
        return 'Asymmetric'
    elif '/binding kinetics' in path_str or '\\binding kinetics' in str(folder_path).lower():
        return 'Binding Kinetics'
    elif '/hcp' in path_str or '\\hcp' in str(folder_path).lower():
        return 'HCP'
    elif '/octet titer' in path_str or '\\octet titer' in str(folder_path).lower():
        return 'Octet Titer'

    return None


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


def parse_expmethod(expmethod_path):
    """
    Parse ExpMethod.fmf file to extract complete experimental metadata

    Returns:
        dict: Comprehensive experiment metadata including:
            - Experiment info (type, name, date, etc.)
            - Sensor plate layout
            - Sample plate layout
            - Step sequence
    """
    try:
        tree = ET.parse(expmethod_path)
        root = tree.getroot()

        # Extract experiment info
        exp_info_elem = root.find('ExperimentInfo')

        exp_metadata = {
            # Core identifiers
            'experiment_type': exp_info_elem.findtext('ExperimentType'),
            'experiment_subtype': exp_info_elem.findtext('ExpSubType'),
            'experiment_name': exp_info_elem.findtext('ExpName'),
            'description': exp_info_elem.findtext('ExpDescription', '').replace('&#13;', '\n'),
            'run_id': exp_info_elem.findtext('RunID'),

            # Timing
            'experiment_datetime': exp_info_elem.findtext('ExpDateTime'),
            'start_datetime': None,  # Will be filled from FRD files

            # Instrument
            'temperature': float(exp_info_elem.findtext('ExpTemperature', 0)),
            'machine_name': exp_info_elem.findtext('MachineName'),
            'user_name': exp_info_elem.findtext('UserName'),

            # Method
            'method_template': exp_info_elem.findtext('MethodTemplate'),
            'cycle_time_ms': int(exp_info_elem.findtext('CycleTimeMS', 200)),
            'flow_rate_units': exp_info_elem.findtext('FlowRateUnits', 'RPM'),
            'concentration_units': exp_info_elem.findtext('ConcUnits', 'µg/ml'),
            'molar_conc_units': exp_info_elem.findtext('MolarConcUnits', 'nM'),
        }

        # Parse sensor plate layout
        sensor_plate_data = root.find('SensorPlateData')
        sensor_layout = []

        for sensor in sensor_plate_data.findall('SensorData'):
            sensor_layout.append({
                'sensor_location': sensor.findtext('SensorLoc'),
                'sensor_state': int(sensor.findtext('SensorState', 0)),
                'sensor_type': sensor.findtext('SensorType', ''),
                'sensor_lot': sensor.findtext('SensorLot', ''),
                'sensor_info': sensor.findtext('SensorInfo', ''),
            })

        # Parse sample plate layout
        sample_plate_data = root.find('SamplePlateData')
        sample_layout = []

        for sample in sample_plate_data.findall('SampleData'):
            sample_layout.append({
                'sample_location': sample.findtext('SampleLoc'),
                'sample_type': sample.findtext('SampleType'),
                'sample_state': int(sample.findtext('SampleState', 0)),
                'sample_id': sample.findtext('SampleID', ''),
                'sample_group': sample.findtext('SampleGroup', ''),
                'sample_conc': float(sample.findtext('SampleConc', -1)),
                'sample_info': sample.findtext('SampleInfo', ''),
            })

        # Parse step sequence
        step_data_table = root.find('StepDataTable')
        step_sequence = []

        if step_data_table is not None:
            for step in step_data_table.findall('StepData'):
                step_sequence.append({
                    'step_name': step.findtext('DataName'),
                    'assay_time': float(step.findtext('AssayTime', 0)),
                    'flow_rate': int(step.findtext('FlowRate', 0)),
                    'step_type': int(step.findtext('StepType', 0)),
                })

        return {
            'metadata': exp_metadata,
            'sensor_layout': pd.DataFrame(sensor_layout),
            'sample_layout': pd.DataFrame(sample_layout),
            'step_sequence': pd.DataFrame(step_sequence)
        }

    except Exception as e:
        print(f"Error parsing ExpMethod: {e}")
        return None


def parse_manifest(manifest_path):
    """Parse manifest file to get list of FRD files"""
    try:
        tree = ET.parse(manifest_path)
        root = tree.getroot()

        frd_files = [elem.text for elem in root.findall('DataFile')]
        run_id = root.findtext('RunID')

        return {
            'run_id': run_id,
            'frd_files': frd_files
        }
    except Exception as e:
        print(f"Error parsing Manifest: {e}")
        return None


def find_key_steps(steps):
    """Find the key experimental steps"""
    key_steps = {
        'baseline': None,
        'loading': None,
        'association': None,
        'dissociation': None,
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

        # Dissociation step
        if step_type == 'DISSOC' or 'dissociation' in step_name.lower():
            key_steps['dissociation'] = i

    return key_steps


def parse_frd_complete(frd_path):
    """
    Parse FRD file and return complete data structure
    """
    try:
        tree = ET.parse(frd_path)
        root = tree.getroot()

        # Get experiment info
        exp_info = root.find('ExperimentInfo')

        experiment_info = {
            'sensor_location': exp_info.findtext('SensorName'),
            'sensor_type': exp_info.findtext('SensorType'),
            'plate_name': exp_info.findtext('PlateName'),
            'start_datetime': exp_info.findtext('StartDateTime'),
            'instrument_type': exp_info.findtext('InstrumentType'),
            'instrument_serial': exp_info.findtext('InstrumentSerial'),
            'user_name': exp_info.findtext('UserName'),
            'temperature': exp_info.findtext('Temperature'),
        }

        # Get all steps
        steps = root.findall('.//KineticsData/Step')

        # Find key steps
        key_steps_idx = find_key_steps(steps)

        # Parse all steps
        all_steps = []
        all_time_series = []

        for step_idx, step in enumerate(steps):
            common_data = step.find('CommonData')

            step_info = {
                'sensor_location': experiment_info['sensor_location'],
                'step_number': step_idx + 1,
                'step_name': step.findtext('StepName'),
                'step_type': step.findtext('StepType'),
                'step_status': step.findtext('StepStatus'),
                'sample_location': common_data.findtext('SampleLocation'),
                'sample_id': common_data.findtext('SampleID'),
                'sample_group': common_data.findtext('SampleGroup'),
                'sample_row': common_data.findtext('SampleRow'),
                'well_type': common_data.findtext('WellType'),
                'concentration': common_data.findtext('Concentration'),
                'concentration_units': common_data.findtext('ConcentrationUnits'),
                'temperature': common_data.findtext('Temperature'),
                'start_time': common_data.findtext('StartTime'),
                'assay_time': common_data.findtext('AssayTime'),
                'actual_time': step.findtext('ActualTime'),
                'flow_rate': step.findtext('FlowRate'),
            }

            # Extract time series data
            assay_x_data = step.find('AssayXData')
            assay_y_data = step.find('AssayYData')

            if assay_x_data is not None and assay_x_data.text:
                x_data = decode_base64_array(assay_x_data.text)
                y_data = decode_base64_array(assay_y_data.text) if assay_y_data is not None and assay_y_data.text else None

                if x_data is not None and y_data is not None:
                    step_info['data_points'] = len(x_data)
                    step_info['mean_response'] = np.mean(y_data) if len(y_data) > 0 else None
                    step_info['final_response'] = np.mean(y_data[-50:]) if len(y_data) >= 50 else np.mean(y_data) if len(y_data) > 0 else None

                    # Store time series
                    for i in range(min(len(x_data), len(y_data))):
                        all_time_series.append({
                            'sensor_location': experiment_info['sensor_location'],
                            'step_number': step_idx + 1,
                            'step_name': step_info['step_name'],
                            'sample_id': step_info['sample_id'],
                            'time': x_data[i],
                            'response': y_data[i]
                        })

            all_steps.append(step_info)

        # Calculate response from association step
        response = None
        association_step = None
        loading_step = None
        baseline_step = None

        if key_steps_idx['association'] is not None:
            association_step = steps[key_steps_idx['association']]
            assay_y_data = association_step.find('AssayYData')
            if assay_y_data is not None and assay_y_data.text:
                y_data = decode_base64_array(assay_y_data.text)
                if y_data is not None and len(y_data) >= 50:
                    response = np.mean(y_data[-50:])  # Average last 10 seconds

        # Get loading and baseline info
        if key_steps_idx['loading'] is not None:
            loading_step = steps[key_steps_idx['loading']]

        if key_steps_idx['baseline_before_association'] is not None:
            baseline_step = steps[key_steps_idx['baseline_before_association']]

        # Build result row
        result_row = {
            'sensor_location': experiment_info['sensor_location'],
            'sensor_type': experiment_info['sensor_type'],
            'sample_id': association_step.find('CommonData').findtext('SampleID') if association_step is not None else '',
            'loading_sample_id': loading_step.find('CommonData').findtext('SampleID') if loading_step is not None else '',
            'baseline_location': baseline_step.find('CommonData').findtext('SampleRow') + baseline_step.find('CommonData').findtext('SampleLocation') if baseline_step is not None else '',
            'loading_location': loading_step.find('CommonData').findtext('SampleRow') + loading_step.find('CommonData').findtext('SampleLocation') if loading_step is not None else '',
            'association_location': association_step.find('CommonData').findtext('SampleRow') + association_step.find('CommonData').findtext('SampleLocation') if association_step is not None else '',
            'response': response,
            'concentration': association_step.find('CommonData').findtext('Concentration') if association_step is not None else None,
            'concentration_units': association_step.find('CommonData').findtext('ConcentrationUnits') if association_step is not None else '',
        }

        return {
            'experiment_info': experiment_info,
            'result_row': result_row,
            'steps': all_steps,
            'time_series': all_time_series
        }

    except Exception as e:
        print(f"Error parsing FRD file {frd_path}: {e}")
        import traceback
        traceback.print_exc()
        return None


def consolidate_experiment_folder(folder_path, output_path=None):
    """
    MAIN FUNCTION: Consolidate entire experiment into single Excel file

    This creates a comprehensive Excel workbook with all data needed for database import:
    - Sheet 1: Experiment Metadata
    - Sheet 2: Results Table
    - Sheet 3: Time Series Data
    - Sheet 4: Step Summary
    - Sheet 5: Method Information (from ExpMethod)

    Args:
        folder_path: Path to experiment folder
        output_path: Output Excel path (optional)

    Returns:
        Path to consolidated Excel file
    """
    folder = Path(folder_path)

    print(f"\n{'='*60}")
    print(f"CONSOLIDATING EXPERIMENT: {folder.name}")
    print(f"{'='*60}\n")

    # Find required files
    expmethod_files = list(folder.glob('*_ExpMethod.fmf'))
    manifest_files = list(folder.glob('*_Manifest.fmx'))

    if not expmethod_files:
        print("ERROR: No ExpMethod.fmf file found!")
        return None

    # Parse ExpMethod for metadata
    print("1. Parsing ExpMethod.fmf...")
    expmethod_data = parse_expmethod(expmethod_files[0])

    if not expmethod_data:
        print("ERROR: Failed to parse ExpMethod!")
        return None

    exp_metadata = expmethod_data['metadata']

    # Detect group and assay type from folder path
    detected_group = detect_group_from_path(folder)
    detected_assay_type = detect_assay_type_from_path(folder)

    # Add organizational fields to metadata
    exp_metadata['group'] = detected_group if detected_group else 'Unknown'
    exp_metadata['assay_type'] = detected_assay_type if detected_assay_type else exp_metadata.get('experiment_type', 'Unknown')
    exp_metadata['source_folder'] = str(folder.absolute())

    print(f"   [OK] Experiment Type: {exp_metadata['experiment_type']} ({exp_metadata['experiment_subtype']})")
    print(f"   [OK] Name: {exp_metadata['experiment_name']}")
    print(f"   [OK] Detected Group: {exp_metadata['group']}")
    print(f"   [OK] Detected Assay Type: {exp_metadata['assay_type']}")

    # Parse Manifest for FRD file list
    frd_files = []
    if manifest_files:
        print("\n2. Parsing Manifest.fmx...")
        manifest_data = parse_manifest(manifest_files[0])
        if manifest_data:
            frd_files = [folder / f for f in manifest_data['frd_files']]
            print(f"   [OK] Found {len(frd_files)} FRD files listed in manifest")

    # If no manifest, scan for FRD files
    if not frd_files:
        print("\n2. Scanning for FRD files...")
        frd_files = sorted(list(folder.glob('*.frd')))
        print(f"   [OK] Found {len(frd_files)} FRD files")

    if not frd_files:
        print("ERROR: No FRD files found!")
        return None

    # Process all FRD files
    print(f"\n3. Processing {len(frd_files)} FRD files...")

    all_results = []
    all_steps = []
    all_time_series = []

    for i, frd_file in enumerate(frd_files):
        print(f"   [{i+1}/{len(frd_files)}] {frd_file.name}...", end='')

        frd_data = parse_frd_complete(frd_file)

        if frd_data:
            # Update metadata with actual start datetime from first file
            if i == 0 and frd_data['experiment_info']['start_datetime']:
                exp_metadata['start_datetime'] = frd_data['experiment_info']['start_datetime']
                exp_metadata['instrument_serial'] = frd_data['experiment_info']['instrument_serial']
                exp_metadata['instrument_type'] = frd_data['experiment_info']['instrument_type']

            all_results.append(frd_data['result_row'])
            all_steps.extend(frd_data['steps'])
            all_time_series.extend(frd_data['time_series'])
            print(" [OK]")
        else:
            print(" [FAIL]")

    # Create DataFrames
    print("\n4. Creating consolidated DataFrames...")

    # Metadata sheet
    metadata_df = pd.DataFrame([exp_metadata])

    # Results table
    results_df = pd.DataFrame(all_results)
    results_df['selected'] = 'x'
    results_df['include'] = 'x'
    results_df['cycle'] = 1
    results_df = results_df[[
        'selected', 'include', 'sensor_location', 'sensor_type',
        'sample_id', 'loading_sample_id',
        'baseline_location', 'loading_location', 'association_location',
        'cycle', 'concentration', 'concentration_units', 'response'
    ]]

    # Steps summary
    steps_df = pd.DataFrame(all_steps)

    # Time series data
    time_series_df = pd.DataFrame(all_time_series)

    print(f"   [OK] Metadata: 1 row")
    print(f"   [OK] Results: {len(results_df)} sensors")
    print(f"   [OK] Steps: {len(steps_df)} step records")
    print(f"   [OK] Time Series: {len(time_series_df)} data points")

    # Determine output path
    if output_path is None:
        output_path = folder / f"{folder.name}_CONSOLIDATED.xlsx"

    # Write to Excel
    print(f"\n5. Writing consolidated file...")
    print(f"   {output_path}")

    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # Sheet 1: Experiment Metadata
        metadata_df.to_excel(writer, sheet_name='Experiment Metadata', index=False)

        # Sheet 2: Results Table
        results_df.to_excel(writer, sheet_name='Results Table', index=False)

        # Sheet 3: Time Series Data
        time_series_df.to_excel(writer, sheet_name='Time Series Data', index=False)

        # Sheet 4: Step Summary
        steps_df.to_excel(writer, sheet_name='Step Summary', index=False)

        # Sheet 5: Sensor Layout (from ExpMethod)
        expmethod_data['sensor_layout'].to_excel(writer, sheet_name='Sensor Layout', index=False)

        # Sheet 6: Sample Layout (from ExpMethod)
        expmethod_data['sample_layout'].to_excel(writer, sheet_name='Sample Layout', index=False)

        # Sheet 7: Step Sequence (from ExpMethod)
        expmethod_data['step_sequence'].to_excel(writer, sheet_name='Step Sequence', index=False)

    print(f"\n{'='*60}")
    print(f"[SUCCESS] CONSOLIDATION COMPLETE")
    print(f"{'='*60}")
    print(f"\nOutput file: {output_path}")
    print(f"Total sensors: {len(results_df)}")
    print(f"Total data points: {len(time_series_df):,}")
    print(f"\nThis file is ready for database import!\n")

    return output_path


if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python consolidate_experiment.py <experiment_folder>")
        print("\nExample:")
        print("  python consolidate_experiment.py 'data/20250917 PE P5216 - 5377 plate 2 kappa 50 ugl'")
        sys.exit(1)

    folder_path = sys.argv[1]
    consolidate_experiment_folder(folder_path)
