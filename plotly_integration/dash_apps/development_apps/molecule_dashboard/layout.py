"""
Main layout for the Molecule Stability Dashboard
"""
import dash_bootstrap_components as dbc
import pandas as pd

from .components import (
    create_navbar,
    create_summary_cards,
    create_critical_decisions_panel,
    create_gantt_chart_card,
    create_molecules_table_card,
    create_legend_cards,
    create_detail_modal,
    create_comparison_modal,
    create_stores
)


def create_app_layout(df: pd.DataFrame) -> dbc.Container:
    """
    Create the main application layout.

    Args:
        df: DataFrame with molecule data

    Returns:
        dbc.Container with complete layout
    """
    return dbc.Container([
        # Store components for state management
        create_stores(),

        # Navigation Header
        create_navbar(),

        # Enhanced Overview Cards
        create_summary_cards(df),

        # Critical Decision Panel
        create_critical_decisions_panel(),

        # Enhanced Timeline
        create_gantt_chart_card(),

        # Enhanced Molecule Table
        create_molecules_table_card(),

        # Enhanced Phase Legend
        create_legend_cards(),

        # Enhanced Modal for detailed molecule analysis
        create_detail_modal(),

        # Comparison Modal
        create_comparison_modal()

    ], fluid=True)
