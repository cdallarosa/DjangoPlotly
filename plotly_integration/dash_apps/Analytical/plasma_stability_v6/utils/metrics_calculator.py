"""
Metrics Calculator
Calculates automated stability metrics for summary generation
"""

import pandas as pd
from typing import Dict, List, Optional


def calculate_all_metrics(
    molecule_data: Dict[str, Dict]
) -> Dict[str, Dict]:
    """
    Calculate comprehensive metrics for all molecules

    Args:
        molecule_data: Dict mapping molecule_id to analysis results
            Each value should have 'conditions' with timepoint data

    Returns:
        Dict mapping molecule_id to calculated metrics

    Note:
        Starting material is automatically extracted from Buffer Day 0
    """
    print("\n=== Calculating Stability Metrics ===")

    all_metrics = {}

    for molecule_id, data in molecule_data.items():
        print(f"\n   → Processing {molecule_id}...")

        metrics = calculate_molecule_metrics(
            molecule_id=molecule_id,
            conditions=data.get('conditions', {})
        )

        all_metrics[molecule_id] = metrics

        # Print summary
        if metrics.get('plasma_d0') is not None:
            print(f"       Starting (Buffer D0): {metrics.get('starting_pct', 'N/A')}%")
            print(f"       Plasma D0→D7: {metrics['plasma_d0']}% → {metrics['plasma_d7']}% (Loss: {metrics['loss_d0_d7']}%)")

    return all_metrics


def calculate_molecule_metrics(
    molecule_id: str,
    conditions: Dict[str, Dict]
) -> Dict:
    """
    Calculate metrics for a single molecule

    Args:
        molecule_id: Molecule identifier
        conditions: Dict mapping condition name to timepoint data

    Returns:
        Dict with all calculated metrics

    Note:
        Starting material % is extracted from Buffer Day 0
    """
    # Extract plasma timepoints
    plasma_data = conditions.get('Plasma', {})
    buffer_data = conditions.get('Buffer', {})

    # Plasma stability metrics
    plasma_d0 = get_timepoint_value(plasma_data, 0, 'monomer_pct')
    plasma_d3 = get_timepoint_value(plasma_data, 3, 'monomer_pct')
    plasma_d7 = get_timepoint_value(plasma_data, 7, 'monomer_pct')

    # Buffer stability metrics
    buffer_d0 = get_timepoint_value(buffer_data, 0, 'monomer_pct')
    buffer_d3 = get_timepoint_value(buffer_data, 3, 'monomer_pct')
    buffer_d7 = get_timepoint_value(buffer_data, 7, 'monomer_pct')

    # Starting material = Buffer D0
    starting_material_pct = buffer_d0

    # Get full peak_areas for Plasma D7 (for detailed table)
    plasma_d7_peak_areas = get_timepoint_peak_areas(plasma_data, 7)

    metrics = {
        'molecule_id': molecule_id,
        'starting_pct': starting_material_pct,
        'plasma_d0': plasma_d0,
        'plasma_d3': plasma_d3,
        'plasma_d7': plasma_d7,
        'buffer_d0': buffer_d0,
        'buffer_d3': buffer_d3,
        'buffer_d7': buffer_d7,
        'plasma_d7_peak_areas': plasma_d7_peak_areas,  # Full peak_areas dict for detailed table
    }

    # Calculate monomer loss (plasma) - simple difference, not relative percentage
    metrics['loss_d0_d3'] = calculate_simple_difference(plasma_d0, plasma_d3)
    metrics['loss_d3_d7'] = calculate_simple_difference(plasma_d3, plasma_d7)
    metrics['loss_d0_d7'] = calculate_simple_difference(plasma_d0, plasma_d7)

    # Calculate buffer loss
    metrics['buffer_loss_d0_d7'] = calculate_percent_loss(buffer_d0, buffer_d7)

    # Purification effect no longer calculated (Buffer D0 = starting material)
    metrics['purification_effect'] = None

    # Overall stability score (weighted: plasma 70%, buffer 30%)
    metrics['stability_score'] = calculate_stability_score(
        plasma_loss=metrics['loss_d0_d7'],
        buffer_loss=metrics['buffer_loss_d0_d7']
    )

    # Has complete data?
    metrics['has_complete_data'] = all([
        starting_material_pct is not None,
        plasma_d0 is not None,
        plasma_d3 is not None,
        plasma_d7 is not None
    ])

    return metrics


def get_timepoint_value(condition_data: Dict, day: int, field: str) -> Optional[float]:
    """
    Extract a specific field value for a given timepoint

    Args:
        condition_data: Dict with timepoint data
        day: Timepoint day (0, 3, 7, etc.)
        field: Field to extract (e.g., 'monomer_pct')

    Returns:
        Value or None if not found
    """
    for timepoint_data in condition_data.values():
        if timepoint_data.get('day') == day:
            value = timepoint_data.get(field)
            return float(value) if value is not None else None

    return None


def get_timepoint_peak_areas(condition_data: Dict, day: int) -> Optional[Dict]:
    """
    Extract full peak_areas dict for a given timepoint

    Args:
        condition_data: Dict with timepoint data
        day: Timepoint day (0, 3, 7, etc.)

    Returns:
        peak_areas dict or None if not found
    """
    for timepoint_data in condition_data.values():
        if timepoint_data.get('day') == day:
            return timepoint_data.get('peak_areas')

    return None


def calculate_simple_difference(initial: Optional[float], final: Optional[float]) -> Optional[float]:
    """
    Calculate simple difference between two values (for plasma monomer loss)

    Args:
        initial: Initial value (e.g., Plasma D0)
        final: Final value (e.g., Plasma D3)

    Returns:
        Simple difference (initial - final) or None if data missing
        Positive = loss, Negative = gain
    """
    if initial is None or final is None:
        return None

    difference = initial - final
    return round(difference, 2)


def calculate_percent_loss(initial: Optional[float], final: Optional[float]) -> Optional[float]:
    """
    Calculate percent loss between two values (relative percentage)

    Args:
        initial: Initial value
        final: Final value

    Returns:
        Percent loss (positive = loss, negative = gain) or None if data missing
    """
    if initial is None or final is None:
        return None

    if initial == 0:
        return None

    loss = ((initial - final) / initial) * 100
    return round(loss, 2)


def calculate_stability_score(
    plasma_loss: Optional[float],
    buffer_loss: Optional[float],
    plasma_weight: float = 0.7,
    buffer_weight: float = 0.3
) -> Optional[float]:
    """
    Calculate overall stability score (weighted average of losses)

    Args:
        plasma_loss: Plasma D0→D7 loss percentage
        buffer_loss: Buffer D0→D7 loss percentage
        plasma_weight: Weight for plasma (default 70%)
        buffer_weight: Weight for buffer (default 30%)

    Returns:
        Weighted stability score or None if insufficient data
    """
    if plasma_loss is None:
        return None

    # If buffer loss not available, use plasma loss only
    if buffer_loss is None:
        return plasma_loss

    score = (plasma_loss * plasma_weight) + (buffer_loss * buffer_weight)
    return round(score, 2)


def create_metrics_summary_table(metrics_dict: Dict[str, Dict]) -> pd.DataFrame:
    """
    Create summary DataFrame of all metrics for display

    Args:
        metrics_dict: Dict from calculate_all_metrics

    Returns:
        DataFrame with key metrics for all molecules
    """
    summary_data = []

    for molecule_id, metrics in metrics_dict.items():
        summary_data.append({
            'Molecule ID': molecule_id,
            'Starting %': metrics.get('starting_pct'),
            'Plasma D0': metrics.get('plasma_d0'),
            'Plasma D3': metrics.get('plasma_d3'),
            'Plasma D7': metrics.get('plasma_d7'),
            'Loss D0→D3': metrics.get('loss_d0_d3'),
            'Loss D0→D7': metrics.get('loss_d0_d7'),
            'Stability Score': metrics.get('stability_score'),
            'Complete Data': 'Yes' if metrics.get('has_complete_data') else 'No'
        })

    df = pd.DataFrame(summary_data)

    # Format numeric columns
    numeric_cols = ['Starting %', 'Plasma D0', 'Plasma D3', 'Plasma D7',
                    'Loss D0→D3', 'Loss D0→D7', 'Stability Score']

    for col in numeric_cols:
        if col in df.columns:
            df[col] = df[col].apply(lambda x: f"{x:.2f}" if pd.notna(x) else "N/A")

    return df


def get_metrics_for_ppt(
    metrics: Dict,
    slide_position: int
) -> Dict:
    """
    Extract specific metrics needed for PowerPoint summary slide population

    Args:
        metrics: Molecule metrics dict
        slide_position: Position on slide (1-6)

    Returns:
        Dict with values formatted for PPT
    """
    return {
        'position': slide_position,
        'molecule_id': metrics['molecule_id'],
        'starting_pct': format_pct_for_ppt(metrics.get('starting_pct')),
        'plasma_d0': format_pct_for_ppt(metrics.get('plasma_d0')),
        'plasma_d3': format_pct_for_ppt(metrics.get('plasma_d3')),
        'plasma_d7': format_pct_for_ppt(metrics.get('plasma_d7')),
        'loss_d0_d3': format_pct_for_ppt(metrics.get('loss_d0_d3')),
        'has_data': metrics.get('has_complete_data', False)
    }


def format_pct_for_ppt(value: Optional[float]) -> str:
    """
    Format percentage value for PowerPoint display

    Args:
        value: Numeric percentage value

    Returns:
        Formatted string
    """
    if value is None:
        return "N/A"

    return f"{value:.1f}%"
