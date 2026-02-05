"""
Parse Octet .frd (XML) files and extract kinetics data
"""
import xml.etree.ElementTree as ET
import pandas as pd
import base64
import numpy as np
import os
from pathlib import Path


def decode_base64_array(base64_string):
    """
    Decode base64 encoded binary data to numpy array
    The data appears to be float32 values
    """
    try:
        # Remove whitespace and newlines
        base64_string = base64_string.strip().replace('\n', '').replace('\r', '')

        # Decode base64 to bytes
        decoded_bytes = base64.b64decode(base64_string)

        # Convert bytes to numpy array of float32
        float_array = np.frombuffer(decoded_bytes, dtype=np.float32)

        return float_array
    except Exception as e:
        print(f"Error decoding base64 data: {e}")
        return None


def parse_frd_file(file_path):
    """
    Parse an Octet .frd XML file and extract experiment data

    Returns:
        dict: Dictionary containing experiment info and kinetics data
    """
    try:
        # Parse XML
        tree = ET.parse(file_path)
        root = tree.getroot()

        # Extract experiment info
        exp_info = root.find('ExperimentInfo')
        experiment_data = {
            'file_path': file_path,
            'experiment_name': exp_info.get('Name'),
            'description': exp_info.findtext('ExpDescription', '').strip(),
            'run_id': exp_info.findtext('RunID'),
            'experiment_type': exp_info.findtext('ExperimentType'),
            'start_datetime': exp_info.findtext('StartDateTime'),
            'machine_name': exp_info.findtext('MachineName'),
            'user_name': exp_info.findtext('UserName'),
            'plate_name': exp_info.findtext('PlateName'),
            'sensor_type': exp_info.findtext('SensorType'),
            'instrument_type': exp_info.findtext('InstrumentType'),
            'instrument_serial': exp_info.findtext('InstrumentSerial'),
        }

        # Extract kinetics data for each step
        kinetics_data = []
        steps = root.findall('.//KineticsData/Step')

        for step_idx, step in enumerate(steps):
            common_data = step.find('CommonData')

            step_info = {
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
            }

            # Extract X and Y data (time and response)
            # Note: AssayXData and AssayYData are under Step, not CommonData
            assay_x_data = step.find('AssayXData')
            assay_y_data = step.find('AssayYData')

            if assay_x_data is not None and assay_x_data.text:
                x_points = int(assay_x_data.get('Points', 0))
                step_info['x_data'] = decode_base64_array(assay_x_data.text)
                step_info['x_points'] = x_points

            if assay_y_data is not None and assay_y_data.text:
                y_points = int(assay_y_data.get('Points', 0))
                step_info['y_data'] = decode_base64_array(assay_y_data.text)
                step_info['y_points'] = y_points

            kinetics_data.append(step_info)

        return {
            'experiment_info': experiment_data,
            'kinetics_data': kinetics_data
        }

    except Exception as e:
        print(f"Error parsing FRD file: {e}")
        return None


def frd_to_dataframe(frd_data):
    """
    Convert parsed FRD data to pandas DataFrames

    Returns:
        tuple: (experiment_info_df, kinetics_summary_df, time_series_data)
    """
    if not frd_data:
        return None, None, None

    # Create experiment info DataFrame
    exp_info_df = pd.DataFrame([frd_data['experiment_info']])

    # Create kinetics summary DataFrame
    kinetics_summary = []
    time_series_data = []

    for step in frd_data['kinetics_data']:
        # Summary info
        summary = {
            'step_number': step['step_number'],
            'step_name': step['step_name'],
            'step_type': step['step_type'],
            'sample_id': step['sample_id'],
            'sample_location': step['sample_location'],
            'concentration': step['concentration'],
            'concentration_units': step['concentration_units'],
            'temperature': step['temperature'],
            'assay_time': step['assay_time'],
            'data_points': step.get('x_points', 0)
        }
        kinetics_summary.append(summary)

        # Time series data
        if 'x_data' in step and 'y_data' in step:
            x_data = step['x_data']
            y_data = step['y_data']

            if x_data is not None and y_data is not None:
                for i in range(min(len(x_data), len(y_data))):
                    time_series_data.append({
                        'step_number': step['step_number'],
                        'step_name': step['step_name'],
                        'sample_id': step['sample_id'],
                        'time': x_data[i],
                        'response': y_data[i]
                    })

    kinetics_summary_df = pd.DataFrame(kinetics_summary)
    time_series_df = pd.DataFrame(time_series_data)

    return exp_info_df, kinetics_summary_df, time_series_df


def export_frd_to_excel(frd_file_path, output_path=None):
    """
    Parse FRD file and export to Excel with multiple sheets

    Args:
        frd_file_path: Path to .frd file
        output_path: Output Excel file path (optional, defaults to same directory)
    """
    # Parse FRD file
    frd_data = parse_frd_file(frd_file_path)

    if not frd_data:
        print("Failed to parse FRD file")
        return None

    # Convert to DataFrames
    exp_info_df, kinetics_summary_df, time_series_df = frd_to_dataframe(frd_data)

    # Determine output path
    if output_path is None:
        base_path = Path(frd_file_path).parent
        base_name = Path(frd_file_path).stem
        output_path = base_path / f"{base_name}_parsed.xlsx"

    # Export to Excel
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        exp_info_df.to_excel(writer, sheet_name='Experiment Info', index=False)
        kinetics_summary_df.to_excel(writer, sheet_name='Kinetics Summary', index=False)
        time_series_df.to_excel(writer, sheet_name='Time Series Data', index=False)

    print(f"Successfully exported to: {output_path}")
    return output_path


def batch_export_frd_folder(folder_path, output_folder=None):
    """
    Batch export all .frd files in a folder

    Args:
        folder_path: Path to folder containing .frd files
        output_folder: Output folder (optional, defaults to input folder)
    """
    folder = Path(folder_path)

    if output_folder is None:
        output_folder = folder
    else:
        output_folder = Path(output_folder)
        output_folder.mkdir(parents=True, exist_ok=True)

    # Find all .frd files
    frd_files = list(folder.glob('*.frd'))

    if not frd_files:
        print(f"No .frd files found in {folder_path}")
        return

    print(f"Found {len(frd_files)} .frd files")

    # Process each file
    results = []
    for frd_file in frd_files:
        print(f"\nProcessing: {frd_file.name}")
        try:
            output_path = output_folder / f"{frd_file.stem}_parsed.xlsx"
            export_frd_to_excel(str(frd_file), str(output_path))
            results.append({'file': frd_file.name, 'status': 'Success'})
        except Exception as e:
            print(f"Error processing {frd_file.name}: {e}")
            results.append({'file': frd_file.name, 'status': f'Error: {e}'})

    # Print summary
    print("\n" + "="*50)
    print("BATCH EXPORT SUMMARY")
    print("="*50)
    for result in results:
        print(f"{result['file']}: {result['status']}")


if __name__ == '__main__':
    # Example usage
    import sys

    if len(sys.argv) < 2:
        print("Usage:")
        print("  Parse single file: python parse_frd.py <file.frd>")
        print("  Parse folder:      python parse_frd.py <folder_path>")
        sys.exit(1)

    path = sys.argv[1]

    if os.path.isfile(path):
        # Single file
        export_frd_to_excel(path)
    elif os.path.isdir(path):
        # Batch process folder
        batch_export_frd_folder(path)
    else:
        print(f"Invalid path: {path}")
