"""
Layout for Plasma Stability SEC Analysis App V6
Enhanced with workflow guidance, theme system, and improved UX
"""

from dash import html, dcc
import dash_bootstrap_components as dbc
from .config import COLORS, SPACING, TYPOGRAPHY, STYLES, RADIUS
from .config.styles import merge_styles
from .components.workflow_stepper import create_workflow_stepper

app_layout = html.Div([
    # Data stores
    dcc.Store(id='template-data-store', data=None),
    dcc.Store(id='summary-config-store', data=None),  # Slide configuration
    dcc.Store(id='analysis-results-store', data=None),
    dcc.Store(id='channel-settings-store', data=['channel_1']),
    dcc.Store(id='show-trend-store', data=False),
    dcc.Store(id='x-axis-range-store', data=[0, 6]),
    dcc.Store(id='image-height-store', data=225),
    dcc.Store(id='plot-width-store', data=600),
    dcc.Store(id='plot-mode-store', data='subplots'),
    dcc.Store(id='sample-lookup-results-store', data=None),
    dcc.Store(id='workflow-state-store', data=0),  # V6: Track workflow progress (0-4)

    # Interactive Workflow Stepper - V6 Enhancement
    create_workflow_stepper(current_step=0),

    # Status and Helper Section (directly below stepper)
    html.Div(
        style={'maxWidth': 'min(1400px, 95vw)', 'margin': '0 auto', 'padding': f"0 {SPACING['xl']} {SPACING['lg']} {SPACING['xl']}"},
        children=[
            # Upload Status
            html.Div(id='upload-status', style={'marginBottom': SPACING['sm'], 'textAlign': 'center'}),

            # Main Workflow Actions
            html.Div([
                # Download Template Button
                html.Button([
                    html.I(className="fas fa-download", style={'marginRight': SPACING['xs']}),
                    "Download Template"
                ], id='download-template-btn', className='btn-lg', style={
                    'backgroundColor': COLORS['success'],
                    'color': COLORS['white'],
                    'border': 'none',
                    'padding': f"{SPACING['sm']} {SPACING['lg']}",
                    'fontSize': TYPOGRAPHY['size_base'],
                    'borderRadius': RADIUS['md'],
                    'cursor': 'pointer',
                    'fontWeight': TYPOGRAPHY['weight_semibold'],
                    'transition': 'all 0.2s',
                    'marginRight': SPACING['md']
                }),

                # Upload Template Area
                dcc.Upload(
                    id='upload-template',
                    children=html.Button([
                        html.I(className="fas fa-upload", style={'marginRight': SPACING['xs']}),
                        "Upload Template"
                    ], style={
                        'backgroundColor': COLORS['primary'],
                        'color': COLORS['white'],
                        'border': 'none',
                        'padding': f"{SPACING['sm']} {SPACING['lg']}",
                        'fontSize': TYPOGRAPHY['size_base'],
                        'borderRadius': RADIUS['md'],
                        'cursor': 'pointer',
                        'fontWeight': TYPOGRAPHY['weight_semibold'],
                        'transition': 'all 0.2s',
                        'marginRight': SPACING['md']
                    }),
                    multiple=False
                ),

                # Export PowerPoint Button
                html.Button([
                    html.I(className="fas fa-file-powerpoint", style={'marginRight': SPACING['xs']}),
                    "Export PowerPoint"
                ], id='export-ppt-btn', className='btn-lg', style={
                    'backgroundColor': COLORS['warning'],
                    'color': COLORS['white'],
                    'border': 'none',
                    'padding': f"{SPACING['sm']} {SPACING['lg']}",
                    'fontSize': TYPOGRAPHY['size_base'],
                    'borderRadius': RADIUS['md'],
                    'cursor': 'pointer',
                    'fontWeight': TYPOGRAPHY['weight_semibold'],
                    'transition': 'all 0.2s',
                    'marginRight': SPACING['md']
                }),

                # Export All to Excel Button
                html.Button([
                    html.I(className="fas fa-file-excel", style={'marginRight': SPACING['xs']}),
                    "Export All to Excel"
                ], id='export-excel-btn', className='btn-lg', style={
                    'backgroundColor': COLORS['success'],
                    'color': COLORS['white'],
                    'border': 'none',
                    'padding': f"{SPACING['sm']} {SPACING['lg']}",
                    'fontSize': TYPOGRAPHY['size_base'],
                    'borderRadius': RADIUS['md'],
                    'cursor': 'pointer',
                    'fontWeight': TYPOGRAPHY['weight_semibold'],
                    'transition': 'all 0.2s'
                })
            ], style={'textAlign': 'center', 'marginBottom': SPACING['lg'], 'display': 'flex', 'justifyContent': 'center', 'alignItems': 'center'}),

            # Helper Actions (Sample ID Lookup & Settings)
            html.Div([
                html.Button([
                    html.I(className="fas fa-search", style={'marginRight': SPACING['xs']}),
                    "Sample ID Lookup"
                ], id='open-sample-lookup-modal-btn', className='btn-sm', style={
                    'backgroundColor': COLORS['info'],
                    'color': COLORS['white'],
                    'border': 'none',
                    'padding': f"{SPACING['xs']} {SPACING['md']}",
                    'fontSize': TYPOGRAPHY['size_sm'],
                    'borderRadius': RADIUS['md'],
                    'cursor': 'pointer',
                    'fontWeight': TYPOGRAPHY['weight_medium'],
                    'transition': 'all 0.2s',
                    'marginRight': SPACING['sm']
                }),
                html.Button([
                    html.I(className="fas fa-cog", style={'marginRight': SPACING['xs']}),
                    "Analysis Settings"
                ], id='open-settings-modal-btn', className='btn-sm', style={
                    'backgroundColor': COLORS['secondary'],
                    'color': COLORS['white'],
                    'border': 'none',
                    'padding': f"{SPACING['xs']} {SPACING['md']}",
                    'fontSize': TYPOGRAPHY['size_sm'],
                    'borderRadius': RADIUS['md'],
                    'cursor': 'pointer',
                    'fontWeight': TYPOGRAPHY['weight_medium'],
                    'transition': 'all 0.2s'
                })
            ], style={'textAlign': 'center', 'marginBottom': SPACING['md'], 'display': 'flex', 'justifyContent': 'center', 'gap': SPACING['sm']}),
            # Toast Notification Container
            html.Div(id='toast-container', style={
                'position': 'fixed',
                'top': '20px',
                'right': '20px',
                'zIndex': '9999'
            }),
            # PPT Export Loading Toast
            dbc.Toast(
                id="ppt-export-loading-toast",
                header="Generating PowerPoint",
                children=html.Div([
                    dbc.Spinner(size="sm", color="primary", spinner_style={'marginRight': '8px'}),
                    html.Span("This may take a moment... Please wait.")
                ], style={'display': 'flex', 'alignItems': 'center'}),
                is_open=False,
                dismissable=False,
                duration=None,
                icon="info",
                style={'position': 'fixed', 'top': 80, 'right': 20, 'minWidth': '350px', 'zIndex': 10000}
            )
        ]
    ),

    # Tabs
    html.Div(
        style={'maxWidth': 'min(1400px, 95vw)', 'margin': '0 auto', 'padding': f"0 {SPACING['xl']}"},
        children=[
            dcc.Tabs(
                id='main-tabs',
                value='tab-analysis',
                children=[
                    # Tab 1: Standard Analysis
                    dcc.Tab(
                        label='Standard Analysis',
                        value='tab-analysis',
                        style=merge_styles(STYLES['tab'], {'padding': f"{SPACING['md']} {SPACING['xl']}"}),
                        selected_style=merge_styles(
                            STYLES['tab'],
                            STYLES['tab_active'],
                            {'padding': f"{SPACING['md']} {SPACING['xl']}"}
                        ),
                        children=[
                            # Results Container with Loading Indicator
                            html.Div(
                                className='fade-in',
                                style={
                                    'backgroundColor': COLORS['bg_secondary'],
                                    'minHeight': 'calc(100vh - 300px)',
                                    'padding': SPACING['xl'],
                                    'borderRadius': '8px',
                                    'marginTop': SPACING['lg']
                                },
                                children=[
                                    dcc.Loading(
                                        children=[
                                            html.Div(id='results-container', children=[])
                                        ],
                                        type="default",
                                        color=COLORS['primary'],
                                        fullscreen=False
                                    )
                                ]
                            )
                        ]
                    ),
                    # Tab 2: Summary Tables
                    dcc.Tab(
                        label='Summary Tables',
                        value='tab-summary',
                        style=merge_styles(STYLES['tab'], {'padding': f"{SPACING['md']} {SPACING['xl']}"}),
                        selected_style=merge_styles(
                            STYLES['tab'],
                            STYLES['tab_active'],
                            {'padding': f"{SPACING['md']} {SPACING['xl']}"}
                        ),
                        children=[
                            html.Div(
                                className='fade-in',
                                style={'padding': SPACING['xl']},
                                children=[
                                    # Summary Tables Container
                                    html.Div(
                                        id='summary-tables-container',
                                        children=[
                                            html.Div(
                                                style={'textAlign': 'center', 'padding': '60px', 'color': COLORS['text_secondary']},
                                                children=[
                                                    html.I(className="fas fa-table fa-3x mb-3", style={'color': COLORS['gray_300']}),
                                                    html.P("Upload and analyze template data to view summary tables",
                                                           style=merge_styles(TYPOGRAPHY['body'], {'margin': '0'}))
                                                ]
                                            )
                                        ]
                                    )
                                ]
                            )
                        ]
                    )
                ]
            )
        ]
    ),

    # Settings Modal
    dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Analysis Settings"), style={'backgroundColor': '#f8fafc'}),
        dbc.ModalBody([
            dbc.Row([
                # Left Column
                dbc.Col([
                    html.Div(
                        style={'padding': '16px', 'backgroundColor': '#f8fafc', 'borderRadius': '12px',
                               'border': '2px solid #e5e7eb', 'marginBottom': '16px'},
                        children=[
                            html.Label("Channel Selection:", style={'fontWeight': '600', 'marginBottom': '10px',
                                                                   'display': 'block', 'fontSize': '14px'}),
                            dcc.RadioItems(
                                id='channel-checklist-ps',
                                options=[
                                    {'label': ' UV280 (280 nm)', 'value': 'channel_1'},
                                    {'label': ' UV214 (214 nm)', 'value': 'channel_2'}
                                ],
                                value='channel_1',
                                labelStyle={'display': 'block', 'marginBottom': '8px'}
                            )
                        ]
                    ),
                    html.Div(
                        style={'padding': '16px', 'backgroundColor': '#f8fafc', 'borderRadius': '12px',
                               'border': '2px solid #e5e7eb', 'marginBottom': '16px'},
                        children=[
                            html.Label("Peak Shading:", style={'fontWeight': '600', 'marginBottom': '10px',
                                                                      'display': 'block', 'fontSize': '14px'}),
                            dcc.Checklist(
                                id='shading-options-ps',
                                options=[
                                    {'label': ' Show Peak Regions (HMW, Monomer, LMW)', 'value': 'all'}
                                ],
                                value=[],
                                labelStyle={'display': 'block', 'marginBottom': '8px'}
                            ),
                            html.Small("Shades HMW (blue), Monomer (green), and LMW (orange) regions",
                                     style={'color': '#6b7280', 'fontSize': '12px'})
                        ]
                    ),
                    html.Div(
                        style={'padding': '16px', 'backgroundColor': '#f8fafc', 'borderRadius': '12px',
                               'border': '2px solid #e5e7eb', 'marginBottom': '16px'},
                        children=[
                            html.Label("Peak Droplines:", style={'fontWeight': '600', 'marginBottom': '10px',
                                                                        'display': 'block', 'fontSize': '14px'}),
                            dcc.Checklist(
                                id='dropline-options-ps',
                                options=[
                                    {'label': ' Show Peak Boundaries (Start/Stop)', 'value': 'all'}
                                ],
                                value=[],
                                labelStyle={'display': 'block', 'marginBottom': '8px'}
                            ),
                            html.Small("Shows vertical lines at peak start and stop times",
                                     style={'color': '#6b7280', 'fontSize': '12px'})
                        ]
                    ),
                    html.Div(
                        style={'padding': '16px', 'backgroundColor': '#f8fafc', 'borderRadius': '12px',
                               'border': '2px solid #e5e7eb', 'marginBottom': '16px'},
                        children=[
                            html.Label("Other Display Options:", style={'fontWeight': '600', 'marginBottom': '10px',
                                                                        'display': 'block', 'fontSize': '14px'}),
                            dcc.Checklist(
                                id='other-options-ps',
                                options=[
                                    {'label': ' Show Percentages on Plot', 'value': 'percentages'}
                                ],
                                value=[],
                                labelStyle={'display': 'block', 'marginBottom': '8px'}
                            )
                        ]
                    ),
                    html.Div(
                        style={'padding': '16px', 'backgroundColor': '#f8fafc', 'borderRadius': '12px',
                               'border': '2px solid #e5e7eb'},
                        children=[
                            html.Label("Plot Mode:", style={'fontWeight': '600', 'marginBottom': '10px',
                                                            'display': 'block', 'fontSize': '14px'}),
                            dcc.RadioItems(
                                id='plot-mode-radio',
                                options=[
                                    {'label': ' Overlay (Side-by-Side)', 'value': 'overlay'},
                                    {'label': ' Subplots (3×2 Grid)', 'value': 'subplots'}
                                ],
                                value='subplots',  # Default to subplots
                                labelStyle={'display': 'block', 'marginBottom': '8px'}
                            ),
                            html.P("Subplots: 3 rows (days) × 2 columns (Buffer/Plasma) with shared x-axis",
                                   style={'fontSize': '11px', 'color': '#6b7280', 'marginTop': '8px', 'marginBottom': '0'})
                        ]
                    )
                ], width=6),
                # Right Column
                dbc.Col([
                    html.Div(
                        style={'padding': '16px', 'backgroundColor': '#f8fafc', 'borderRadius': '12px',
                               'border': '2px solid #e5e7eb', 'marginBottom': '16px'},
                        children=[
                            html.Label("Display Options:", style={'fontWeight': '600', 'marginBottom': '10px',
                                                                  'display': 'block', 'fontSize': '14px'}),
                            dcc.Checklist(
                                id='display-options-ps',
                                options=[
                                    {'label': ' Show Stability Trend Plot', 'value': 'show_trend'}
                                ],
                                value=[],
                                labelStyle={'display': 'block', 'marginBottom': '8px'}
                            )
                        ]
                    ),
                    html.Div(
                        style={'padding': '16px', 'backgroundColor': '#f8fafc', 'borderRadius': '12px',
                               'border': '2px solid #e5e7eb', 'marginBottom': '16px'},
                        children=[
                            html.Label("X-Axis Range (minutes):", style={'fontWeight': '600', 'marginBottom': '10px',
                                                                          'display': 'block', 'fontSize': '14px'}),
                            html.Div(
                                style={'display': 'flex', 'gap': '12px', 'alignItems': 'center'},
                                children=[
                                    html.Div([
                                        html.Label("Min:", style={'fontSize': '12px', 'marginBottom': '4px'}),
                                        dcc.Input(
                                            id='x-axis-min-input',
                                            type='number',
                                            value=0,
                                            min=0,
                                            step=0.5,
                                            style={'width': '80px', 'padding': '6px', 'borderRadius': '4px', 'border': '1px solid #d1d5db'}
                                        )
                                    ]),
                                    html.Div([
                                        html.Label("Max:", style={'fontSize': '12px', 'marginBottom': '4px'}),
                                        dcc.Input(
                                            id='x-axis-max-input',
                                            type='number',
                                            value=6,
                                            min=0,
                                            step=0.5,
                                            style={'width': '80px', 'padding': '6px', 'borderRadius': '4px', 'border': '1px solid #d1d5db'}
                                        )
                                    ])
                                ]
                            )
                        ]
                    ),
                    html.Div(
                        style={'padding': '16px', 'backgroundColor': '#f8fafc', 'borderRadius': '12px',
                               'border': '2px solid #e5e7eb', 'marginBottom': '16px'},
                        children=[
                            html.Label("Image Height (px):", style={'fontWeight': '600', 'marginBottom': '10px',
                                                                    'display': 'block', 'fontSize': '14px'}),
                            dcc.Input(
                                id='image-height-input',
                                type='number',
                                value=225,
                                min=100,
                                max=600,
                                step=10,
                                style={'width': '100px', 'padding': '6px', 'borderRadius': '4px', 'border': '1px solid #d1d5db'}
                            )
                        ]
                    ),
                    html.Div(
                        style={'padding': '16px', 'backgroundColor': '#f8fafc', 'borderRadius': '12px',
                               'border': '2px solid #e5e7eb'},
                        children=[
                            html.Label("Plot Height (px):", style={'fontWeight': '600', 'marginBottom': '10px',
                                                                   'display': 'block', 'fontSize': '14px'}),
                            dcc.Input(
                                id='plot-height-input',
                                type='number',
                                value=600,
                                min=400,
                                max=1200,
                                step=50,
                                style={'width': '100px', 'padding': '6px', 'borderRadius': '4px', 'border': '1px solid #d1d5db'}
                            )
                        ]
                    )
                ], width=6)
            ])
        ]),
        dbc.ModalFooter([
            html.Button("Apply Settings", id='apply-settings-btn', style={
                'backgroundColor': '#2563eb', 'color': 'white', 'border': 'none',
                'padding': '12px 32px', 'fontSize': '15px', 'cursor': 'pointer',
                'borderRadius': '8px', 'fontWeight': '700',
                'boxShadow': '0 4px 12px rgba(37, 99, 235, 0.3)'
            })
        ])
    ], id='settings-modal', size='lg', is_open=False),

    # Sample ID Lookup Modal
    dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Sample ID Lookup Tool"), style={'backgroundColor': '#f8fafc'}),
        dbc.ModalBody([
            html.Div(
                style={'padding': '16px'},
                children=[
                    # Description
                    dbc.Card([
                        dbc.CardBody([
                            html.P([
                                "Upload a template with Sample IDs to automatically look up Result IDs. ",
                                "The tool will validate Sample ID/Result ID pairs and flag duplicates."
                            ], className="mb-0", style={'fontSize': '14px'})
                        ])
                    ], className="mb-4", style={'backgroundColor': '#f0f9ff', 'border': '1px solid #bfdbfe'}),

                    # Upload Section
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Upload Template", className="mb-3"),
                            dcc.Upload(
                                id='sample-lookup-upload',
                                children=html.Div([
                                    html.I(className="fas fa-cloud-upload-alt fa-2x mb-2", style={'color': '#2563eb'}),
                                    html.P("Drag and drop or click to select template file", className="mb-1", style={'fontSize': '13px'}),
                                    html.P("Excel format (.xlsx)", style={'fontSize': '11px', 'color': '#6b7280'})
                                ], style={'textAlign': 'center', 'padding': '30px'}),
                                style={
                                    'border': '2px dashed #cbd5e1',
                                    'borderRadius': '8px',
                                    'cursor': 'pointer',
                                    'backgroundColor': '#f8fafc'
                                },
                                multiple=False
                            )
                        ])
                    ], className="mb-3"),

                    # Status Display
                    html.Div(id='sample-lookup-status', children=[]),

                    # Download Section
                    html.Div(
                        id='sample-lookup-download-section',
                        style={'display': 'none'},
                        children=[
                            dbc.Card([
                                dbc.CardBody([
                                    html.H6("Download Enhanced Template", className="mb-2"),
                                    html.P("Download the template with populated Result IDs and validation information.",
                                           style={'fontSize': '13px', 'marginBottom': '12px'}),
                                    html.Button(
                                        "Download Excel",
                                        id='sample-lookup-download-btn',
                                        className="btn btn-success",
                                        style={
                                            'backgroundColor': '#10b981',
                                            'border': 'none',
                                            'padding': '10px 28px',
                                            'fontSize': '14px',
                                            'fontWeight': '600',
                                            'borderRadius': '8px'
                                        }
                                    )
                                ])
                            ], className="mb-3"),
                        ]
                    ),

                    # Preview Section
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Preview", className="mb-3"),
                            html.Div(id='sample-lookup-preview-table')
                        ])
                    ])
                ]
            )
        ]),
        dbc.ModalFooter([
            html.Button("Close", id='close-sample-lookup-modal-btn', style={
                'backgroundColor': '#6b7280', 'color': 'white', 'border': 'none',
                'padding': '10px 24px', 'fontSize': '14px', 'cursor': 'pointer',
                'borderRadius': '8px', 'fontWeight': '600'
            })
        ])
    ], id='sample-lookup-modal', size='xl', is_open=False),

    # Downloads
    dcc.Download(id='download-template'),
    dcc.Download(id='download-ppt'),
    dcc.Download(id='download-excel'),
    dcc.Download(id='sample-lookup-download')
])