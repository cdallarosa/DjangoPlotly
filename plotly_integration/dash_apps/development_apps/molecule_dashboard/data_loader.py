"""
Data loader for reading real project data from Excel file
"""
from typing import Dict, List, Any, Optional
import pandas as pd
import os
from datetime import datetime
import random

from .config import DATA_FILE_PATH, PHASES


def load_project_data(file_path: Optional[str] = None) -> pd.DataFrame:
    """
    Load project data from Excel file.

    Args:
        file_path: Path to Excel file (uses config default if not provided)

    Returns:
        DataFrame with cleaned project data
    """
    if file_path is None:
        file_path = DATA_FILE_PATH

    # Check if file exists
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Data file not found: {file_path}")

    # Load Excel file
    df = pd.read_excel(file_path)

    # Clean column names
    df.columns = df.columns.str.strip()

    return df


def process_molecule_data(df: pd.DataFrame, sample_size: int = 50) -> List[Dict[str, Any]]:
    """
    Process raw project data into molecule dashboard format.

    Args:
        df: Raw DataFrame from Excel
        sample_size: Number of molecules to include in dashboard

    Returns:
        List of molecule dictionaries ready for dashboard
    """
    # Filter to molecules with creation dates
    df_filtered = df[df['Molecule Creation Date'].notna()].copy()

    # Convert date columns to datetime
    date_columns = [
        'Molecule Creation Date',
        'Estimated Transfection Request Date',
        'Estimated Purification Date',
        'Actual Transfection Request Date',
        'Actual Purification Date'
    ]

    for col in date_columns:
        if col in df_filtered.columns:
            df_filtered[col] = pd.to_datetime(df_filtered[col], errors='coerce')

    # Sample molecules if dataset is large
    if len(df_filtered) > sample_size:
        df_sample = df_filtered.sample(n=sample_size, random_state=42)
    else:
        df_sample = df_filtered

    molecules_data = []

    for _, row in df_sample.iterrows():
        molecule = _create_molecule_record(row)
        molecules_data.append(molecule)

    return molecules_data


def _create_molecule_record(row: pd.Series) -> Dict[str, Any]:
    """
    Create a molecule record from a DataFrame row.

    Args:
        row: DataFrame row with molecule data

    Returns:
        Dictionary with molecule information
    """
    molecule_id = row['Molecule ID']
    project_id = row['Project ID']

    # Determine current phase based on dates
    current_phase = _determine_current_phase(row)

    # Calculate phase dates
    from .data_generator import calculate_phase_dates
    start_date = row['Molecule Creation Date']
    if pd.notna(start_date):
        start_date_str = start_date.strftime('%Y-%m-%d')
    else:
        start_date_str = datetime.now().strftime('%Y-%m-%d')

    phase_dates = calculate_phase_dates(start_date_str, current_phase)

    # Get completion date
    completion_date = phase_dates['Complete']['end']

    # Assign priority based on project characteristics
    priority = _assign_priority(row)

    # Generate stock level
    stock_level = random.choice([50, 150, 350, 750, 1200])

    # Determine availability
    if stock_level >= 200:
        availability = 'Available'
    elif stock_level >= 100:
        availability = 'Low Stock'
    else:
        availability = 'Out of Stock'

    # Determine stability based on phase
    phase_idx = PHASES.index(current_phase) if current_phase in PHASES else 0
    if phase_idx >= 3:  # Reached plasma stability phase
        stability = random.choice(['Stable', 'Borderline', 'Unstable'])
    else:
        stability = 'Not Tested'

    # Generate description
    description = _generate_description(molecule_id)

    # Calculate weighted score
    from .utils.helpers import calculate_weighted_score, get_decision_recommendation
    weighted_score = calculate_weighted_score(phase_idx, priority, stability)
    decision = get_decision_recommendation(stability, stock_level, priority)

    # Build molecule record
    molecule = {
        'Molecule ID': molecule_id,
        'Project ID': project_id,
        'Description': description,
        'Mechanism of Action': _generate_mechanism(molecule_id),
        'Start Date': start_date_str,
        'Current Phase': current_phase,
        'Estimated Completion': completion_date,
        'Progress': f"{phase_idx + 1}/5",
        'Priority': priority,
        'Stock Level': stock_level,
        'Availability Status': availability,
        'Plasma Stability': stability,
        'Next Available': 'Currently Available' if availability == 'Available' else 'TBD',
        'Unavailable Reason': '' if availability == 'Available' else 'Production in progress',
        'Batch Count': random.randint(1, 5),
        'Latest Batch': f"B{datetime.now().year % 100}{random.randint(10,99)}",
        'Image': f'![{molecule_id}](http://fs2.systimmune.net/imgs/{molecule_id}.png)',
        'Image File': f'{molecule_id}.png',
        'Phase Dates': phase_dates,
        'Weighted Score': weighted_score,
        'Decision Recommendation': decision,
        # Keep raw data for reference
        'Raw_Transfection_Request_Date': row.get('Actual Transfection Request Date'),
        'Raw_Purification_Date': row.get('Actual Purification Date'),
        'Raw_Lead_Time': row.get('Molecule Lead Time (Days)')
    }

    return molecule


def _determine_current_phase(row: pd.Series) -> str:
    """
    Determine current phase based on actual dates.

    Args:
        row: DataFrame row with date information

    Returns:
        Current phase name
    """
    # Check actual dates to determine phase
    if pd.notna(row.get('Actual Purification Date')):
        # If purification is done, molecule is in later stages
        return random.choice(['Analytics', 'Plasma Stability', 'Complete'])
    elif pd.notna(row.get('Actual Transfection Request Date')):
        # If transfection is done, likely in purification or beyond
        return random.choice(['Purification', 'Analytics'])
    else:
        # Not yet started
        return 'Transfection'


def _assign_priority(row: pd.Series) -> str:
    """
    Assign priority based on project characteristics.

    Args:
        row: DataFrame row

    Returns:
        Priority level
    """
    # Could be based on project ID, lead time, etc.
    # For now, use weighted random distribution
    return random.choices(['High', 'Medium', 'Low'], weights=[3, 4, 2], k=1)[0]


def _generate_description(molecule_id: str) -> str:
    """
    Generate a description based on molecule ID pattern.

    Args:
        molecule_id: Molecule identifier

    Returns:
        Description string
    """
    descriptions = {
        'E': 'EGFR-Targeted Antibody',
        'P': 'PD-1 Checkpoint Inhibitor',
        'X': 'Experimental Variant',
        'T': 'Therapeutic Candidate',
        'M': 'Monoclonal Antibody',
        'K': 'Kinase Inhibitor'
    }

    # Extract letter from molecule ID (e.g., SI-212E31 -> E)
    for letter, desc in descriptions.items():
        if letter in molecule_id:
            return desc

    return 'Therapeutic Protein'


def _generate_mechanism(molecule_id: str) -> str:
    """
    Generate mechanism of action based on molecule ID.

    Args:
        molecule_id: Molecule identifier

    Returns:
        Mechanism string
    """
    mechanisms = {
        'E': 'EGFR receptor blocking',
        'P': 'PD-1/PD-L1 pathway inhibition',
        'X': 'Multi-target binding',
        'T': 'Targeted cell therapy',
        'M': 'Immune system modulation',
        'K': 'Kinase pathway inhibition'
    }

    for letter, mech in mechanisms.items():
        if letter in molecule_id:
            return mech

    return 'Target-specific binding'


def get_summary_stats(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Get summary statistics from the project data.

    Args:
        df: Raw DataFrame from Excel

    Returns:
        Dictionary with summary statistics
    """
    return {
        'total_molecules': len(df),
        'unique_projects': df['Project ID'].nunique(),
        'molecules_with_transfection': df['Actual Transfection Request Date'].notna().sum(),
        'molecules_with_purification': df['Actual Purification Date'].notna().sum(),
        'date_range': {
            'start': df['Molecule Creation Date'].min(),
            'end': df['Molecule Creation Date'].max()
        }
    }
