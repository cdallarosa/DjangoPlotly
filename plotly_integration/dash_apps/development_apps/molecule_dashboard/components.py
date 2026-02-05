"""
UI Components for the Molecule Stability Dashboard
"""
from typing import List, Dict, Any
import dash_bootstrap_components as dbc
from dash import dcc, html, dash_table
import pandas as pd
from .config import (
    APP_TITLE, PHASE_COLORS, PHASE_WEIGHTS, CRITICAL_PHASES,
    STABILITY_COLORS, TABLE_PAGE_SIZE
)
from .utils.helpers import create_info_card_content


def create_navbar() -> dbc.NavbarSimple:
    """Create the application navigation bar."""
    return dbc.NavbarSimple(
        brand=APP_TITLE,
        brand_href="#",
        color="danger",  # Red to emphasize stability focus
        dark=True,
        className="mb-4"
    )


def create_summary_cards(df: pd.DataFrame) -> dbc.Row:
    """
    Create summary cards showing key metrics.

    Args:
        df: DataFrame with molecule data

    Returns:
        dbc.Row with summary cards
    """
    return dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Total Molecules", className="card-title"),
                    html.H2(len(df), className="text-primary")
                ])
            ], className="text-center")
        ], width=2),

        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Plasma Tested", className="card-title"),
                    html.H2(len(df[df['Plasma Stability'] != 'Not Tested']), className="text-info")
                ])
            ], className="text-center")
        ], width=2),

        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Stable", className="card-title"),
                    html.H2(len(df[df['Plasma Stability'] == 'Stable']), className="text-success")
                ])
            ], className="text-center")
        ], width=2),

        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Unstable", className="card-title"),
                    html.H2(len(df[df['Plasma Stability'] == 'Unstable']), className="text-danger")
                ])
            ], className="text-center")
        ], width=2),

        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Low Stock", className="card-title"),
                    html.H2(len(df[df['Stock Level'] < 200]), className="text-warning")
                ])
            ], className="text-center")
        ], width=2),

        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Cancel Consider", className="card-title"),
                    html.H2(len(df[df['Decision Recommendation'] == 'CONSIDER CANCELLATION']), className="text-danger")
                ])
            ], className="text-center")
        ], width=2)
    ], className="mb-4")


def create_critical_decisions_panel() -> dbc.Row:
    """Create the collapsible critical decisions panel."""
    return dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    dbc.Button([
                        html.I(className="fas fa-chevron-right me-2", id="critical-decisions-icon"),
                        html.Span("⚠️ Critical Decisions Required", className="text-danger fw-bold")
                    ],
                        id="critical-decisions-toggle",
                        color="link",
                        className="text-decoration-none p-0 d-flex align-items-center",
                        style={'border': 'none'}
                    ),
                    html.P("Molecules requiring immediate attention based on plasma stability",
                           className="mb-0 text-muted mt-1", style={'fontSize': '12px'})
                ]),
                dbc.Collapse(
                    dbc.CardBody([
                        html.Div(id='critical-decisions')
                    ]),
                    id="critical-decisions-collapse",
                    is_open=False  # Collapsed by default
                )
            ], color="danger", outline=True)
        ], width=12)
    ], className="mb-4")


def create_gantt_chart_card() -> dbc.Row:
    """Create the Gantt chart card with loading wrapper and sorting controls."""
    return dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.Div([
                        html.Div([
                            html.H4("Molecule Timeline - Past 1 Month & Future 1 Month", className="mb-0"),
                            html.P("🟢 Green Border = High Priority | 🟡 Yellow = Medium | 🟠 Orange = Low Priority",
                                   className="mb-0 text-muted", style={'fontSize': '12px'})
                        ], style={'flex': '1'}),
                        html.Div([
                            html.Label("Sort by:", className="me-2 text-muted", style={'fontSize': '14px'}),
                            dbc.ButtonGroup([
                                dbc.Button("Most Recent", id="sort-date", color="primary", size="sm", active=True),
                                dbc.Button("Project ID", id="sort-project-id", color="secondary", size="sm")
                            ])
                        ], style={'display': 'flex', 'alignItems': 'center'})
                    ], style={'display': 'flex', 'justifyContent': 'space-between', 'alignItems': 'center'})
                ]),
                dbc.CardBody([
                    dcc.Loading(
                        id="loading-gantt",
                        type="default",
                        children=[
                            dcc.Graph(
                                id='gantt-chart',
                                config={'displayModeBar': True},
                                style={'height': '1000px'},
                                clickData=None
                            )
                        ]
                    )
                ])
            ])
        ], width=12)
    ], className="mb-4")


def create_molecules_table_card() -> dbc.Row:
    """Create the molecules data table card."""
    return dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H4("Molecule Details - Priority Sorted", className="mb-0"),
                    dbc.ButtonGroup([
                        dbc.Button("Sort by Priority", id="sort-priority", color="primary", size="sm"),
                        dbc.Button("Sort by Stability", id="sort-stability", color="danger", size="sm"),
                        dbc.Button("Sort by Stock", id="sort-stock", color="warning", size="sm")
                    ], className="float-right")
                ]),
                dbc.CardBody([
                    dcc.Loading(
                        id="loading-table",
                        type="default",
                        children=[
                            dash_table.DataTable(
                                id='molecules-table',
                                columns=[
                                    {'name': 'Image', 'id': 'Image', 'presentation': 'markdown'},
                                    {'name': 'Molecule ID', 'id': 'Molecule ID'},
                                    {'name': 'Description', 'id': 'Description'},
                                    {'name': 'Priority', 'id': 'Priority'},
                                    {'name': 'Phase', 'id': 'Current Phase'},
                                    {'name': 'Plasma Stability', 'id': 'Plasma Stability'},
                                    {'name': 'Stock Level', 'id': 'Stock Level', 'type': 'numeric'},
                                    {'name': 'Availability', 'id': 'Availability Status'},
                                    {'name': 'Decision', 'id': 'Decision Recommendation'},
                                    {'name': 'Next Available', 'id': 'Next Available'}
                                ],
                                data=[],  # Will be populated by callback
                                style_cell={
                                    'textAlign': 'left',
                                    'padding': '10px',
                                    'whiteSpace': 'normal',
                                    'height': 'auto',
                                    'fontFamily': 'Arial, sans-serif',
                                    'fontSize': '11px'
                                },
                                style_header={
                                    'backgroundColor': '#495057',
                                    'color': 'white',
                                    'fontWeight': 'bold',
                                    'fontSize': '12px'
                                },
                                style_data={
                                    'whiteSpace': 'normal',
                                    'height': 'auto',
                                    'lineHeight': '60px'
                                },
                                style_data_conditional=get_table_conditional_styles(),
                                markdown_options={'html': True},
                                css=[{
                                    'selector': 'img',
                                    'rule': 'max-width: 60px; height: auto; vertical-align: middle; border: 2px solid #ddd; border-radius: 8px; cursor: pointer; box-shadow: 0 2px 4px rgba(0,0,0,0.1);'
                                }],
                                sort_action="native",
                                filter_action="native",
                                page_size=TABLE_PAGE_SIZE
                            )
                        ]
                    )
                ])
            ])
        ], width=12)
    ], className="mb-4")


def get_table_conditional_styles() -> List[Dict[str, Any]]:
    """
    Get conditional styling for the data table.

    Returns:
        List of conditional style dictionaries
    """
    return [
        # Image column
        {
            'if': {'column_id': 'Image'},
            'textAlign': 'center',
            'width': '80px'
        },
        # Priority colors
        {
            'if': {'filter_query': '{Priority} = High'},
            'backgroundColor': '#d4edda',
            'border': '2px solid #28a745'
        },
        {
            'if': {'filter_query': '{Priority} = Medium'},
            'backgroundColor': '#fff3cd',
            'border': '2px solid #ffc107'
        },
        {
            'if': {'filter_query': '{Priority} = Low'},
            'backgroundColor': '#fdeaa7',
            'border': '2px solid #fd7e14'
        },
        # Stability status colors
        {
            'if': {'filter_query': '{Plasma Stability} = Unstable'},
            'backgroundColor': '#f8d7da',
            'color': '#721c24'
        },
        {
            'if': {'filter_query': '{Plasma Stability} = Borderline'},
            'backgroundColor': '#fff3cd',
            'color': '#856404'
        },
        {
            'if': {'filter_query': '{Plasma Stability} = Stable'},
            'backgroundColor': '#d4edda',
            'color': '#155724'
        },
        # Stock level alerts
        {
            'if': {'filter_query': '{Stock Level} < 100'},
            'backgroundColor': '#f8d7da'
        },
        {
            'if': {'filter_query': '{Stock Level} < 200 && {Stock Level} >= 100'},
            'backgroundColor': '#fff3cd'
        },
        # Decision recommendations
        {
            'if': {'filter_query': '{Decision Recommendation} = "CONSIDER CANCELLATION"'},
            'backgroundColor': '#f8d7da',
            'fontWeight': 'bold',
            'color': '#721c24'
        }
    ]


def create_legend_cards() -> dbc.Row:
    """Create legend cards for phases and stability status."""
    return dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H5("Phase Legend - Weighted Importance", className="mb-0")
                ]),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            dbc.Badge(
                                f"{phase} (Weight: {PHASE_WEIGHTS[phase]}, 5 days)",
                                color="light",
                                text_color="dark",
                                style={
                                    'backgroundColor': color,
                                    'marginRight': '10px',
                                    'marginBottom': '5px',
                                    'border': '3px solid red' if phase in CRITICAL_PHASES else 'none'
                                }
                            ) for phase, color in PHASE_COLORS.items()
                        ])
                    ])
                ])
            ])
        ], width=6),

        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H5("Stability Status Legend", className="mb-0")
                ]),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            dbc.Badge(
                                status,
                                color="light",
                                text_color="dark",
                                style={
                                    'backgroundColor': color,
                                    'marginRight': '10px',
                                    'marginBottom': '5px'
                                }
                            ) for status, color in STABILITY_COLORS.items()
                        ])
                    ])
                ])
            ])
        ], width=6)
    ], className="mb-4")


def create_detail_modal() -> dbc.Modal:
    """Create the molecule detail modal."""
    return dbc.Modal([
        dbc.ModalHeader([
            dbc.ModalTitle(id="modal-title"),
            html.Div([
                dbc.Button("Compare", id="add-to-compare", color="info", size="sm", className="me-2"),
                dbc.Button("Close", id="close-modal", color="secondary", size="sm")
            ], className="d-flex")
        ], className="d-flex justify-content-between align-items-center"),
        dbc.ModalBody([
            dbc.Row([
                dbc.Col([
                    html.Img(id='modal-image', style={'width': '100%', 'height': 'auto', 'max-height': '200px', 'object-fit': 'contain'}),
                ], width=4),
                dbc.Col([
                    html.Div(id='modal-basic-info')
                ], width=8)
            ], className="mb-3"),
            html.Hr(),
            dbc.Tabs([
                dbc.Tab(label="Critical Quality Attributes", tab_id="cqa-tab"),
                dbc.Tab(label="Plasma Stability", tab_id="plasma-tab"),
                dbc.Tab(label="Analytical Methods", tab_id="methods-tab"),
                dbc.Tab(label="Batch Analysis", tab_id="batch-tab"),
                dbc.Tab(label="Formulation", tab_id="formulation-tab")
            ], id="modal-tabs", active_tab="cqa-tab"),
            html.Div(id="modal-tab-content", className="mt-3")
        ], style={'max-height': '70vh', 'overflow-y': 'auto'}),
        dbc.ModalFooter([
            html.Div(id='selected-molecules-display', className="me-auto"),
            dbc.Button("Clear Comparison", id="clear-compare", color="warning", size="sm", className="me-2"),
            dbc.Button("View Comparison", id="view-compare", color="success", size="sm", className="me-2", disabled=True)
        ])
    ], id="image-modal", size="xl", is_open=False)


def create_comparison_modal() -> dbc.Modal:
    """Create the molecule comparison modal."""
    return dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Molecule Comparison")),
        dbc.ModalBody([
            html.Div(id='comparison-content')
        ], style={'max-height': '80vh', 'overflow-y': 'auto'}),
        dbc.ModalFooter([
            dbc.Button("Close", id="close-comparison", color="secondary")
        ])
    ], id="comparison-modal", size="xl", is_open=False)


def create_stores() -> html.Div:
    """
    Create dcc.Store components for state management.

    Returns:
        Div containing all store components
    """
    return html.Div([
        dcc.Store(id='comparison-store', data=[]),
        dcc.Store(id='current-molecule-store', data={}),
        dcc.Store(id='molecules-data-store', data={}),
        dcc.Store(id='gantt-sort-order', data='date')  # Default sort by date
    ])
