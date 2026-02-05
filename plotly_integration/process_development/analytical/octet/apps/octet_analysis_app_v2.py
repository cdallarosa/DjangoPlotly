"""
Octet Analysis App V2 - Modernized with DBC Components

Report-first interface with experiment selection via DataTable.
Supports filtering by group, assay type, date range, and search.
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
from django_plotly_dash import DjangoDash
import dash
from dash import dcc, html, Input, Output, State, dash_table, Patch
import dash_bootstrap_components as dbc
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging

from plotly_integration.models import (
    OctetExperiment,
    OctetSensorData,
    OctetStepData,
    OctetTimeSeriesData,
    OctetStepSequence,
    OctetAnalysisTemplate,
)

# Import analysis system
from plotly_integration.process_development.analytical.octet.analysis import (
    AnalysisManager,
    AnalysisTemplateManager
)

# Logging Configuration
logging.basicConfig(filename='app_logs.log', level=logging.DEBUG,
                    format='%(asctime)s - %(levelname)s - %(message)s')

# Initialize the Dash app with Bootstrap theme
app = DjangoDash('OctetAnalysisAppV2', external_stylesheets=[dbc.themes.BOOTSTRAP])

# Color palette for 16+ sensors
SENSOR_COLORS = [
    '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b',
    '#e377c2', '#7f7f7f', '#bcbd22', '#17becf', '#aec7e8', '#ffbb78',
    '#98df8a', '#ff9896', '#c5b0d5', '#c49c94', '#f7b6d2', '#c7c7c7'
]

# App Layout
app.layout = html.Div([
    # Data Stores
    dcc.Store(id='selected-experiment', data=None),
    dcc.Store(id='experiment-list-store', data=[]),
    dcc.Store(id='plot-settings-store', data={}),

    # Analysis State Stores
    dcc.Store(id='analysis-state', data={
        'selected_analysis_type': None,
        'selected_template_id': None,
        'current_parameters': {},
        'analysis_results': None
    }),

    # Hidden components for removed sensor selection (maintain callback compatibility)
    html.Div([
        dcc.RadioItems(id='sensor-selection-mode', value='all', style={'display': 'none'}),
        dcc.Dropdown(id='specific-sensor-selector', multi=True, style={'display': 'none'})
    ], style={'display': 'none'}),

    # Load once interval
    dcc.Interval(id="load-once", interval=1000, n_intervals=0, max_intervals=1),

    # Experiment Selection Modal
    dbc.Modal(
        id="experiment-modal",
        size="xl",
        is_open=False,
        children=[
            dbc.ModalHeader(
                dbc.ModalTitle([
                    html.I(className="bi bi-file-earmark-bar-graph me-2"),
                    "Select Octet Experiment"
                ], style={"color": "#0056b3"})
            ),
            dbc.ModalBody([
                # Filter Controls
                dbc.Row([
                    dbc.Col([
                        html.Label("Group:", style={'fontWeight': '600', 'marginBottom': '5px'}),
                        dcc.Dropdown(
                            id='filter-group',
                            options=[
                                {'label': 'All Groups', 'value': 'all'},
                                {'label': 'Process Development (PD)', 'value': 'PD'},
                                {'label': 'Protein Engineering (PE)', 'value': 'PE'},
                                {'label': 'Cell Science (CLD)', 'value': 'CLD'},
                                {'label': 'IO', 'value': 'IO'}
                            ],
                            value='all',
                            clearable=False
                        )
                    ], md=3),
                    dbc.Col([
                        html.Label("Assay Type:", style={'fontWeight': '600', 'marginBottom': '5px'}),
                        dcc.Dropdown(
                            id='filter-assay-type',
                            options=[
                                {'label': 'All Assay Types', 'value': 'all'},
                                {'label': 'Asymmetric', 'value': 'Asymmetric'},
                                {'label': 'Binding Kinetics', 'value': 'Binding Kinetics'},
                                {'label': 'HCP', 'value': 'HCP'},
                                {'label': 'Octet Titer', 'value': 'Octet Titer'}
                            ],
                            value='all',
                            clearable=False
                        )
                    ], md=3),
                    dbc.Col([
                        html.Label("Date Range (days):", style={'fontWeight': '600', 'marginBottom': '5px'}),
                        dcc.Dropdown(
                            id='filter-date-range',
                            options=[
                                {'label': 'All Time', 'value': 'all'},
                                {'label': 'Last 7 days', 'value': '7'},
                                {'label': 'Last 30 days', 'value': '30'},
                                {'label': 'Last 90 days', 'value': '90'},
                                {'label': 'Last 365 days', 'value': '365'}
                            ],
                            value='all',
                            clearable=False
                        )
                    ], md=3),
                    dbc.Col([
                        html.Label("Search:", style={'fontWeight': '600', 'marginBottom': '5px'}),
                        dbc.Input(
                            id='filter-search',
                            type='text',
                            placeholder='Search experiments...',
                            debounce=True
                        )
                    ], md=3)
                ], className="mb-3"),

                # Experiment Table
                html.Div(
                    style={'height': '500px', 'overflowY': 'auto'},
                    children=[
                        dash_table.DataTable(
                            id='experiment-selection-table',
                            columns=[
                                {"name": "ID", "id": "id"},
                                {"name": "Experiment Name", "id": "experiment_name"},
                                {"name": "Group", "id": "group"},
                                {"name": "Assay Type", "id": "assay_type"},
                                {"name": "Type", "id": "experiment_type"},
                                {"name": "Date", "id": "start_datetime"},
                                {"name": "Temp (°C)", "id": "temperature"},
                                {"name": "Sensors", "id": "sensor_count"},
                            ],
                            data=[],
                            row_selectable="single",
                            selected_rows=[],
                            filter_action="native",
                            sort_action="native",
                            page_action="native",
                            page_size=15,
                            fixed_rows={'headers': True},
                            style_table={
                                'overflowY': 'auto',
                                'overflowX': 'auto',
                                'borderRadius': '5px'
                            },
                            style_cell={
                                'textAlign': 'center',
                                'padding': '12px',
                                'fontSize': '14px',
                                'fontFamily': 'system-ui, -apple-system, sans-serif'
                            },
                            style_header={
                                'backgroundColor': '#f8f9fa',
                                'fontWeight': '600',
                                'borderBottom': '2px solid #dee2e6'
                            },
                            style_data={
                                'borderBottom': '1px solid #dee2e6'
                            },
                            style_data_conditional=[
                                {
                                    'if': {'row_index': 'odd'},
                                    'backgroundColor': '#f8f9fa'
                                },
                                {
                                    'if': {'state': 'selected'},
                                    'backgroundColor': '#e3f2fd',
                                    'border': '1px solid #0056b3'
                                }
                            ]
                        )
                    ]
                )
            ]),
            dbc.ModalFooter([
                dbc.Button("Cancel", id="cancel-experiment-btn", color="secondary", className="me-2"),
                dbc.Button("Select Experiment", id="confirm-experiment-btn", color="primary")
            ])
        ]
    ),

    # Experiment Details Modal
    dbc.Modal(
        id="details-modal",
        size="xl",
        is_open=False,
        children=[
            dbc.ModalHeader(
                dbc.ModalTitle("Experiment Details", style={"color": "#0056b3"})
            ),
            dbc.ModalBody([
                dbc.Tabs(
                    id="details-tabs",
                    active_tab="tab-info",
                    children=[
                        dbc.Tab(label="Info", tab_id="tab-info", children=[
                            html.Div(id='experiment-info-content', style={'padding': '20px'})
                        ]),
                        dbc.Tab(label="Sensor Layout", tab_id="tab-sensors", children=[
                            html.Div(id='sensor-layout-content', style={'padding': '20px'})
                        ]),
                        dbc.Tab(label="Step Sequence", tab_id="tab-steps", children=[
                            html.Div(id='step-sequence-content', style={'padding': '20px'})
                        ])
                    ]
                )
            ]),
            dbc.ModalFooter([
                dbc.Button("Close", id="close-details-btn", color="secondary")
            ])
        ]
    ),

    # Save Template Modal
    dbc.Modal(
        id="save-template-modal",
        size="md",
        is_open=False,
        children=[
            dbc.ModalHeader(
                dbc.ModalTitle([
                    html.I(className="bi bi-save me-2"),
                    "Save Analysis Template"
                ], style={"color": "#0056b3"})
            ),
            dbc.ModalBody([
                html.Div([
                    html.Label("Template Name:", style={'fontWeight': '600', 'marginBottom': '5px'}),
                    dbc.Input(
                        id='template-name-input',
                        type='text',
                        placeholder='Enter template name...',
                        style={'marginBottom': '15px'}
                    ),
                    html.Label("Description (optional):", style={'fontWeight': '600', 'marginBottom': '5px'}),
                    dbc.Textarea(
                        id='template-description-input',
                        placeholder='Enter description...',
                        style={'marginBottom': '15px'},
                        rows=3
                    ),
                    dbc.Checkbox(
                        id='template-set-default-checkbox',
                        label='Set as default template for this analysis type',
                        value=False
                    )
                ])
            ]),
            dbc.ModalFooter([
                html.Div(id='save-template-status', style={'flex': '1', 'textAlign': 'left'}),
                dbc.Button("Cancel", id="cancel-save-template-btn", color="secondary", className="me-2"),
                dbc.Button([
                    html.I(className="bi bi-save me-2"),
                    "Save Template"
                ], id="confirm-save-template-btn", color="success")
            ])
        ]
    ),

    # Top Toolbar
    html.Div(
        style={
            'display': 'flex',
            'justifyContent': 'space-between',
            'alignItems': 'center',
            'padding': '15px 20px',
            'backgroundColor': '#f8f9fa',
            'borderBottom': '1px solid #dee2e6',
            'gap': '10px'
        },
        children=[
            # Left side - Select Experiment button
            html.Div([
                dbc.Button([
                    html.I(className="bi bi-file-earmark-bar-graph me-2"),
                    "Select Experiment"
                ], id="select-experiment-btn", color="primary", size="sm"),
                html.Div([
                    html.Span("Current Experiment: ", style={'fontWeight': '600', 'color': '#495057'}),
                    html.Span("No experiment selected", id="current-experiment-text", style={'color': '#6c757d'})
                ], style={'marginLeft': '20px', 'fontSize': '14px'})
            ], style={'display': 'flex', 'gap': '10px', 'alignItems': 'center'}),

            # Right side - Action buttons
            html.Div([
                dbc.Button([
                    html.I(className="bi bi-info-circle me-2"),
                    "View Assay Details"
                ], id="view-details-btn", color="info", size="sm", className="me-2"),
                dbc.Button([
                    html.I(className="bi bi-download me-2"),
                    "Export Data"
                ], id="export-data-btn", color="secondary", size="sm")
            ], style={'display': 'flex', 'gap': '10px'})
        ]
    ),

    # Status messages
    html.Div(id="status-message", style={
        'padding': '15px',
        'margin': '10px 20px',
        'borderRadius': '5px',
        'display': 'none',
        'fontSize': '14px',
        'fontWeight': '500',
        'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'
    }),

    # Main Content Area
    html.Div(
        style={
            'padding': '20px',
            'backgroundColor': '#f5f5f5',
            'minHeight': 'calc(100vh - 200px)'
        },
        children=[
            dbc.Tabs(
                id="main-tabs",
                active_tab="tab-binding-curves",
                children=[
                    # Binding Curves & Analysis Tab (Merged)
                    dbc.Tab(
                        label="📈 Binding Curves & Analysis",
                        tab_id="tab-binding-curves",
                        children=[
                            html.Div([
                                # Top Row: Plot and Settings
                                dbc.Row([
                                    # Plot area (left side)
                                    dbc.Col([
                                        dbc.Card([
                                            dbc.CardHeader([
                                                html.H4("Binding Curves", className="mb-0", style={'color': '#0056b3'})
                                            ]),
                                            dbc.CardBody([
                                                dcc.Graph(id='binding-curves-graph', style={'height': '600px'})
                                            ])
                                        ])
                                    ], md=7),

                                    # Right side: Tabbed Settings Sidebar
                                    dbc.Col([
                                        # Single Card with Tabs for easy switching
                                        dbc.Card([
                                            dbc.CardHeader([
                                                html.H5("Settings", className="mb-0", style={'color': '#0056b3'})
                                            ]),
                                            dbc.CardBody([
                                                dbc.Tabs(
                                                    id="settings-tabs",
                                                    active_tab="tab-plot",
                                                    children=[
                                                        # Plot Settings Tab
                                                        dbc.Tab(
                                                            label="📊 Plot",
                                                            tab_id="tab-plot",
                                                            children=[
                                                                html.Div([
                                                                    html.Label("View Mode:", style={'fontWeight': '600', 'marginBottom': '10px', 'marginTop': '15px'}),
                                                                    dcc.RadioItems(
                                                                        id='view-mode',
                                                                        options=[
                                                                            {'label': ' Individual Step', 'value': 'step'},
                                                                            {'label': ' Full Process', 'value': 'full'}
                                                                        ],
                                                                        value='full',
                                                                        labelStyle={'display': 'block', 'marginBottom': '10px'}
                                                                    ),

                                                                    html.Hr(),

                                                                    html.Div(
                                                                        id='step-selector-div',
                                                                        children=[
                                                                            html.Label("Step Selection:", style={'fontWeight': '600', 'marginBottom': '10px'}),
                                                                            dcc.Dropdown(
                                                                                id='step-selector',
                                                                                placeholder="Select step...",
                                                                                style={'marginBottom': '20px'}
                                                                            ),
                                                                        ]
                                                                    ),

                                                                    html.Hr(),

                                                                    html.Label("Plot Options:", style={'fontWeight': '600', 'marginBottom': '10px'}),
                                                                    dcc.Checklist(
                                                                        id='plot-options',
                                                                        options=[
                                                                            {'label': ' Show Grid', 'value': 'grid'},
                                                                            {'label': ' Show Legend', 'value': 'legend'},
                                                                            {'label': ' Normalize Baseline', 'value': 'normalize'},
                                                                            {'label': ' Show Step Labels', 'value': 'step_labels'}
                                                                        ],
                                                                        value=['grid', 'legend', 'step_labels'],
                                                                        labelStyle={'display': 'block', 'marginBottom': '8px'}
                                                                    ),

                                                                    html.Hr(),

                                                                    html.Div(
                                                                        id='start-step-selector-div',
                                                                        style={'display': 'none'},
                                                                        children=[
                                                                            html.Label("Start from Step:", style={'fontWeight': '600', 'marginBottom': '10px'}),
                                                                            dcc.Dropdown(
                                                                                id='start-step-selector',
                                                                                placeholder="Show all steps",
                                                                                clearable=True,
                                                                                style={'marginBottom': '10px'}
                                                                            ),
                                                                            html.Small("Select a step to show process from that point onwards",
                                                                                      style={'color': '#6c757d', 'fontStyle': 'italic'})
                                                                        ]
                                                                    )
                                                                ], style={'padding': '10px'})
                                                            ]
                                                        ),

                                                        # Analysis Configuration Tab
                                                        dbc.Tab(
                                                            label="🔬 Analysis",
                                                            tab_id="tab-analysis",
                                                            children=[
                                                                html.Div([
                                                                    # Analysis Type Selector (always visible)
                                                                    html.Label("Analysis Type:", style={'fontWeight': '600', 'marginBottom': '10px', 'marginTop': '15px'}),
                                                                    dcc.Dropdown(
                                                                        id='analysis-type-selector',
                                                                        placeholder="Select analysis type...",
                                                                        style={'marginBottom': '20px'}
                                                                    ),

                                                                    # Template Selector (always visible)
                                                                    html.Label("Template:", style={'fontWeight': '600', 'marginBottom': '10px'}),
                                                                    dcc.Dropdown(
                                                                        id='analysis-template-selector',
                                                                        placeholder="Select template or use defaults...",
                                                                        clearable=True,
                                                                        style={'marginBottom': '20px'}
                                                                    ),

                                                                    # Run Analysis Button (always visible)
                                                                    dbc.Button([
                                                                        html.I(className="bi bi-play-circle me-2"),
                                                                        "Run Analysis"
                                                                    ], id="run-analysis-btn", color="primary", className="w-100 mb-3"),

                                                                    # Collapsible Parameters Section (collapsed by default)
                                                                    dbc.Button([
                                                                        html.I(id='analysis-config-icon', className="bi bi-chevron-right me-2"),
                                                                        "Parameters"
                                                                    ], id="toggle-analysis-config", color="link", className="text-decoration-none p-0 mb-2", style={'fontWeight': '600'}),

                                                                    dbc.Collapse(
                                                                        html.Div([
                                                                            html.Hr(),

                                                                            # Parameters Panel
                                                                            html.Div(
                                                                                id='analysis-parameters-panel',
                                                                                children=[
                                                                                    dbc.Alert(
                                                                                        "Select an analysis type to see parameters",
                                                                                        color="info"
                                                                                    )
                                                                                ],
                                                                                style={'marginBottom': '20px', 'maxHeight': '300px', 'overflowY': 'auto'}
                                                                            ),

                                                                            # Save Template Button (inside collapsible)
                                                                            dbc.Button([
                                                                                html.I(className="bi bi-save me-2"),
                                                                                "Save as Template"
                                                                            ], id="save-template-btn", color="success", className="w-100 mt-2")
                                                                        ]),
                                                                        id="analysis-parameters-collapse",
                                                                        is_open=False  # Collapsed by default
                                                                    ),

                                                                    # Status messages
                                                                    html.Div(id='analysis-status-message', style={'marginTop': '15px'})
                                                                ], style={'padding': '10px'})
                                                            ]
                                                        )
                                                    ]
                                                )
                                            ])
                                        ])
                                    ], md=5)
                                ], className="mb-4"),

                                # Bottom Row: Analysis Results (full width)
                                dbc.Row([
                                    dbc.Col([
                                        dbc.Card([
                                            dbc.CardHeader([
                                                html.H5("Analysis Results", className="mb-0", style={'color': '#0056b3'})
                                            ]),
                                            dbc.CardBody([
                                                html.Div(
                                                    id='analysis-results-container',
                                                    children=[
                                                        dbc.Alert(
                                                            [
                                                                html.I(className="bi bi-info-circle me-2"),
                                                                "Configure analysis settings and click 'Run Analysis' to see results"
                                                            ],
                                                            color="light"
                                                        )
                                                    ]
                                                )
                                            ])
                                        ])
                                    ], md=12)
                                ], className="mb-4")
                            ], style={'marginTop': '20px'})
                        ]
                    ),

                    # Standards Tab
                    dbc.Tab(
                        label="📊 Standards",
                        tab_id="tab-standards",
                        children=[
                            html.Div([
                                dbc.Card([
                                    dbc.CardHeader([
                                        html.H5("Standard Curves", className="mb-0", style={'color': '#0056b3'})
                                    ]),
                                    dbc.CardBody([
                                        html.Div(
                                            id='standards-display-container',
                                            children=[
                                                dbc.Alert(
                                                    [
                                                        html.I(className="bi bi-info-circle me-2"),
                                                        "Run an analysis to generate standard curves"
                                                    ],
                                                    color="light"
                                                )
                                            ]
                                        )
                                    ])
                                ])
                            ], style={'padding': '20px'})
                        ]
                    )
                ]
            )
        ]
    )
])


# ==================== CALLBACKS ====================

# Auto-open Experiment Selection Modal on Page Load if No Experiment Selected
@app.callback(
    Output("experiment-modal", "is_open", allow_duplicate=True),
    [Input("load-once", "n_intervals")],
    [State("selected-experiment", "data")],
    prevent_initial_call='initial_duplicate'
)
def auto_open_experiment_modal(n_intervals, selected_experiment):
    """Automatically open the experiment selection modal if no experiment is selected"""
    # Only open if no experiment is selected
    if selected_experiment is None:
        logging.info("No experiment selected - auto-opening experiment selection modal")
        return True
    return False


# Open/Close Experiment Selection Modal
@app.callback(
    Output("experiment-modal", "is_open"),
    [Input("select-experiment-btn", "n_clicks"),
     Input("cancel-experiment-btn", "n_clicks"),
     Input("confirm-experiment-btn", "n_clicks")],
    [State("experiment-modal", "is_open")],
    prevent_initial_call=True
)
def toggle_experiment_modal(select_clicks, cancel_clicks, confirm_clicks, is_open):
    # Simply toggle the modal state - this works without context checking
    # If any button is clicked, we toggle the modal
    return not is_open


# Populate Experiment Table
@app.callback(
    Output("experiment-selection-table", "data"),
    [Input("experiment-modal", "is_open"),
     Input("filter-group", "value"),
     Input("filter-assay-type", "value"),
     Input("filter-date-range", "value"),
     Input("filter-search", "value")],
    prevent_initial_call=True
)
def populate_experiment_table(is_open, group_filter, assay_filter, date_filter, search_text):
    """Populate experiment table with filtering"""
    if not is_open:
        return dash.no_update

    try:
        # Start with all experiments
        experiments = OctetExperiment.objects.all()

        # Apply group filter
        if group_filter and group_filter != 'all':
            experiments = experiments.filter(group=group_filter)

        # Apply assay type filter
        if assay_filter and assay_filter != 'all':
            experiments = experiments.filter(assay_type=assay_filter)

        # Apply date range filter
        if date_filter and date_filter != 'all':
            days = int(date_filter)
            cutoff_date = datetime.now() - timedelta(days=days)
            experiments = experiments.filter(start_datetime__gte=cutoff_date)

        # Apply search filter
        if search_text:
            experiments = experiments.filter(experiment_name__icontains=search_text)

        # Order by most recent first
        experiments = experiments.order_by('-start_datetime')

        # Build table data
        table_data = []
        for exp in experiments:
            # Get sensor count
            sensor_count = OctetSensorData.objects.filter(experiment=exp).count()

            table_data.append({
                "id": exp.id,
                "experiment_name": exp.experiment_name,
                "group": exp.group or 'Unknown',
                "assay_type": exp.assay_type or 'Unknown',
                "experiment_type": f"{exp.experiment_type} ({exp.experiment_subtype})" if exp.experiment_subtype else exp.experiment_type,
                "start_datetime": exp.start_datetime.strftime("%Y-%m-%d %H:%M") if exp.start_datetime else "",
                "temperature": f"{exp.temperature:.1f}" if exp.temperature else "",
                "sensor_count": sensor_count
            })

        return table_data

    except Exception as e:
        logging.error(f"Error populating experiment table: {e}")
        return []


# Store Selected Experiment
@app.callback(
    Output("selected-experiment", "data"),
    [Input("confirm-experiment-btn", "n_clicks")],
    [State("experiment-selection-table", "selected_rows"),
     State("experiment-selection-table", "data")],
    prevent_initial_call=True
)
def store_selected_experiment(confirm_clicks, selected_rows, table_data):
    """Store the selected experiment ID"""
    if not confirm_clicks or not selected_rows or not table_data:
        return dash.no_update

    selected_row = table_data[selected_rows[0]]
    return selected_row["id"]


# Update Current Experiment Text
@app.callback(
    Output("current-experiment-text", "children"),
    [Input("selected-experiment", "data")],
    prevent_initial_call=True
)
def update_current_experiment_text(experiment_id):
    """Update the current experiment display text"""
    if not experiment_id:
        return "No experiment selected"

    try:
        experiment = OctetExperiment.objects.get(id=experiment_id)
        return f"{experiment.experiment_name} (ID: {experiment_id})"
    except OctetExperiment.DoesNotExist:
        return f"Experiment ID {experiment_id} not found"


# Populate Step Selector
@app.callback(
    Output("step-selector", "options"),
    [Input("selected-experiment", "data")],
    prevent_initial_call=True
)
def populate_step_selector(experiment_id):
    """Populate step dropdown from ACTUAL step data (not just step sequence)"""
    if not experiment_id:
        return []

    try:
        experiment = OctetExperiment.objects.get(id=experiment_id)

        # Get unique step numbers and names from OctetStepData (actual recorded data)
        # This ensures we show all steps that actually have data
        step_data = OctetStepData.objects.filter(
            sensor__experiment=experiment
        ).values('step_number', 'step_name').distinct().order_by('step_number')

        options = [
            {'label': f"Step {step['step_number']}: {step['step_name']}", 'value': step['step_number']}
            for step in step_data
        ]

        return options

    except Exception as e:
        logging.error(f"Error populating step selector: {e}")
        return []


# Set default step selection (Association)
@app.callback(
    Output("step-selector", "value"),
    [Input("step-selector", "options")],
    prevent_initial_call=True
)
def set_default_step(options):
    """Set default step to Association if available"""
    if not options:
        return None

    # Try to find "Association" step
    for opt in options:
        if 'association' in opt['label'].lower():
            return opt['value']

    # Otherwise return first option
    return options[0]['value'] if options else None


# Populate Specific Sensor Selector
@app.callback(
    Output("specific-sensor-selector", "options"),
    [Input("selected-experiment", "data")],
    prevent_initial_call=True
)
def populate_sensor_selector(experiment_id):
    """Populate sensor dropdown with all sensors from experiment"""
    if not experiment_id:
        return []

    try:
        experiment = OctetExperiment.objects.get(id=experiment_id)
        sensors = OctetSensorData.objects.filter(experiment=experiment).order_by('sensor_location')

        options = [
            {'label': f"{sensor.sensor_location} - {sensor.sample_id}", 'value': sensor.sensor_location}
            for sensor in sensors
        ]

        return options

    except Exception as e:
        logging.error(f"Error populating sensor selector: {e}")
        return []


# Show/Hide Specific Sensor Selector
@app.callback(
    Output("specific-sensor-selector-div", "style"),
    [Input("sensor-selection-mode", "value")]
)
def toggle_sensor_selector(mode):
    """Show specific sensor selector when mode is 'specific'"""
    if mode == 'specific':
        return {'display': 'block', 'marginTop': '10px'}
    return {'display': 'none'}


# Show/Hide Step Selector based on View Mode
@app.callback(
    Output("step-selector-div", "style"),
    [Input("view-mode", "value")]
)
def toggle_step_selector(view_mode):
    """Show step selector only in Individual Step mode"""
    if view_mode == 'step':
        return {'display': 'block'}
    return {'display': 'none'}


# Show/Hide Start Step Selector based on View Mode
@app.callback(
    Output("start-step-selector-div", "style"),
    [Input("view-mode", "value")]
)
def toggle_start_step_selector(view_mode):
    """Show start step selector only in Full Process mode"""
    if view_mode == 'full':
        return {'display': 'block'}
    return {'display': 'none'}


# Toggle Analysis Configuration Collapse
@app.callback(
    Output("analysis-parameters-collapse", "is_open"),
    Output("analysis-config-icon", "className"),
    [Input("toggle-analysis-config", "n_clicks")],
    [State("analysis-parameters-collapse", "is_open")],
    prevent_initial_call=True
)
def toggle_analysis_config(n_clicks, is_open):
    """Toggle the analysis configuration parameters collapse"""
    new_state = not is_open
    icon_class = "bi bi-chevron-down me-2" if new_state else "bi bi-chevron-right me-2"
    return new_state, icon_class


# Populate Start Step Selector
@app.callback(
    Output("start-step-selector", "options"),
    [Input("selected-experiment", "data")],
    prevent_initial_call=True
)
def populate_start_step_selector(experiment_id):
    """Populate start step dropdown from ACTUAL step data"""
    if not experiment_id:
        return []

    try:
        experiment = OctetExperiment.objects.get(id=experiment_id)

        # Get unique step numbers and names from OctetStepData (actual recorded data)
        step_data = OctetStepData.objects.filter(
            sensor__experiment=experiment
        ).values('step_number', 'step_name').distinct().order_by('step_number')

        options = [
            {'label': f"Step {step['step_number']}: {step['step_name']}", 'value': step['step_number']}
            for step in step_data
        ]

        return options

    except Exception as e:
        logging.error(f"Error populating start step selector: {e}")
        return []


# Quick Update for Plot Options Only (uses Patch for performance)
@app.callback(
    Output("binding-curves-graph", "figure", allow_duplicate=True),
    [Input("plot-options", "value")],
    [State("binding-curves-graph", "figure")],
    prevent_initial_call=True
)
def quick_update_plot_options(plot_options, current_figure):
    """Quick update for toggling plot options without full re-render"""
    if not current_figure:
        raise dash.exceptions.PreventUpdate

    patched_figure = Patch()

    # Update grid visibility
    show_grid = 'grid' in plot_options if plot_options else True
    patched_figure['layout']['xaxis']['showgrid'] = show_grid
    patched_figure['layout']['yaxis']['showgrid'] = show_grid

    # Update legend visibility
    show_legend = 'legend' in plot_options if plot_options else True
    patched_figure['layout']['showlegend'] = show_legend

    # For step labels, we need to update annotations visibility
    show_step_labels = 'step_labels' in plot_options if plot_options else True
    if 'annotations' in current_figure.get('layout', {}):
        for i, annotation in enumerate(current_figure['layout'].get('annotations', [])):
            # Step labels are the vertical text annotations (textangle=-90)
            if annotation.get('textangle') == -90:
                patched_figure['layout']['annotations'][i]['visible'] = show_step_labels

    return patched_figure


# Update Binding Curves Plot
@app.callback(
    Output("binding-curves-graph", "figure"),
    [Input("selected-experiment", "data"),
     Input("view-mode", "value"),
     Input("step-selector", "value"),
     Input("sensor-selection-mode", "value"),
     Input("specific-sensor-selector", "value"),
     Input("start-step-selector", "value")],
    [State("plot-options", "value")],
    prevent_initial_call=True
)
def update_binding_curves(experiment_id, view_mode, selected_step, sensor_mode,
                         selected_sensors, start_step, plot_options):
    """Generate binding curves plot using denormalized fields - handles both step and full process modes"""
    if not experiment_id:
        return go.Figure()

    # In step mode, require a step selection
    if view_mode == 'step' and not selected_step:
        return go.Figure()

    try:
        experiment = OctetExperiment.objects.get(id=experiment_id)

        # Get sensors based on selection mode
        if sensor_mode == 'specific' and selected_sensors:
            sensors = list(OctetSensorData.objects.filter(
                experiment=experiment,
                sensor_location__in=selected_sensors
            ))
        else:
            sensors = list(OctetSensorData.objects.filter(experiment=experiment))

        if not sensors:
            return go.Figure()

        # Custom sort function for sensor locations (A1, B1, C1... then A2, B2, C2...)
        def sort_sensor_key(sensor):
            loc = sensor.sensor_location
            # Extract letter and number parts (e.g., "A1" -> ("A", 1))
            import re
            match = re.match(r'([A-Z]+)(\d+)', loc)
            if match:
                letter, number = match.groups()
                # Sort by number first, then by letter
                return (int(number), letter)
            return (999, loc)  # Fallback for non-standard formats

        # Sort sensors by column number first, then row letter
        sensors = sorted(sensors, key=sort_sensor_key)

        # Create figure
        fig = go.Figure()

        # Plot options
        show_legend = 'legend' in plot_options if plot_options else True
        normalize = 'normalize' in plot_options if plot_options else False
        show_step_labels = 'step_labels' in plot_options if plot_options else True

        # Handle view mode: Individual Step or Full Process
        if view_mode == 'step':
            # INDIVIDUAL STEP MODE - show single step

            # Get step name for plot title
            step_info = OctetStepSequence.objects.filter(
                experiment=experiment,
                step_order=selected_step
            ).first()
            step_name = step_info.step_name if step_info else f"Step {selected_step}"

            # Add trace for each sensor using denormalized fields - direct query!
            for idx, sensor in enumerate(sensors):
                # Simple, direct query using denormalized fields
                time_series = OctetTimeSeriesData.objects.filter(
                    run_id=experiment.run_id,
                    sensor_location=sensor.sensor_location,
                    step_number=selected_step  # Now an integer
                ).order_by('time').values_list('time', 'response')

                if not time_series:
                    continue

                times, responses = zip(*time_series)
                times = np.array(times)
                responses = np.array(responses)

                # Normalize if requested
                if normalize and len(responses) > 0:
                    baseline = responses[0]
                    responses = responses - baseline

                # Add trace with markers
                color = SENSOR_COLORS[idx % len(SENSOR_COLORS)]
                fig.add_trace(go.Scatter(
                    x=times,
                    y=responses,
                    mode='lines+markers',
                    name=f"{sensor.sensor_location} - {sensor.sample_id}",
                    line=dict(width=2, color=color),
                    marker=dict(size=4, color=color),
                    hovertemplate=f'<b>{sensor.sensor_location}</b><br>Time: %{{x:.2f}}s<br>Response: %{{y:.4f}} nm<extra></extra>'
                ))

            plot_title = f"{experiment.experiment_name} - {step_name}"

        else:
            # FULL PROCESS MODE - show all steps

            print(f"\n=== FULL PROCESS MODE DEBUG ===")
            print(f"Experiment ID: {experiment.id}, Run ID: {experiment.run_id}")
            print(f"Number of sensors to plot: {len(sensors)}")

            # Get ACTUAL step data from time series (not just step sequence)
            # Access step_name through the foreign key relationship
            actual_steps = OctetTimeSeriesData.objects.filter(
                run_id=experiment.run_id
            ).values('step_number', 'step__step_name').distinct().order_by('step_number')

            print(f"Number of actual steps in data: {actual_steps.count()}")
            print(f"\n📋 ACTUAL STEP DATA (from Time Series):")
            for step in actual_steps:
                print(f"  Step {step['step_number']}: {step['step__step_name']}")

            # Plot each sensor across all steps using denormalized fields
            for sensor_idx, sensor in enumerate(sensors):
                # Get ALL time series data for this sensor in one simple query
                # Filter by start_step if specified
                time_series_query = OctetTimeSeriesData.objects.filter(
                    run_id=experiment.run_id,
                    sensor_location=sensor.sensor_location
                )

                # Apply start step filter if specified
                if start_step is not None:
                    time_series_query = time_series_query.filter(step_number__gte=start_step)

                time_series = time_series_query.order_by('step_number', 'time').values_list('time', 'response')

                if not time_series:
                    print(f"⚠️  No time series data found for sensor {sensor.sensor_location}")
                    continue

                print(f"Sensor {sensor.sensor_location}: {len(time_series)} data points")

                times, responses = zip(*time_series)
                all_times = np.array(times)
                all_responses = np.array(responses)

                print(f"  Time range: {all_times[0]:.2f} to {all_times[-1]:.2f} seconds")

                # Normalize if requested
                if normalize and len(all_responses) > 0:
                    baseline = all_responses[0]
                    all_responses = all_responses - baseline

                # Add trace with markers
                color = SENSOR_COLORS[sensor_idx % len(SENSOR_COLORS)]
                fig.add_trace(go.Scatter(
                    x=all_times,
                    y=all_responses,
                    mode='lines+markers',
                    name=f"{sensor.sensor_location} - {sensor.sample_id}",
                    line=dict(width=2, color=color),
                    marker=dict(size=3, color=color),
                    hovertemplate=f'<b>{sensor.sensor_location}</b><br>Time: %{{x:.2f}}s<br>Response: %{{y:.4f}} nm<extra></extra>'
                ))

            # Add step boundary lines - ALWAYS show in full process mode
            # Use ACTUAL step data instead of step sequence table (which may be incomplete)
            print(f"\n📍 DRAWING VERTICAL LINES (Step Boundaries from ACTUAL TIME SERIES DATA):")
            print(f"   Using sensor {sensors[0].sensor_location} as reference for time values")
            print(f"\n   {'Step':<6} {'Step Name':<25} {'Line Drawn @':<15} {'Duration':<15} {'Data Points':<12}")
            print(f"   {'-'*6} {'-'*25} {'-'*15} {'-'*15} {'-'*12}")

            if len(sensors) > 0:
                # Get ALL unique step numbers from actual time series data
                step_query = OctetTimeSeriesData.objects.filter(
                    run_id=experiment.run_id,
                    sensor_location=sensors[0].sensor_location
                )

                # Apply start step filter if specified
                if start_step is not None:
                    step_query = step_query.filter(step_number__gte=start_step)

                actual_step_numbers = step_query.values_list('step_number', flat=True).distinct().order_by('step_number')

                for idx, step_num in enumerate(actual_step_numbers):
                    # Get time range for this step using denormalized fields from TIME SERIES
                    # Access step_name through the foreign key relationship (step__step_name)
                    time_series = OctetTimeSeriesData.objects.filter(
                        run_id=experiment.run_id,
                        sensor_location=sensors[0].sensor_location,
                        step_number=step_num
                    ).order_by('time').values_list('time', 'step__step_name')

                    if time_series:
                        times_and_names = list(time_series)
                        step_start_ts = times_and_names[0][0]
                        step_end_ts = times_and_names[-1][0]
                        step_name = times_and_names[0][1]  # Get step name from related OctetStepData
                        duration = step_end_ts - step_start_ts
                        step_midpoint = (step_start_ts + step_end_ts) / 2  # Calculate midpoint

                        print(f"   {step_num:<6} {step_name:<25} {step_start_ts:<15.2f} {duration:<15.2f} {len(times_and_names):<12}")

                        # Add vertical line at step start
                        fig.add_vline(
                            x=step_start_ts,
                            line_dash="dash",
                            line_color="gray",
                            line_width=1,
                            opacity=0.5
                        )

                        # Add text annotation at the midpoint of the step (only if enabled)
                        if show_step_labels:
                            fig.add_annotation(
                                x=step_midpoint,
                                y=0.98,  # Position at top of plot area (98% of plot height)
                                yref="paper",  # Use paper coordinates (0-1 scale)
                                text=step_name,
                                showarrow=False,
                                font=dict(size=10, color="darkgray"),
                                textangle=-90,  # Rotate text vertically
                                xanchor="center",
                                yanchor="top"  # Anchor at top so text extends downward
                            )
                    else:
                        print(f"   {step_num:<6} {'UNKNOWN':<25} {'NO DATA':<15} {'NO DATA':<15} {'0':<12}")

            plot_title = f"{experiment.experiment_name} - Complete Process"
            print(f"=== END FULL PROCESS MODE DEBUG ===\n")

        # Update layout
        fig.update_layout(
            title=plot_title,
            xaxis_title="Time (seconds)",
            yaxis_title="Response (nm)",
            template="plotly_white",
            hovermode='x unified',
            showlegend=show_legend,
            legend=dict(
                orientation="v",
                yanchor="top",
                y=0.99,
                xanchor="left",
                x=1.01
            ),
            xaxis=dict(showgrid='grid' in plot_options if plot_options else True),
            yaxis=dict(showgrid='grid' in plot_options if plot_options else True)
        )

        return fig

    except Exception as e:
        logging.error(f"Error generating binding curves: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return go.Figure()


# Update Results Table
@app.callback(
    Output("results-table", "data"),
    [Input("selected-experiment", "data"),
     Input("view-mode", "value"),
     Input("step-selector", "value"),
     Input("sensor-selection-mode", "value"),
     Input("specific-sensor-selector", "value")],
    prevent_initial_call=True
)
def update_results_table(experiment_id, view_mode, selected_step, sensor_mode, selected_sensors):
    """Populate results table with sensor data"""
    if not experiment_id:
        return []

    try:
        experiment = OctetExperiment.objects.get(id=experiment_id)

        # Get sensors based on selection mode
        if sensor_mode == 'specific' and selected_sensors:
            sensors = list(OctetSensorData.objects.filter(
                experiment=experiment,
                sensor_location__in=selected_sensors
            ))
        else:
            sensors = list(OctetSensorData.objects.filter(experiment=experiment))

        # Custom sort function for sensor locations (A1, B1, C1... then A2, B2, C2...)
        def sort_sensor_key(sensor):
            loc = sensor.sensor_location
            # Extract letter and number parts (e.g., "A1" -> ("A", 1))
            import re
            match = re.match(r'([A-Z]+)(\d+)', loc)
            if match:
                letter, number = match.groups()
                # Sort by number first, then by letter
                return (int(number), letter)
            return (999, loc)  # Fallback for non-standard formats

        # Sort sensors
        sensors = sorted(sensors, key=sort_sensor_key)

        results = []
        for sensor in sensors:
            # In step mode, filter by step; in full mode, show all sensors
            if view_mode == 'step' and selected_step:
                # Check if this sensor has data for the selected step using denormalized fields
                has_data = OctetTimeSeriesData.objects.filter(
                    run_id=experiment.run_id,
                    sensor_location=sensor.sensor_location,
                    step_number=selected_step
                ).exists()

                if not has_data:
                    continue

            # Show all sensors (in full mode, or in step mode if they have data for the step)
            results.append({
                "sensor_location": sensor.sensor_location,
                "sample_id": sensor.sample_id,
                "response": sensor.response if sensor.response else 0.0,
                "concentration": f"{sensor.concentration} {sensor.concentration_units}" if sensor.concentration else "N/A"
            })

        return results

    except Exception as e:
        logging.error(f"Error updating results table: {e}")
        return []


# Save Sample ID Edits
@app.callback(
    Output("specific-sensor-selector", "options", allow_duplicate=True),
    Output("save-status-message", "children"),
    [Input("save-sample-ids-btn", "n_clicks")],
    [State("results-table", "data"),
     State("selected-experiment", "data")],
    prevent_initial_call=True
)
def save_sample_id_edits(n_clicks, table_data, experiment_id):
    """Save Sample ID changes to database and refresh sensor selector"""
    if not n_clicks or not experiment_id or not table_data:
        return dash.no_update, ""

    try:
        experiment = OctetExperiment.objects.get(id=experiment_id)
        changes_made = 0

        # Update all sample IDs from the table
        for row in table_data:
            sensor_location = row['sensor_location']
            new_sample_id = row['sample_id']

            # Find the sensor and update
            sensor = OctetSensorData.objects.filter(
                experiment=experiment,
                sensor_location=sensor_location
            ).first()

            if sensor and sensor.sample_id != new_sample_id:
                old_sample_id = sensor.sample_id
                sensor.sample_id = new_sample_id
                sensor.save()
                changes_made += 1
                print(f"✅ Updated Sample ID for {sensor_location}: '{old_sample_id}' → '{new_sample_id}'")

        # Refresh sensor selector options with new sample IDs
        sensors = OctetSensorData.objects.filter(experiment=experiment).order_by('sensor_location')
        new_options = [
            {'label': f"{sensor.sensor_location} - {sensor.sample_id}", 'value': sensor.sensor_location}
            for sensor in sensors
        ]

        if changes_made > 0:
            return new_options, dbc.Alert(
                f"✅ Successfully saved {changes_made} Sample ID change(s)! Page updated.",
                color="success",
                dismissable=True,
                duration=4000
            )
        else:
            return dash.no_update, dbc.Alert(
                "ℹ️ No changes detected.",
                color="info",
                dismissable=True,
                duration=3000
            )

    except Exception as e:
        print(f"❌ Error saving Sample ID changes: {e}")
        import traceback
        traceback.print_exc()
        return dash.no_update, dbc.Alert(
            f"⚠️ Error saving changes: {str(e)}",
            color="danger",
            dismissable=True,
            duration=5000
        )


# Open/Close Details Modal
@app.callback(
    Output("details-modal", "is_open"),
    [Input("view-details-btn", "n_clicks"),
     Input("close-details-btn", "n_clicks")],
    [State("details-modal", "is_open")],
    prevent_initial_call=True
)
def toggle_details_modal(view_clicks, close_clicks, is_open):
    return not is_open


# Populate Experiment Info Tab
@app.callback(
    Output("experiment-info-content", "children"),
    [Input("details-modal", "is_open")],
    [State("selected-experiment", "data")],
    prevent_initial_call=True
)
def populate_experiment_info(is_open, experiment_id):
    """Populate experiment information tab"""
    if not is_open or not experiment_id:
        return html.Div("No experiment selected")

    try:
        experiment = OctetExperiment.objects.get(id=experiment_id)

        info_items = [
            ("Experiment ID", experiment.id),
            ("Run ID", experiment.run_id),
            ("Experiment Name", experiment.experiment_name),
            ("Group", experiment.group or 'Unknown'),
            ("Assay Type", experiment.assay_type or 'Unknown'),
            ("Experiment Type", f"{experiment.experiment_type} ({experiment.experiment_subtype})"),
            ("Date/Time", experiment.start_datetime.strftime("%Y-%m-%d %H:%M:%S") if experiment.start_datetime else "N/A"),
            ("Temperature", f"{experiment.temperature}°C" if experiment.temperature else "N/A"),
            ("Machine Name", experiment.machine_name),
            ("Instrument", f"{experiment.instrument_type} (S/N: {experiment.instrument_serial})"),
            ("Imported By", experiment.imported_by),
            ("Import Status", experiment.import_status),
            ("Source Folder", experiment.source_folder or "N/A"),
        ]

        return dbc.Table([
            html.Tbody([
                html.Tr([
                    html.Td(label, style={'fontWeight': '600', 'width': '30%'}),
                    html.Td(value)
                ]) for label, value in info_items
            ])
        ], bordered=True, hover=True, striped=True)

    except Exception as e:
        logging.error(f"Error populating experiment info: {e}")
        return html.Div(f"Error loading experiment info: {str(e)}")


# Populate Sensor Layout Tab
@app.callback(
    Output("sensor-layout-content", "children"),
    [Input("details-modal", "is_open")],
    [State("selected-experiment", "data")],
    prevent_initial_call=True
)
def populate_sensor_layout(is_open, experiment_id):
    """Populate sensor layout tab with editable Sample IDs"""
    if not is_open or not experiment_id:
        return html.Div("No experiment selected")

    try:
        experiment = OctetExperiment.objects.get(id=experiment_id)
        sensors = list(OctetSensorData.objects.filter(experiment=experiment))

        if not sensors:
            return html.Div("No sensor data available")

        # Custom sort function for sensor locations (A1, B1, C1... then A2, B2, C2...)
        def sort_sensor_key(sensor):
            import re
            loc = sensor.sensor_location
            # Extract letter and number parts (e.g., "A1" -> ("A", 1))
            match = re.match(r'([A-Z]+)(\d+)', loc)
            if match:
                letter, number = match.groups()
                # Sort by number first, then by letter (column-major order)
                return (int(number), letter)
            return (999, loc)  # Fallback for non-standard formats

        # Sort sensors by column number first, then row letter
        sensors = sorted(sensors, key=sort_sensor_key)

        # Build table data for DataTable
        table_data = []
        for sensor in sensors:
            table_data.append({
                "sensor_location": sensor.sensor_location,
                "sensor_type": sensor.sensor_type,
                "sample_id": sensor.sample_id,
                "response": f"{sensor.response:.4f} nm" if sensor.response else "N/A",
                "concentration": f"{sensor.concentration} {sensor.concentration_units}" if sensor.concentration else "N/A"
            })

        return html.Div([
            dbc.Alert(
                [
                    html.I(className="bi bi-info-circle me-2"),
                    "You can edit Sample IDs directly in the table below. Click 'Save Changes' when done."
                ],
                color="info",
                className="mb-3"
            ),
            dash_table.DataTable(
                id='sensor-layout-table',
                columns=[
                    {"name": "Location", "id": "sensor_location", "editable": False},
                    {"name": "Sensor Type", "id": "sensor_type", "editable": False},
                    {"name": "Sample ID", "id": "sample_id", "editable": True},  # Editable!
                    {"name": "Response", "id": "response", "editable": False},
                    {"name": "Concentration", "id": "concentration", "editable": False}
                ],
                data=table_data,
                editable=True,
                style_table={'overflowX': 'auto'},
                style_cell={
                    'textAlign': 'center',
                    'padding': '10px',
                    'fontSize': '14px'
                },
                style_header={
                    'backgroundColor': '#f8f9fa',
                    'fontWeight': '600',
                    'borderBottom': '2px solid #dee2e6'
                },
                style_data={
                    'borderBottom': '1px solid #dee2e6'
                },
                style_data_conditional=[
                    {
                        'if': {'row_index': 'odd'},
                        'backgroundColor': '#f8f9fa'
                    },
                    {
                        'if': {'column_id': 'sample_id'},
                        'backgroundColor': '#fff3cd',  # Highlight editable column
                        'fontWeight': '500'
                    }
                ]
            ),
            html.Div([
                dbc.Button([
                    html.I(className="bi bi-save me-2"),
                    "Save Changes"
                ], id="save-sensor-layout-btn", color="success", className="mt-3"),
                html.Div(id='sensor-layout-save-status', style={'marginTop': '10px'})
            ])
        ])

    except Exception as e:
        logging.error(f"Error populating sensor layout: {e}")
        return html.Div(f"Error loading sensor layout: {str(e)}")


# Save Sensor Layout Sample ID Changes
@app.callback(
    Output("sensor-layout-save-status", "children"),
    Output("specific-sensor-selector", "options", allow_duplicate=True),
    [Input("save-sensor-layout-btn", "n_clicks")],
    [State("sensor-layout-table", "data"),
     State("selected-experiment", "data")],
    prevent_initial_call=True
)
def save_sensor_layout_changes(n_clicks, table_data, experiment_id):
    """Save Sample ID changes from sensor layout table"""
    if not n_clicks or not experiment_id or not table_data:
        return dash.no_update, dash.no_update

    try:
        experiment = OctetExperiment.objects.get(id=experiment_id)
        changes_made = 0

        # Update all sample IDs from the table
        for row in table_data:
            sensor_location = row['sensor_location']
            new_sample_id = row['sample_id']

            # Find the sensor and update
            sensor = OctetSensorData.objects.filter(
                experiment=experiment,
                sensor_location=sensor_location
            ).first()

            if sensor and sensor.sample_id != new_sample_id:
                old_sample_id = sensor.sample_id
                sensor.sample_id = new_sample_id
                sensor.save()
                changes_made += 1
                logging.info(f"Updated Sample ID for {sensor_location}: '{old_sample_id}' → '{new_sample_id}'")

        # Refresh sensor selector options with new sample IDs
        sensors = OctetSensorData.objects.filter(experiment=experiment).order_by('sensor_location')
        new_options = [
            {'label': f"{sensor.sensor_location} - {sensor.sample_id}", 'value': sensor.sensor_location}
            for sensor in sensors
        ]

        if changes_made > 0:
            return dbc.Alert(
                [
                    html.I(className="bi bi-check-circle me-2"),
                    f"Successfully saved {changes_made} Sample ID change(s)!"
                ],
                color="success",
                dismissable=True,
                duration=4000
            ), new_options
        else:
            return dbc.Alert(
                [
                    html.I(className="bi bi-info-circle me-2"),
                    "No changes detected."
                ],
                color="info",
                dismissable=True,
                duration=3000
            ), dash.no_update

    except Exception as e:
        logging.error(f"Error saving sensor layout changes: {e}")
        import traceback
        traceback.print_exc()
        return dbc.Alert(
            [
                html.I(className="bi bi-exclamation-triangle me-2"),
                f"Error saving changes: {str(e)}"
            ],
            color="danger",
            dismissable=True,
            duration=5000
        ), dash.no_update


# Populate Step Sequence Tab
@app.callback(
    Output("step-sequence-content", "children"),
    [Input("details-modal", "is_open")],
    [State("selected-experiment", "data")],
    prevent_initial_call=True
)
def populate_step_sequence(is_open, experiment_id):
    """Populate step sequence tab with ACTUAL step data"""
    if not is_open or not experiment_id:
        return html.Div("No experiment selected")

    try:
        experiment = OctetExperiment.objects.get(id=experiment_id)

        # Get unique step data from OctetStepData (actual recorded steps)
        step_data = OctetStepData.objects.filter(
            sensor__experiment=experiment
        ).values('step_number', 'step_name', 'step_type').distinct().order_by('step_number')

        if not step_data:
            return html.Div("No step data available")

        # Build table rows
        rows = []
        for step in step_data:
            rows.append(html.Tr([
                html.Td(step['step_number']),
                html.Td(step['step_name']),
                html.Td(step['step_type']),
            ]))

        return html.Div([
            dbc.Alert(
                [
                    html.Strong("Note: "),
                    f"This shows the actual {len(step_data)} steps recorded in the experiment data. "
                    "The protocol may have defined fewer steps, but the instrument recorded these steps during execution."
                ],
                color="info",
                className="mb-3"
            ),
            dbc.Table([
                html.Thead(html.Tr([
                    html.Th("Step #"),
                    html.Th("Step Name"),
                    html.Th("Step Type"),
                ])),
                html.Tbody(rows)
            ], bordered=True, hover=True, striped=True, size="sm")
        ])

    except Exception as e:
        logging.error(f"Error populating step sequence: {e}")
        return html.Div(f"Error loading step sequence: {str(e)}")


# Export functionality placeholder
@app.callback(
    Output("status-message", "children"),
    Output("status-message", "style"),
    [Input("export-data-btn", "n_clicks")],
    [State("selected-experiment", "data")],
    prevent_initial_call=True
)
def export_data(n_clicks, experiment_id):
    """Export data functionality (placeholder)"""
    if not experiment_id:
        return "⚠️ No experiment selected!", {
            "display": "block",
            "backgroundColor": "#f8d7da",
            "color": "#721c24",
            "border": "1px solid #f5c6cb",
            'padding': '15px',
            'margin': '10px 20px',
            'borderRadius': '5px',
            'fontSize': '14px',
            'fontWeight': '500'
        }

    return "✅ Export functionality coming soon!", {
        "display": "block",
        "backgroundColor": "#d1ecf1",
        "color": "#0c5460",
        "border": "1px solid #bee5eb",
        'padding': '15px',
        'margin': '10px 20px',
        'borderRadius': '5px',
        'fontSize': '14px',
        'fontWeight': '500'
    }


# ==================== ANALYSIS TAB CALLBACKS ====================

# Populate Analysis Type Selector
@app.callback(
    Output("analysis-type-selector", "options"),
    [Input("load-once", "n_intervals")],
    prevent_initial_call=False
)
def populate_analysis_types(n_intervals):
    """Populate analysis type dropdown with registered analyzers"""
    try:
        # Get all registered analyzer types
        available_analyses = AnalysisManager.get_available_analyses()

        options = [
            {'label': info['name'], 'value': info['type_key']}
            for info in available_analyses
        ]

        return options
    except Exception as e:
        logging.error(f"Error loading analysis types: {e}")
        return []


# Auto-Select Analysis Type Based on Experiment
@app.callback(
    Output("analysis-type-selector", "value"),
    [Input("selected-experiment", "data")],
    prevent_initial_call=True
)
def auto_select_analysis_type(experiment_id):
    """Auto-select analysis type based on experiment's assay_type"""
    if not experiment_id:
        return dash.no_update

    try:
        experiment = OctetExperiment.objects.get(id=experiment_id)

        # Mapping from assay_type to analysis_type_key
        assay_to_analysis = {
            'Asymmetric': 'ASYMMETRIC',
            'Binding Kinetics': 'KINETICS',
            'HCP': 'HCP',
            'Octet Titer': 'TITER'
        }

        analysis_type = assay_to_analysis.get(experiment.assay_type)

        if analysis_type:
            logging.info(f"Auto-selected analysis type '{analysis_type}' for experiment {experiment_id} (assay_type: {experiment.assay_type})")
            return analysis_type
        else:
            logging.warning(f"No analysis type mapping found for assay_type: {experiment.assay_type}")
            return dash.no_update

    except OctetExperiment.DoesNotExist:
        logging.error(f"Experiment {experiment_id} not found")
        return dash.no_update
    except Exception as e:
        logging.error(f"Error auto-selecting analysis type: {e}")
        return dash.no_update


# Populate Template Selector based on Analysis Type
@app.callback(
    Output("analysis-template-selector", "options"),
    Output("analysis-template-selector", "value"),
    [Input("analysis-type-selector", "value")],
    prevent_initial_call=True
)
def populate_templates(analysis_type):
    """Populate template dropdown based on selected analysis type"""
    if not analysis_type:
        return [], None

    try:
        # Get templates for this analysis type
        templates = AnalysisTemplateManager.get_templates_by_type(analysis_type)

        options = []
        default_value = None

        for template in templates:
            label = template.template_name
            if template.is_default:
                label += " (Default)"
                default_value = template.id

            options.append({
                'label': label,
                'value': template.id
            })

        # If no templates exist, return empty
        if not options:
            return [], None

        return options, default_value

    except Exception as e:
        logging.error(f"Error loading templates: {e}")
        return [], None


# Generate Parameters Panel based on Analysis Type and Template
@app.callback(
    Output("analysis-parameters-panel", "children"),
    [Input("analysis-type-selector", "value"),
     Input("analysis-template-selector", "value"),
     Input("selected-experiment", "data")],
    prevent_initial_call=True
)
def generate_parameters_panel(analysis_type, template_id, experiment_id):
    """Generate dynamic parameter input panel with experiment context for step options"""
    if not analysis_type:
        return dbc.Alert("Select an analysis type to see parameters", color="info")

    try:
        # Get analyzer class
        analyzer_class = AnalysisManager.get_analyzer_class(analysis_type)
        if not analyzer_class:
            return dbc.Alert(f"Analyzer not found: {analysis_type}", color="danger")

        # Create temporary analyzer instance to get schema
        # Pass experiment if available so step dropdowns can be populated
        experiment = None
        if experiment_id:
            try:
                experiment = OctetExperiment.objects.get(id=experiment_id)
            except OctetExperiment.DoesNotExist:
                logging.warning(f"Experiment {experiment_id} not found when generating parameter panel")

        temp_analyzer = analyzer_class(experiment=experiment)
        parameter_schema = temp_analyzer.get_parameter_schema()

        # Load template parameters if selected
        current_params = temp_analyzer.get_default_parameters()
        if template_id:
            template = AnalysisTemplateManager.load_template_by_id(template_id)
            if template:
                current_params.update(template.parameters)

        # Build parameter inputs based on schema
        parameter_inputs = []

        for section in parameter_schema:
            section_title = html.H6(
                section['section'],
                style={'fontWeight': '600', 'marginTop': '15px', 'marginBottom': '10px', 'color': '#495057'}
            )
            parameter_inputs.append(section_title)

            for param in section['parameters']:
                param_id = param['id']
                param_label = param['label']
                param_type = param.get('type', 'text')
                param_value = current_params.get(param_id, param.get('default'))
                param_unit = param.get('unit', '')
                param_help = param.get('help_text', '')

                # Create input based on type
                if param_type == 'numeric':
                    input_component = dbc.Input(
                        id={'type': 'analysis-param', 'param_id': param_id},
                        type='number',
                        value=param_value,
                        min=param.get('min'),
                        max=param.get('max'),
                        step=param.get('step', 1),
                        style={'marginBottom': '5px'}
                    )
                elif param_type == 'checkbox':
                    input_component = dbc.Checkbox(
                        id={'type': 'analysis-param', 'param_id': param_id},
                        value=param_value,
                        style={'marginBottom': '5px'}
                    )
                elif param_type == 'dropdown':
                    input_component = dcc.Dropdown(
                        id={'type': 'analysis-param', 'param_id': param_id},
                        options=param.get('options', []),
                        value=param_value,
                        clearable=False,
                        style={'marginBottom': '5px'}
                    )
                else:  # text
                    input_component = dbc.Input(
                        id={'type': 'analysis-param', 'param_id': param_id},
                        type='text',
                        value=param_value,
                        style={'marginBottom': '5px'}
                    )

                # Build parameter row
                param_row = html.Div([
                    html.Label(
                        f"{param_label} {f'({param_unit})' if param_unit else ''}:",
                        style={'fontSize': '14px', 'marginBottom': '5px', 'display': 'block'}
                    ),
                    input_component,
                    html.Small(param_help, style={'color': '#6c757d', 'fontStyle': 'italic'}) if param_help else None
                ], style={'marginBottom': '15px'})

                parameter_inputs.append(param_row)

        return html.Div(parameter_inputs)

    except Exception as e:
        logging.error(f"Error generating parameters panel: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return dbc.Alert(f"Error loading parameters: {str(e)}", color="danger")


# Run Analysis
@app.callback(
    Output("analysis-results-container", "children"),
    Output("analysis-status-message", "children"),
    Output("analysis-state", "data"),
    [Input("run-analysis-btn", "n_clicks")],
    [State("selected-experiment", "data"),
     State("analysis-type-selector", "value"),
     State("analysis-template-selector", "value"),
     State({'type': 'analysis-param', 'param_id': dash.ALL}, 'id'),
     State({'type': 'analysis-param', 'param_id': dash.ALL}, 'value'),
     State("analysis-state", "data")],
    prevent_initial_call=True
)
def run_analysis(n_clicks, experiment_id, analysis_type, template_id, param_ids, param_values, analysis_state):
    """Run the selected analysis on the current experiment"""
    if not experiment_id or not analysis_type:
        return (
            dbc.Alert("Please select an experiment and analysis type", color="warning"),
            "",
            analysis_state
        )

    try:
        # Get experiment
        experiment = OctetExperiment.objects.get(id=experiment_id)

        # Build parameters dictionary from inputs
        parameters = {}
        for param_id_dict, param_value in zip(param_ids, param_values):
            param_id = param_id_dict['param_id']
            parameters[param_id] = param_value

        # Load template if specified
        template = None
        if template_id:
            template = AnalysisTemplateManager.load_template_by_id(template_id)

        # Create analyzer
        analyzer = AnalysisManager.create_analyzer(
            analysis_type=analysis_type,
            experiment=experiment,
            template=template,
            parameters=parameters if parameters else None
        )

        # Validate data
        is_valid, validation_message = analyzer.validate_data()
        if not is_valid:
            return (
                dbc.Alert(f"Validation failed: {validation_message}", color="danger"),
                dbc.Alert(f"❌ {validation_message}", color="danger", dismissable=True, duration=5000),
                analysis_state
            )

        # Run analysis
        results = analyzer.analyze()

        # Get results table
        results_df = analyzer.get_results_table()

        # Get plots
        plot_figures = analyzer.get_plot_figures()

        # Build results display
        results_components = []

        # Add results table
        if not results_df.empty:
            results_components.append(
                html.Div([
                    html.H6("Results Table", style={'fontWeight': '600', 'marginBottom': '10px'}),
                    dash_table.DataTable(
                        data=results_df.to_dict('records'),
                        columns=[{"name": col, "id": col} for col in results_df.columns],
                        style_table={'overflowX': 'auto', 'maxHeight': '400px', 'overflowY': 'auto'},
                        style_cell={'textAlign': 'center', 'padding': '10px', 'fontSize': '14px'},
                        style_header={'backgroundColor': '#f8f9fa', 'fontWeight': '600'},
                        style_data_conditional=[{'if': {'row_index': 'odd'}, 'backgroundColor': '#f8f9fa'}]
                    )
                ], style={'marginBottom': '20px'})
            )

        # Add plots
        for plot_name, fig in plot_figures.items():
            results_components.append(
                html.Div([
                    html.H6(plot_name.replace('_', ' ').title(), style={'fontWeight': '600', 'marginBottom': '10px'}),
                    dcc.Graph(figure=fig, style={'height': '500px'})
                ], style={'marginBottom': '20px'})
            )

        # Update analysis state
        analysis_state['analysis_results'] = results
        analysis_state['selected_analysis_type'] = analysis_type
        analysis_state['current_parameters'] = parameters

        return (
            html.Div(results_components),
            dbc.Alert("✅ Analysis completed successfully!", color="success", dismissable=True, duration=4000),
            analysis_state
        )

    except Exception as e:
        logging.error(f"Error running analysis: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return (
            dbc.Alert(f"Error: {str(e)}", color="danger"),
            dbc.Alert(f"❌ Analysis failed: {str(e)}", color="danger", dismissable=True, duration=5000),
            analysis_state
        )


# Open Save Template Modal
@app.callback(
    Output("save-template-modal", "is_open"),
    Output("template-name-input", "value"),
    Output("template-description-input", "value"),
    Output("template-set-default-checkbox", "value"),
    [Input("save-template-btn", "n_clicks"),
     Input("cancel-save-template-btn", "n_clicks"),
     Input("confirm-save-template-btn", "n_clicks")],
    [State("save-template-modal", "is_open"),
     State("analysis-type-selector", "value")],
    prevent_initial_call=True
)
def toggle_save_template_modal(save_clicks, cancel_clicks, confirm_clicks, is_open, analysis_type):
    """Toggle save template modal and clear inputs when opening"""
    ctx = dash.callback_context
    if not ctx.triggered:
        return dash.no_update, dash.no_update, dash.no_update, dash.no_update

    button_id = ctx.triggered[0]['prop_id'].split('.')[0]

    # Check if analysis type is selected before opening
    if button_id == "save-template-btn" and not analysis_type:
        return False, "", "", False

    # If opening modal, clear inputs; if closing, keep them as is
    if button_id == "save-template-btn" and not is_open:
        return True, "", "", False
    else:
        return not is_open, "", "", False


# Save Template to Database
@app.callback(
    Output("save-template-status", "children"),
    Output("analysis-template-selector", "options", allow_duplicate=True),
    Output("analysis-template-selector", "value", allow_duplicate=True),
    Output("analysis-status-message", "children", allow_duplicate=True),
    [Input("confirm-save-template-btn", "n_clicks")],
    [State("template-name-input", "value"),
     State("template-description-input", "value"),
     State("template-set-default-checkbox", "value"),
     State("analysis-type-selector", "value"),
     State({'type': 'analysis-param', 'param_id': dash.ALL}, 'id'),
     State({'type': 'analysis-param', 'param_id': dash.ALL}, 'value')],
    prevent_initial_call=True
)
def save_template(n_clicks, template_name, description, set_default, analysis_type, param_ids, param_values):
    """Save the current analysis parameters as a template"""
    if not template_name or not template_name.strip():
        return (
            dbc.Alert("Please enter a template name", color="warning", dismissable=True),
            dash.no_update,
            dash.no_update,
            dash.no_update
        )

    if not analysis_type:
        return (
            dbc.Alert("Please select an analysis type", color="warning", dismissable=True),
            dash.no_update,
            dash.no_update,
            dash.no_update
        )

    try:
        # Build parameters dictionary from inputs
        parameters = {}
        for param_id_dict, param_value in zip(param_ids, param_values):
            param_id = param_id_dict['param_id']
            parameters[param_id] = param_value

        # Save template using AnalysisTemplateManager
        template = AnalysisTemplateManager.save_template(
            template_name=template_name.strip(),
            analysis_type=analysis_type,
            parameters=parameters,
            description=description.strip() if description else "",
            created_by="",  # Could add user tracking later
            is_default=set_default
        )

        # Refresh template dropdown options
        templates = AnalysisTemplateManager.get_templates_by_type(analysis_type)
        options = []
        new_value = None

        for tmpl in templates:
            label = tmpl.template_name
            if tmpl.is_default:
                label += " (Default)"
                new_value = tmpl.id

            options.append({
                'label': label,
                'value': tmpl.id
            })

        # If the saved template is default, select it
        if set_default:
            new_value = template.id

        logging.info(f"Template '{template_name}' saved successfully (ID: {template.id})")

        return (
            dbc.Alert(
                [
                    html.I(className="bi bi-check-circle me-2"),
                    f"Template '{template_name}' saved successfully!"
                ],
                color="success",
                dismissable=True
            ),
            options,
            new_value,
            dbc.Alert(
                f"✅ Template '{template_name}' saved successfully!",
                color="success",
                dismissable=True,
                duration=4000
            )
        )

    except Exception as e:
        logging.error(f"Error saving template: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return (
            dbc.Alert(
                [
                    html.I(className="bi bi-exclamation-circle me-2"),
                    f"Error saving template: {str(e)}"
                ],
                color="danger",
                dismissable=True
            ),
            dash.no_update,
            dash.no_update,
            dbc.Alert(
                f"❌ Error saving template: {str(e)}",
                color="danger",
                dismissable=True,
                duration=5000
            )
        )


# ==================== STANDARDS TAB CALLBACK ====================

# Update Standards Tab when analysis is run
@app.callback(
    Output("standards-display-container", "children"),
    [Input("analysis-state", "data")],
    [State("selected-experiment", "data"),
     State("analysis-type-selector", "value")],
    prevent_initial_call=True
)
def update_standards_tab(analysis_state, experiment_id, analysis_type):
    """Display standard curves in the Standards tab after analysis is run"""
    # Check if analysis has been run
    if not analysis_state or not analysis_state.get('analysis_results'):
        return dbc.Alert(
            [
                html.I(className="bi bi-info-circle me-2"),
                "Run an analysis to generate standard curves"
            ],
            color="light"
        )

    # Only show for asymmetric analysis (which has standard curves)
    if analysis_type != 'ASYMMETRIC':
        return dbc.Alert(
            [
                html.I(className="bi bi-info-circle me-2"),
                "Standard curves are only available for Asymmetric Analysis"
            ],
            color="info"
        )

    try:
        # Get experiment
        experiment = OctetExperiment.objects.get(id=experiment_id)

        # Get parameters from analysis state
        parameters = analysis_state.get('current_parameters', {})

        # Recreate analyzer to get standard curve figure
        analyzer = AnalysisManager.create_analyzer(
            analysis_type=analysis_type,
            experiment=experiment,
            parameters=parameters
        )

        # Run analysis to populate results (if not already done)
        if not hasattr(analyzer, 'results') or not analyzer.results:
            analyzer.analyze()

        # Get standard curves figure
        standard_fig = analyzer.get_standard_curves_figure()

        if standard_fig:
            return html.Div([
                dcc.Graph(figure=standard_fig, style={'height': '700px'})
            ])
        else:
            return dbc.Alert(
                [
                    html.I(className="bi bi-exclamation-triangle me-2"),
                    "No standard curves available. Make sure your experiment has standard samples with concentrations defined."
                ],
                color="warning"
            )

    except Exception as e:
        logging.error(f"Error displaying standard curves: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return dbc.Alert(
            [
                html.I(className="bi bi-exclamation-circle me-2"),
                f"Error loading standard curves: {str(e)}"
            ],
            color="danger"
        )


# ==================== ASYMMETRIC-SPECIFIC CALLBACKS ====================
# (Sample comparison functionality removed per user request)
