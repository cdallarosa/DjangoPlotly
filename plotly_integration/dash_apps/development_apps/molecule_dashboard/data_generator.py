"""
Data generation functions for the Molecule Stability Dashboard
Uses real project data from Excel file
"""
from typing import Dict, List, Any
from datetime import datetime, timedelta
from functools import lru_cache
import random
import pandas as pd
from .config import (
    PHASES, DAYS_PER_PHASE, PRIORITIES,
    STABILITY_STATUS, AVAILABILITY_STATUS, STOCK_THRESHOLD_AVAILABLE,
    STOCK_THRESHOLD_LOW
)
from .utils.helpers import calculate_weighted_score, get_decision_recommendation
from .data_loader import load_project_data, process_molecule_data


def calculate_phase_dates(start_date: str, current_phase: str) -> Dict[str, Dict[str, Any]]:
    """
    Calculate start and end dates for each phase.

    Args:
        start_date: Start date in 'YYYY-MM-DD' format
        current_phase: Current phase name (not used in calculation but kept for compatibility)

    Returns:
        Dictionary mapping phase names to date information
    """
    start = datetime.strptime(start_date, '%Y-%m-%d')
    phase_dates = {}

    for i, phase in enumerate(PHASES):
        phase_start = start + timedelta(days=i * DAYS_PER_PHASE)
        # Make phases touch by having end date be the start of next phase
        phase_end = start + timedelta(days=(i + 1) * DAYS_PER_PHASE)
        phase_dates[phase] = {
            'start': phase_start.strftime('%Y-%m-%d'),
            'end': phase_end.strftime('%Y-%m-%d'),
            'start_day': i * DAYS_PER_PHASE,
            'end_day': (i + 1) * DAYS_PER_PHASE
        }

    return phase_dates


def create_enhanced_molecule_data(num_molecules: int = 50) -> pd.DataFrame:
    """
    Create enhanced molecule data from real project data Excel file.

    Args:
        num_molecules: Number of molecules to include (default 50)

    Returns:
        DataFrame with molecule data from real projects
    """
    try:
        # Load real project data from Excel
        raw_data = load_project_data()

        print(f"[OK] Successfully loaded data from Excel file")

        # Process into dashboard format
        molecules_data = process_molecule_data(raw_data, sample_size=num_molecules)

        if len(molecules_data) == 0:
            print("Warning: No molecules found in Excel data, using demo data...")
            return _create_demo_data(12)

        print(f"[OK] Processed {len(molecules_data)} molecules from Excel data")
        return pd.DataFrame(molecules_data)

    except FileNotFoundError as e:
        print(f"Warning: Excel file not found - {e}")
        print("-> Generating demo data for presentation...")
        return _create_demo_data(12)
    except Exception as e:
        print(f"Error loading Excel data: {e}")
        print("-> Generating demo data for presentation...")
        return _create_demo_data(12)


def _create_demo_data(num_molecules: int = 12) -> pd.DataFrame:
    """
    Create demo molecule data when Excel file is not available.
    This maintains backward compatibility for testing.

    Args:
        num_molecules: Number of molecules to generate

    Returns:
        DataFrame with demo molecule data
    """
    molecules_data = []
    # Use current date minus a few days so molecules are in the Gantt chart time window
    base_date = datetime.now() - timedelta(days=15)

    # Real molecule IDs from the database (these have actual images)
    demo_molecule_ids = [
        'SI-205X79', 'SI-205X78', 'SI-205X77', 'SI-205X75', 'SI-207X24',
        'SI-207E32', 'SI-207E33', 'SI-207X26', 'SI-207E34', 'SI-207E31',
        'SI-207T29', 'SI-207E30'
    ]

    for i in range(min(num_molecules, len(demo_molecule_ids))):
        molecule_id = demo_molecule_ids[i]

        # Stagger start dates
        start_date = (base_date + timedelta(days=i * 3)).strftime('%Y-%m-%d')

        # Assign phases with bias toward critical phases
        current_phase_idx = random.choices(
            range(len(PHASES)),
            weights=[2, 2, 3, 4, 1],
            k=1
        )[0]
        current_phase = PHASES[current_phase_idx]

        # Calculate all phase dates
        phase_dates = calculate_phase_dates(start_date, current_phase)

        # Calculate estimated completion date
        completion_date = phase_dates['Complete']['end']

        # Assign priority
        priority = random.choices(PRIORITIES, weights=[3, 4, 2], k=1)[0]

        # Generate stock levels
        stock_level = random.choices([50, 150, 350, 750, 1200], weights=[2, 3, 3, 2, 1], k=1)[0]

        # Determine availability
        if stock_level >= STOCK_THRESHOLD_AVAILABLE:
            availability = 'Available'
        elif stock_level >= STOCK_THRESHOLD_LOW:
            availability = 'Low Stock'
        else:
            availability = 'Out of Stock'

        # Generate stability
        if current_phase_idx >= 3:
            stability = random.choices(['Stable', 'Borderline', 'Unstable'], weights=[6, 3, 2], k=1)[0]
        else:
            stability = 'Not Tested'

        molecule = {
            'Molecule ID': molecule_id,
            'Project ID': molecule_id.split('X')[0] if 'X' in molecule_id else molecule_id[:6],
            'Description': _get_description_from_id(molecule_id),
            'Mechanism of Action': _get_mechanism_from_id(molecule_id),
            'Start Date': start_date,
            'Current Phase': current_phase,
            'Estimated Completion': completion_date,
            'Progress': f"{current_phase_idx + 1}/5",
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
            'Weighted Score': calculate_weighted_score(current_phase_idx, priority, stability),
            'Decision Recommendation': get_decision_recommendation(stability, stock_level, priority)
        }

        molecules_data.append(molecule)

    return pd.DataFrame(molecules_data)


def _get_description_from_id(molecule_id: str) -> str:
    """Get description based on molecule ID letter pattern."""
    if 'E' in molecule_id:
        return 'EGFR-Targeted Antibody'
    elif 'P' in molecule_id:
        return 'PD-1 Checkpoint Inhibitor'
    elif 'X' in molecule_id:
        return 'Experimental Variant'
    elif 'T' in molecule_id:
        return 'Therapeutic Candidate'
    return 'Therapeutic Protein'


def _get_mechanism_from_id(molecule_id: str) -> str:
    """Get mechanism based on molecule ID letter pattern."""
    if 'E' in molecule_id:
        return 'EGFR receptor blocking'
    elif 'P' in molecule_id:
        return 'PD-1/PD-L1 pathway inhibition'
    elif 'X' in molecule_id:
        return 'Multi-target binding'
    elif 'T' in molecule_id:
        return 'Targeted cell therapy'
    return 'Target-specific binding'


@lru_cache(maxsize=128)
def generate_analytical_data(molecule_id: str, stability_status: str) -> Dict[str, Any]:
    """
    Generate comprehensive analytical data for a molecule.
    Cached to avoid regenerating the same data multiple times.

    Args:
        molecule_id: Unique molecule identifier
        stability_status: Plasma stability status

    Returns:
        Dictionary with analytical data
    """
    # Critical Quality Attributes (CQAs)
    cqa_data = {
        'Purity': {
            'Value': round(random.uniform(85.0, 99.5), 2),
            'Specification': '≥90%',
            'Status': 'Pass' if random.random() > 0.15 else 'Fail'
        },
        'Potency': {
            'Value': round(random.uniform(80.0, 120.0), 1),
            'Specification': '80-120%',
            'Status': 'Pass' if random.random() > 0.1 else 'Fail'
        },
        'Aggregation': {
            'Value': round(random.uniform(0.1, 8.5), 2),
            'Specification': '≤5%',
            'Status': 'Pass' if random.random() > 0.2 else 'Fail'
        },
        'Endotoxin': {
            'Value': round(random.uniform(0.01, 2.5), 3),
            'Specification': '<2.0 EU/mg',
            'Status': 'Pass' if random.random() > 0.05 else 'Fail'
        },
        'pH': {
            'Value': round(random.uniform(6.8, 7.4), 2),
            'Specification': '7.0 ± 0.3',
            'Status': 'Pass' if random.random() > 0.08 else 'Fail'
        }
    }

    # Plasma Stability Data
    plasma_data = {
        'Timepoints': ['0h', '1h', '4h', '8h', '24h', '48h', '72h'],
        'Remaining_Activity': [100, 98.5, 95.2, 92.1, 85.3, 78.9, 72.4] if stability_status == 'Stable'
                             else [100, 95.2, 88.7, 80.1, 65.4, 45.2, 28.9] if stability_status == 'Borderline'
                             else [100, 89.3, 75.6, 58.2, 35.8, 18.7, 8.3],
        'Half_Life': '48.5 hours' if stability_status == 'Stable'
                    else '18.2 hours' if stability_status == 'Borderline'
                    else '6.8 hours',
        'Degradation_Products': ['Main peak', 'Fragment 1', 'Fragment 2', 'Aggregates']
    }

    # Analytical Methods
    methods_data = {
        'SEC-HPLC': {
            'Column': 'TSKgel G3000SWXL',
            'Buffer': 'PBS pH 7.4',
            'Flow_Rate': '0.5 mL/min',
            'Detection': 'UV 280nm'
        },
        'CE-SDS': {
            'Capillary': '50μm x 30cm',
            'Buffer': 'SDS-MW gel buffer',
            'Voltage': '15kV',
            'Detection': 'UV 220nm'
        },
        'LC-MS': {
            'Column': 'C4 300Å',
            'Mobile_Phase': 'ACN/H2O + 0.1% FA',
            'Flow_Rate': '0.3 mL/min',
            'MS_Mode': 'ESI-TOF'
        }
    }

    # Batch Analysis Data
    batch_data = {
        'Recent_Batches': [
            {'Batch': f'B24{(random.randint(10,99))}', 'Date': '2024-10-28', 'Yield': f'{random.randint(75,95)}%', 'Quality': 'Pass'},
            {'Batch': f'B24{(random.randint(10,99))}', 'Date': '2024-10-25', 'Yield': f'{random.randint(70,90)}%', 'Quality': 'Pass'},
            {'Batch': f'B24{(random.randint(10,99))}', 'Date': '2024-10-22', 'Yield': f'{random.randint(65,85)}%', 'Quality': 'Conditional'},
            {'Batch': f'B24{(random.randint(10,99))}', 'Date': '2024-10-19', 'Yield': f'{random.randint(60,80)}%', 'Quality': 'Fail'}
        ],
        'Average_Yield': f'{random.randint(70,85)}%',
        'Trend': 'Improving' if random.random() > 0.5 else 'Declining'
    }

    # Formulation Data
    formulation_data = {
        'Buffer_System': random.choice(['PBS', 'Histidine', 'Citrate', 'Acetate']),
        'Concentration': f'{random.randint(10,50)} mg/mL',
        'Excipients': ['Sucrose', 'Mannitol', 'Polysorbate 80'],
        'pH_Target': round(random.uniform(6.5, 7.5), 1),
        'Osmolality': f'{random.randint(280,320)} mOsm/kg'
    }

    return {
        'CQA': cqa_data,
        'Plasma': plasma_data,
        'Methods': methods_data,
        'Batches': batch_data,
        'Formulation': formulation_data
    }
