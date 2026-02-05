"""
Starting Material Handler
Handles unpurified sample processing for starting material baseline
"""

import pandas as pd
from typing import Dict, Optional
from .data_fetchers import fetch_peak_results
from .peak_detection import detect_main_peak, calculate_peak_areas


def extract_starting_materials(df: pd.DataFrame) -> Dict[str, Dict]:
    """
    Extract and process unpurified samples to get starting material monomer %

    Args:
        df: DataFrame from Sample Configuration sheet

    Returns:
        Dict mapping molecule_id to {'result_id': str, 'monomer_pct': float, 'error': str}
    """
    print("\n=== Extracting Starting Materials (Unpurified Samples) ===")

    # Filter to unpurified samples
    unpurified_df = df[df['Condition'].str.upper() == 'UNPURIFIED'].copy()

    if unpurified_df.empty:
        print("   ⚠ No unpurified samples found in template")
        return {}

    print(f"   → Found {len(unpurified_df)} unpurified samples")

    starting_materials = {}

    # Validate: each molecule should have exactly one unpurified sample
    molecule_counts = unpurified_df.groupby('Molecule ID').size()
    if (molecule_counts > 1).any():
        duplicates = molecule_counts[molecule_counts > 1].index.tolist()
        print(f"   ⚠ Warning: Multiple unpurified samples for molecules: {duplicates}")
        print(f"      → Using the first occurrence for each molecule")

    # Process each unpurified sample
    for _, row in unpurified_df.iterrows():
        molecule_id = row['Molecule ID']
        result_id = str(row['Result ID'])
        peak_rt_type = int(row['Peak RT Type'])
        peak_rt = row.get('Peak RT', None)

        # Skip if already processed (take first occurrence)
        if molecule_id in starting_materials:
            continue

        print(f"\n   → Processing {molecule_id} (Result ID: {result_id})")

        # Calculate monomer % using peak detection
        monomer_pct, error = calculate_starting_material_monomer(
            result_id=result_id,
            peak_rt_type=peak_rt_type,
            peak_rt=peak_rt
        )

        starting_materials[molecule_id] = {
            'result_id': result_id,
            'monomer_pct': monomer_pct,
            'error': error,
            'sample_id': row.get('Sample ID', ''),
            'instrument': row.get('Instrument', ''),
        }

        if monomer_pct is not None:
            print(f"       ✓ Starting Material: {monomer_pct}% monomer")
        else:
            print(f"       ✗ Failed: {error}")

    print(f"\n   ✓ Processed {len(starting_materials)} starting materials")

    return starting_materials


def calculate_starting_material_monomer(
    result_id: str,
    peak_rt_type: int,
    peak_rt: Optional[float] = None
) -> tuple:
    """
    Calculate monomer % for a starting material sample

    Args:
        result_id: Result ID from database
        peak_rt_type: Peak detection mode (0=Auto, 1=Manual, 2=Highest)
        peak_rt: Manual retention time (if peak_rt_type=1)

    Returns:
        Tuple of (monomer_pct, error_message)
    """
    try:
        # Fetch peak results from database
        peaks_df = fetch_peak_results(result_id)

        if peaks_df is None or peaks_df.empty:
            return None, "No peak data found"

        # Detect main peak (for unpurified, no reference RT needed)
        # Mode 0 for unpurified will use highest peak (Day 0 logic)
        # Mode 1 will use manual RT
        # Mode 2 will use highest peak

        reference_rt = peak_rt if peak_rt_type == 1 else None

        peak_result = detect_main_peak(
            peaks_df=peaks_df,
            mode=peak_rt_type,
            reference_rt=reference_rt,
            lmw_cutoff=12.0
        )

        if not peak_result:
            return None, "Peak detection failed"

        # Calculate peak areas (monomer, HMW, LMW percentages)
        area_result = calculate_peak_areas(
            peaks_df=peaks_df,
            main_peak_index=peak_result['main_peak_index'],
            lmw_cutoff=12.0
        )

        if not area_result:
            return None, "Peak area calculation failed"

        monomer_pct = area_result['monomer_pct']

        return monomer_pct, None

    except Exception as e:
        import traceback
        error_msg = f"Exception: {str(e)}"
        traceback.print_exc()
        return None, error_msg


def filter_purified_only(df: pd.DataFrame) -> pd.DataFrame:
    """
    Filter DataFrame to only include purified samples

    Args:
        df: DataFrame from Sample Configuration sheet

    Returns:
        DataFrame with only purified samples
    """
    purified_df = df[df['Condition'].str.upper() == 'PURIFIED'].copy()
    print(f"   → Filtered to {len(purified_df)} purified samples (excluding unpurified)")
    return purified_df


def validate_starting_materials(
    starting_materials: Dict[str, Dict],
    molecule_ids: list
) -> Dict[str, str]:
    """
    Validate that all molecules have starting material data

    Args:
        starting_materials: Dict from extract_starting_materials
        molecule_ids: List of molecule IDs to validate

    Returns:
        Dict mapping molecule_id to validation error (empty if valid)
    """
    validation_errors = {}

    for molecule_id in molecule_ids:
        if molecule_id not in starting_materials:
            validation_errors[molecule_id] = "No starting material (unpurified sample) found"
        elif starting_materials[molecule_id]['error'] is not None:
            validation_errors[molecule_id] = starting_materials[molecule_id]['error']
        elif starting_materials[molecule_id]['monomer_pct'] is None:
            validation_errors[molecule_id] = "Starting material calculation failed"

    return validation_errors


def get_starting_material_summary(starting_materials: Dict[str, Dict]) -> pd.DataFrame:
    """
    Create summary DataFrame of starting materials for display

    Args:
        starting_materials: Dict from extract_starting_materials

    Returns:
        DataFrame with columns: Molecule ID, Result ID, Monomer %, Status
    """
    summary_data = []

    for molecule_id, data in starting_materials.items():
        summary_data.append({
            'Molecule ID': molecule_id,
            'Result ID': data['result_id'],
            'Sample ID': data.get('sample_id', ''),
            'Monomer %': data['monomer_pct'] if data['monomer_pct'] is not None else 'ERROR',
            'Status': 'OK' if data['error'] is None else data['error']
        })

    return pd.DataFrame(summary_data)
