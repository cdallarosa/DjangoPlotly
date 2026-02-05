"""
Molecule Card Component
Creates DBC card layout for each molecule with image, plots, and table
"""

from dash import html
import dash_bootstrap_components as dbc
from typing import Dict, List

from .plots import create_chromatogram_plot, create_trend_plot, create_chromatogram_subplots
from .tables import create_results_table


def create_molecule_card(
    molecule_id: str,
    molecule_image_url: str,
    conditions_data: Dict[str, List[Dict]],
    channels: List[str],
    shading_options: List[str] = None,
    dropline_options: List[str] = None,
    show_percentages: bool = False,
    show_trend: bool = True,
    x_axis_range: List[float] = None,
    image_height: int = 350,
    plot_height: int = 500,
    plot_mode: str = 'overlay'
) -> dbc.Card:
    """
    Create a comprehensive card for one molecule showing:
    - Left column: Molecule image, trend plot (optional), summary table
    - Right column: Chromatogram plots (overlay or subplots mode)

    Args:
        molecule_id: Molecule identifier
        molecule_image_url: URL to molecule structure image
        conditions_data: Dict mapping condition name to list of sample data
                        Each sample: {day, timeseries_df, peak_areas}
        channels: List of channel names to plot
        shading_options: List of regions to shade (hmw, monomer, lmw)
        dropline_options: List of regions to show droplines (hmw, monomer, lmw)
        show_percentages: Whether to show percentages on plot
        show_trend: Whether to show stability trend plot
        x_axis_range: X-axis range [min, max] in minutes
        image_height: Molecule image height in pixels
        plot_height: Plot height in pixels
        plot_mode: Plot mode - 'overlay' (side-by-side) or 'subplots' (3×2 grid)

    Returns:
        dbc.Card component
    """
    if x_axis_range is None:
        x_axis_range = [4, 12]
    if shading_options is None:
        shading_options = []
    if dropline_options is None:
        dropline_options = []

    # Create chromatogram plots based on mode
    if plot_mode == 'subplots':
        # Create single 3×2 subplot grid
        condition_plots = [
            dbc.Col(
                create_chromatogram_subplots(
                    conditions_data=conditions_data,
                    channels=channels,
                    shading_options=shading_options,
                    dropline_options=dropline_options,
                    x_axis_range=x_axis_range,
                    plot_height=plot_height
                ),
                md=12
            )
        ]
    else:
        # Create individual condition plots (overlay mode)
        condition_plots = []
        for condition in sorted(conditions_data.keys()):
            samples = conditions_data[condition]
            plot = create_chromatogram_plot(
                condition_name=condition,
                sample_data=samples,
                channels=channels,
                shading_options=shading_options,
                dropline_options=dropline_options,
                x_axis_range=x_axis_range,
                plot_height=plot_height
            )
            condition_plots.append(
                dbc.Col(plot, md=6 if len(conditions_data) == 2 else 12)
            )

    # Create results table
    results_table = create_results_table(conditions_data)

    # Create trend plot (optional)
    trend_plot = create_trend_plot(molecule_id, conditions_data) if show_trend else None

    # Left column content (stacked vertically)
    left_column_items = [
        # Molecule image (larger)
        html.Div([
            html.Img(
                src=molecule_image_url,
                style={
                    'width': '100%',
                    'maxWidth': '350px',
                    'height': f'{image_height}px',
                    'objectFit': 'contain',
                    'borderRadius': '12px',
                    'border': '2px solid #e5e7eb',
                    'boxShadow': '0 4px 12px rgba(0,0,0,0.1)',
                    'backgroundColor': 'white'
                }
            )
        ], style={
            'display': 'flex',
            'justifyContent': 'center',
            'marginBottom': '12px'
        })
    ]

    # Add trend plot if enabled
    if show_trend and trend_plot:
        left_column_items.append(
            html.Div([
                html.H4(
                    "Stability Trend",
                    style={
                        'margin': '0 0 8px 0',
                        'color': '#374151',
                        'fontSize': '16px',
                        'fontWeight': '700',
                        'fontFamily': 'Arial, sans-serif'
                    }
                ),
                trend_plot
            ], style={'marginBottom': '12px'})
        )

    # Add results table
    left_column_items.append(
        html.Div([
            html.H4(
                "Change in Monomer by SEC",
                style={
                    'margin': '0 0 8px 0',
                    'color': '#374151',
                    'fontSize': '16px',
                    'fontWeight': '700',
                    'fontFamily': 'Arial, sans-serif'
                }
            ),
            results_table
        ])
    )

    # Build card with side-by-side layout
    card_content = dbc.Card(
        [
            dbc.CardBody([
                # Header with molecule ID
                html.Div([
                    html.H2(
                        molecule_id,
                        style={
                            'margin': '0',
                            'color': '#2563eb',
                            'fontSize': '28px',
                            'fontWeight': '800',
                            'fontFamily': 'Arial, sans-serif'
                        }
                    ),
                ], style={'marginBottom': '12px', 'borderBottom': '3px solid #2563eb', 'paddingBottom': '8px'}),

                # Main content: Side-by-side layout (matches PowerPoint: 30% / 70%)
                dbc.Row([
                    # Left column (30%): Image + Table + Trend
                    dbc.Col(
                        left_column_items,
                        md=4,
                        style={'padding': '10px', 'display': 'flex', 'flexDirection': 'column'}
                    ),

                    # Right column (70%): Chromatogram plots in sized container
                    dbc.Col([
                        html.Div(
                            children=[
                                html.Div(
                                    dbc.Row(condition_plots, className='g-0'),
                                    style={'height': '100%', 'width': '100%'}
                                )
                            ],
                            style={
                                'height': '600px',  # Fixed container height
                                'width': '100%',
                                'display': 'flex',
                                'flexDirection': 'column',
                                'justifyContent': 'stretch'
                            }
                        )
                    ], md=8, style={'padding': '6px'})
                ], style={'minHeight': '630px'})  # 600px plot + 30px padding
            ])
        ],
        style={
            'backgroundColor': 'white',
            'borderRadius': '16px',
            'boxShadow': '0 4px 20px rgba(0,0,0,0.12)',
            'border': '1px solid #e5e7eb',
            'marginBottom': '32px'
        }
    )

    return card_content


def create_error_card(molecule_id: str, error_message: str) -> dbc.Card:
    """
    Create an error card when molecule data cannot be processed

    Args:
        molecule_id: Molecule identifier
        error_message: Error description

    Returns:
        dbc.Card component with error message
    """
    return dbc.Card(
        dbc.CardBody([
            html.Div([
                html.I(className='fas fa-exclamation-triangle', style={
                    'fontSize': '32px',
                    'color': '#dc2626',
                    'marginBottom': '12px'
                }),
                html.H4(f"Error processing {molecule_id}", style={
                    'color': '#dc2626',
                    'fontWeight': '700',
                    'marginBottom': '8px'
                }),
                html.P(error_message, style={
                    'color': '#6b7280',
                    'fontSize': '14px'
                })
            ], style={'textAlign': 'center', 'padding': '32px'})
        ]),
        style={
            'backgroundColor': '#fee2e2',
            'borderRadius': '16px',
            'border': '2px solid #fca5a5',
            'marginBottom': '24px'
        }
    )
