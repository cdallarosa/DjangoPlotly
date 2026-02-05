"""
Summary Config Parser
Parses and validates the Summary Config sheet for slide organization
"""

import pandas as pd
from typing import Dict, List, Tuple


def parse_summary_config(df: pd.DataFrame) -> Tuple[Dict[int, List[Dict]], List[str]]:
    """
    Parse Summary Config sheet to organize molecules into slides

    Args:
        df: DataFrame from Summary Config sheet

    Returns:
        Tuple of (slide_config, errors)
        - slide_config: Dict mapping slide_number to list of molecule configs
        - errors: List of validation error messages
    """
    print("\n=== Parsing Summary Configuration ===")

    errors = []
    slide_config = {}

    if df.empty:
        errors.append("Summary Config sheet is empty")
        return slide_config, errors

    # Filter to included molecules only
    included_df = df[df['Include'].str.upper() == 'YES'].copy()

    if included_df.empty:
        errors.append("No molecules marked as 'Include=Yes' in Summary Config")
        return slide_config, errors

    print(f"   → Found {len(included_df)} molecules to include")

    # Group by slide number
    for slide_num, group in included_df.groupby('Slide Number'):
        slide_num = int(slide_num)

        # Validate: max 6 molecules per slide
        if len(group) > 6:
            errors.append(f"Slide {slide_num}: Too many molecules ({len(group)}). Maximum is 6.")
            continue

        # Sort by position
        group = group.sort_values('Position')

        # Validate positions
        positions = group['Position'].tolist()
        expected_positions = list(range(1, len(group) + 1))

        if sorted(positions) != expected_positions:
            errors.append(
                f"Slide {slide_num}: Invalid positions {positions}. "
                f"Should be consecutive starting from 1: {expected_positions}"
            )

        # Check for duplicate positions
        if len(positions) != len(set(positions)):
            duplicates = [p for p in positions if positions.count(p) > 1]
            errors.append(f"Slide {slide_num}: Duplicate positions found: {duplicates}")

        # Build molecule list for this slide
        molecules = []
        for _, row in group.iterrows():
            molecules.append({
                'position': int(row['Position']),
                'molecule_id': str(row['Molecule ID']),
                'label': str(row.get('Label', '')) if pd.notna(row.get('Label')) else '',
                'annotation': str(row.get('Annotation', '')) if pd.notna(row.get('Annotation')) else '',
                'notes': str(row.get('Notes', '')) if pd.notna(row.get('Notes')) else ''
            })

        slide_config[slide_num] = molecules

        print(f"   → Slide {slide_num}: {len(molecules)} molecules - {[m['molecule_id'] for m in molecules]}")

    if errors:
        print(f"\n   ⚠ {len(errors)} validation error(s) found:")
        for error in errors:
            print(f"      • {error}")
    else:
        print(f"\n   ✓ Valid configuration: {len(slide_config)} slides")

    return slide_config, errors


def validate_slide_config_with_samples(
    slide_config: Dict[int, List[Dict]],
    available_molecules: List[str]
) -> List[str]:
    """
    Validate that all molecules in slide config exist in sample configuration

    Args:
        slide_config: Parsed slide configuration
        available_molecules: List of molecule IDs from Sample Configuration sheet

    Returns:
        List of validation error messages
    """
    errors = []

    print("\n=== Validating Slide Config Against Sample Data ===")

    for slide_num, molecules in slide_config.items():
        for molecule_info in molecules:
            molecule_id = molecule_info['molecule_id']

            if molecule_id not in available_molecules:
                errors.append(
                    f"Slide {slide_num}, Position {molecule_info['position']}: "
                    f"Molecule '{molecule_id}' not found in Sample Configuration"
                )

    if errors:
        print(f"   ⚠ {len(errors)} molecule(s) not found in sample data:")
        for error in errors:
            print(f"      • {error}")
    else:
        print(f"   ✓ All molecules in slide config exist in sample data")

    return errors


def get_all_molecules_in_config(slide_config: Dict[int, List[Dict]]) -> List[str]:
    """
    Extract list of all unique molecule IDs from slide config

    Args:
        slide_config: Parsed slide configuration

    Returns:
        List of molecule IDs
    """
    molecules = []
    for slide_molecules in slide_config.values():
        for molecule_info in slide_molecules:
            molecules.append(molecule_info['molecule_id'])

    return list(set(molecules))


def get_slide_summary(slide_config: Dict[int, List[Dict]]) -> pd.DataFrame:
    """
    Create summary DataFrame of slide configuration for display

    Args:
        slide_config: Parsed slide configuration

    Returns:
        DataFrame with columns: Slide, Position, Molecule ID, Label, Annotation, Notes
    """
    summary_data = []

    for slide_num in sorted(slide_config.keys()):
        molecules = slide_config[slide_num]

        for molecule_info in sorted(molecules, key=lambda x: x['position']):
            summary_data.append({
                'Slide': slide_num,
                'Position': molecule_info['position'],
                'Molecule ID': molecule_info['molecule_id'],
                'Label': molecule_info['label'] if molecule_info['label'] else '(default)',
                'Annotation': molecule_info.get('annotation', ''),
                'Notes': molecule_info['notes'][:30] + '...' if len(molecule_info['notes']) > 30 else molecule_info['notes']
            })

    return pd.DataFrame(summary_data)


def create_default_slide_config(molecule_ids: List[str]) -> Dict[int, List[Dict]]:
    """
    Create default slide configuration if Summary Config sheet is not provided
    Groups molecules into slides of 6

    Args:
        molecule_ids: List of molecule IDs to organize

    Returns:
        Default slide configuration
    """
    print("\n=== Creating Default Slide Configuration ===")
    print(f"   → Organizing {len(molecule_ids)} molecules into slides of 6")

    slide_config = {}
    molecules_per_slide = 6

    for i, molecule_id in enumerate(molecule_ids):
        slide_num = (i // molecules_per_slide) + 1
        position = (i % molecules_per_slide) + 1

        if slide_num not in slide_config:
            slide_config[slide_num] = []

        slide_config[slide_num].append({
            'position': position,
            'molecule_id': molecule_id,
            'label': '',
            'annotation': '',
            'notes': 'Auto-generated'
        })

    print(f"   ✓ Created {len(slide_config)} slides")

    return slide_config
