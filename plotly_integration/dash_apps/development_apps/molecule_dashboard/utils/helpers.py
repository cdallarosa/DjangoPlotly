"""
Helper functions for the Molecule Stability Dashboard
"""
from typing import Dict, Any, Tuple, Optional
import dash_bootstrap_components as dbc
from dash import html
from ..config import (
    PRIORITY_COLORS, STABILITY_COLORS, PHASE_WEIGHTS, PHASES,
    IMAGE_SERVER_URL, PLACEHOLDER_IMAGE_URL
)


def get_image_url(molecule_id: str, use_placeholder: bool = False) -> str:
    """
    Generate the image URL for a given molecule ID.

    Args:
        molecule_id: The molecule identifier
        use_placeholder: Whether to return placeholder for missing images

    Returns:
        str: The full URL to the image or placeholder
    """
    if use_placeholder:
        return PLACEHOLDER_IMAGE_URL
    return f"{IMAGE_SERVER_URL}/{molecule_id}.png"


def get_priority_color(priority: str) -> str:
    """Get the color code for a given priority level."""
    return PRIORITY_COLORS.get(priority, '#6c757d')


def get_stability_color(stability: str) -> str:
    """Get the color code for a given stability status."""
    return STABILITY_COLORS.get(stability, '#6c757d')


def get_badge_color_name(priority: str) -> str:
    """Get Bootstrap color name for priority badge."""
    color_map = {
        'High': 'success',
        'Medium': 'warning',
        'Low': 'danger'
    }
    return color_map.get(priority, 'secondary')


def get_stability_badge_color_name(stability: str) -> str:
    """Get Bootstrap color name for stability badge."""
    color_map = {
        'Stable': 'success',
        'Borderline': 'warning',
        'Unstable': 'danger',
        'Not Tested': 'secondary'
    }
    return color_map.get(stability, 'secondary')


def create_badge(text: str, color: str = 'primary', className: str = '') -> dbc.Badge:
    """Create a Bootstrap badge component."""
    return dbc.Badge(text, color=color, className=className)


def create_priority_badge(priority: str, className: str = '') -> dbc.Badge:
    """Create a priority badge with appropriate color."""
    color = get_badge_color_name(priority)
    return create_badge(f"Priority: {priority}", color, className)


def create_stability_badge(stability: str, className: str = '') -> dbc.Badge:
    """Create a stability badge with appropriate color."""
    color = get_stability_badge_color_name(stability)
    return create_badge(f"Stability: {stability}", color, className)


def calculate_weighted_score(phase_idx: int, priority: str, stability: str) -> int:
    """
    Calculate weighted score for prioritization.

    Args:
        phase_idx: Index of current phase
        priority: Priority level (High/Medium/Low)
        stability: Stability status

    Returns:
        Weighted score as integer
    """
    phase_score = sum([PHASE_WEIGHTS[PHASES[i]] for i in range(phase_idx + 1)])
    priority_score = {'High': 3, 'Medium': 2, 'Low': 1}[priority]
    stability_score = {'Stable': 3, 'Borderline': 2, 'Unstable': 1, 'Not Tested': 2}[stability]

    return phase_score * priority_score * stability_score


def get_decision_recommendation(stability: str, stock_level: int, priority: str) -> str:
    """
    Generate decision recommendation based on stability, stock, and priority.

    Args:
        stability: Plasma stability status
        stock_level: Current stock level
        priority: Priority level

    Returns:
        Decision recommendation string
    """
    if stability == 'Unstable':
        return 'CONSIDER CANCELLATION'
    elif stability == 'Borderline' and priority == 'Low':
        return 'MONITOR CLOSELY'
    elif stock_level < 100:
        return 'REORDER IMMEDIATELY'
    elif stock_level < 200:
        return 'SCHEDULE REORDER'
    else:
        return 'CONTINUE'


def create_table_row(cells: list, row_class: str = '') -> html.Tr:
    """
    Create a table row with the given cells.

    Args:
        cells: List of cell contents (can be strings or components)
        row_class: Optional CSS class for the row

    Returns:
        html.Tr component
    """
    return html.Tr([html.Td(cell) if not isinstance(cell, html.Td) else cell for cell in cells], className=row_class)


def create_info_card_content(molecule_data: Dict[str, Any]) -> dbc.Card:
    """
    Create standardized basic info card for molecule display.

    Args:
        molecule_data: Dictionary containing molecule information

    Returns:
        dbc.Card component with molecule info
    """
    return dbc.Card([
        dbc.CardBody([
            html.H6(f"{molecule_data.get('description', 'N/A')}", className="card-title"),
            html.P([
                f"Phase: {molecule_data.get('phase', 'N/A')} | ",
                f"Stock: {molecule_data.get('stock', 'N/A')} units | ",
                f"Available: {molecule_data.get('next_available', 'N/A')}"
            ], className="mb-2"),
            dbc.Row([
                dbc.Col([
                    create_priority_badge(molecule_data.get('priority', 'Low'), className="me-1")
                ], width=6),
                dbc.Col([
                    create_stability_badge(molecule_data.get('stability', 'Not Tested'))
                ], width=6)
            ]),
            html.Hr(className="my-2") if molecule_data.get('recommendation') else None,
            dbc.Badge(
                molecule_data.get('recommendation', ''),
                color="danger" if 'CANCELLATION' in molecule_data.get('recommendation', '') else
                      "warning" if 'REORDER' in molecule_data.get('recommendation', '') else "info"
            ) if molecule_data.get('recommendation') else None
        ])
    ], color="light", className="h-100")


def determine_marker_color(stability: str, stock: int, priority: str) -> str:
    """
    Determine marker color based on stability, stock, and priority.

    Args:
        stability: Plasma stability status
        stock: Stock level
        priority: Priority level

    Returns:
        Color code for marker
    """
    if stability == 'Unstable':
        return '#dc3545'  # Red for unstable
    elif stock < 100:
        return '#fd7e14'  # Orange for low stock
    else:
        return get_priority_color(priority)
