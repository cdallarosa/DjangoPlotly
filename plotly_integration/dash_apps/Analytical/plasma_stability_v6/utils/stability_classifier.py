"""
Stability Classifier
Classifies molecules by stability and generates rankings
"""

import pandas as pd
from typing import Dict, List, Tuple, Optional


# Classification thresholds
STABLE_THRESHOLD = 5.0  # < 5% loss = Stable
MODERATE_THRESHOLD = 10.0  # 5-10% loss = Moderate
# > 10% loss = Unstable

# Color codes for visualization
COLOR_STABLE = '#4CAF50'  # Green
COLOR_MODERATE = '#FFC107'  # Yellow/Amber
COLOR_UNSTABLE = '#F44336'  # Red
COLOR_NO_DATA = '#9E9E9E'  # Gray


def classify_molecule_stability(
    loss_d0_d7: Optional[float],
    stability_score: Optional[float] = None
) -> Tuple[str, str, str]:
    """
    Classify molecule stability based on plasma D0→D7 monomer loss

    Args:
        loss_d0_d7: Plasma D0→D7 loss percentage
        stability_score: Overall stability score (optional, for tie-breaking)

    Returns:
        Tuple of (classification, color, description)
    """
    if loss_d0_d7 is None:
        return 'No Data', COLOR_NO_DATA, 'Insufficient data for classification'

    if loss_d0_d7 < STABLE_THRESHOLD:
        return 'Stable', COLOR_STABLE, f'<{STABLE_THRESHOLD}% monomer loss'
    elif loss_d0_d7 < MODERATE_THRESHOLD:
        return 'Moderate', COLOR_MODERATE, f'{STABLE_THRESHOLD}-{MODERATE_THRESHOLD}% monomer loss'
    else:
        return 'Unstable', COLOR_UNSTABLE, f'>{MODERATE_THRESHOLD}% monomer loss'


def classify_all_molecules(metrics_dict: Dict[str, Dict]) -> Dict[str, Dict]:
    """
    Classify stability for all molecules

    Args:
        metrics_dict: Dict from metrics_calculator.calculate_all_metrics

    Returns:
        Dict mapping molecule_id to classification info
    """
    print("\n=== Classifying Molecule Stability ===")

    classifications = {}

    for molecule_id, metrics in metrics_dict.items():
        classification, color, description = classify_molecule_stability(
            loss_d0_d7=metrics.get('loss_d0_d7'),
            stability_score=metrics.get('stability_score')
        )

        classifications[molecule_id] = {
            'molecule_id': molecule_id,
            'classification': classification,
            'color': color,
            'description': description,
            'loss_d0_d7': metrics.get('loss_d0_d7'),
            'stability_score': metrics.get('stability_score'),
            'plasma_d7': metrics.get('plasma_d7'),
        }

        print(f"   → {molecule_id}: {classification} ({description})")

    return classifications


def rank_molecules(
    metrics_dict: Dict[str, Dict],
    classifications: Dict[str, Dict]
) -> List[Dict]:
    """
    Rank molecules by stability (best to worst)

    Args:
        metrics_dict: Dict from metrics_calculator.calculate_all_metrics
        classifications: Dict from classify_all_molecules

    Returns:
        List of dicts with ranking info, sorted by rank
    """
    print("\n=== Ranking Molecules by Stability ===")

    # Prepare ranking data
    ranking_data = []

    for molecule_id, metrics in metrics_dict.items():
        classification_info = classifications.get(molecule_id, {})

        # Use stability_score as primary sort key (lower is better)
        # If no score, use loss_d0_d7
        # If neither, push to end
        sort_key = metrics.get('stability_score')
        if sort_key is None:
            sort_key = metrics.get('loss_d0_d7')
        if sort_key is None:
            sort_key = 999.0  # No data - push to end

        ranking_data.append({
            'molecule_id': molecule_id,
            'sort_key': sort_key,
            'starting_pct': metrics.get('starting_pct'),
            'plasma_d0': metrics.get('plasma_d0'),
            'plasma_d7': metrics.get('plasma_d7'),
            'loss_d0_d7': metrics.get('loss_d0_d7'),
            'stability_score': metrics.get('stability_score'),
            'classification': classification_info.get('classification', 'No Data'),
            'color': classification_info.get('color', COLOR_NO_DATA),
        })

    # Sort by stability score (ascending = better)
    ranking_data.sort(key=lambda x: x['sort_key'])

    # Assign ranks
    for i, data in enumerate(ranking_data, 1):
        data['rank'] = i

    # Print rankings
    print(f"\n   Stability Rankings (Best → Worst):")
    print(f"   {'Rank':<6} {'Molecule ID':<15} {'Classification':<12} {'Loss %':<10} {'Score':<10}")
    print(f"   {'-'*60}")

    for data in ranking_data:
        loss_str = f"{data['loss_d0_d7']:.2f}%" if data['loss_d0_d7'] is not None else "N/A"
        score_str = f"{data['stability_score']:.2f}" if data['stability_score'] is not None else "N/A"

        print(f"   {data['rank']:<6} {data['molecule_id']:<15} {data['classification']:<12} {loss_str:<10} {score_str:<10}")

    return ranking_data


def create_comparison_table(rankings: List[Dict]) -> pd.DataFrame:
    """
    Create comparison table for PowerPoint comparison slide

    Args:
        rankings: List from rank_molecules

    Returns:
        DataFrame formatted for display
    """
    summary_data = []

    for data in rankings:
        summary_data.append({
            'Rank': data['rank'],
            'Molecule ID': data['molecule_id'],
            'Starting %': format_value(data['starting_pct']),
            'Plasma D7 %': format_value(data['plasma_d7']),
            'Total Loss %': format_value(data['loss_d0_d7']),
            'Stability Score': format_value(data['stability_score']),
            'Classification': data['classification']
        })

    return pd.DataFrame(summary_data)


def get_classification_summary(classifications: Dict[str, Dict]) -> Dict[str, int]:
    """
    Get count summary of classifications

    Args:
        classifications: Dict from classify_all_molecules

    Returns:
        Dict with counts: {'Stable': X, 'Moderate': Y, 'Unstable': Z, 'No Data': W}
    """
    counts = {
        'Stable': 0,
        'Moderate': 0,
        'Unstable': 0,
        'No Data': 0
    }

    for classification_info in classifications.values():
        classification = classification_info['classification']
        if classification in counts:
            counts[classification] += 1

    return counts


def get_color_for_loss(loss_pct: Optional[float]) -> str:
    """
    Get color code for a loss percentage value

    Args:
        loss_pct: Loss percentage

    Returns:
        Hex color code
    """
    if loss_pct is None:
        return COLOR_NO_DATA

    if loss_pct < STABLE_THRESHOLD:
        return COLOR_STABLE
    elif loss_pct < MODERATE_THRESHOLD:
        return COLOR_MODERATE
    else:
        return COLOR_UNSTABLE


def format_value(value: Optional[float], decimals: int = 1) -> str:
    """
    Format numeric value for display

    Args:
        value: Numeric value
        decimals: Number of decimal places

    Returns:
        Formatted string
    """
    if value is None:
        return "N/A"

    return f"{value:.{decimals}f}"


def get_best_and_worst(rankings: List[Dict]) -> Tuple[Optional[Dict], Optional[Dict]]:
    """
    Get best and worst performing molecules

    Args:
        rankings: List from rank_molecules

    Returns:
        Tuple of (best_molecule, worst_molecule)
    """
    if not rankings:
        return None, None

    # Filter out molecules with no data
    valid_rankings = [r for r in rankings if r['loss_d0_d7'] is not None]

    if not valid_rankings:
        return None, None

    best = valid_rankings[0]  # First rank (lowest loss)
    worst = valid_rankings[-1]  # Last rank (highest loss)

    return best, worst
