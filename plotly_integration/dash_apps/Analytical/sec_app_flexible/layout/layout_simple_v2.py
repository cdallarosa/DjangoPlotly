"""
Simplified SEC App Layout - Version 2
Modal-based configuration with side-by-side reference table
"""

from dash import html, dcc, dash_table
import plotly.graph_objects as go

# Layout for the simplified SEC app
app_layout = html.Div([
    # Data stores
    dcc.Store(id='table-data-store', data=[]),
    dcc.Store(id='id-type-store', data='result_id'),
    dcc.Store(id='plot-figures-store', data={}),
    dcc.Store(id='hmw-table-store', data=[]),
    dcc.Store(id='input-mode-store', data='excel'),  # Default to Excel mode

    # Header section
    html.Div(
        style={
            'padding': '20px',
            'backgroundColor': '#ffffff',
            'borderBottom': '2px solid #e3e6ea',
            'boxShadow': '0 2px 8px rgba(0,0,0,0.08)',
            'display': 'flex',
            'justifyContent': 'space-between',
            'alignItems': 'center'
        },
        children=[
            html.Div([
                html.H2("SEC Plotting Tool", style={
                    'margin': '0 0 5px 0',
                    'color': '#2563eb',
                    'fontSize': '28px',
                    'fontWeight': '700'
                }),
                html.P("Configure and generate individual SEC plots", style={
                    'margin': '0',
                    'color': '#6b7280',
                    'fontSize': '14px'
                })
            ]),
            html.Button([
                html.Span("⚙️ ", style={'marginRight': '8px'}),
                "Configure Samples"
            ], id='open-config-modal-btn', style={
                'backgroundColor': '#2563eb',
                'color': 'white',
                'border': 'none',
                'padding': '14px 28px',
                'fontSize': '16px',
                'cursor': 'pointer',
                'borderRadius': '12px',
                'fontWeight': '700',
                'boxShadow': '0 4px 12px rgba(37, 99, 235, 0.3)'
            })
        ]
    ),

    # Configuration Modal
    html.Div(
        id='config-modal',
        style={'display': 'none'},
        children=[
            html.Div(
                style={
                    'position': 'fixed',
                    'zIndex': '1000',
                    'left': '0',
                    'top': '0',
                    'width': '100%',
                    'height': '100%',
                    'backgroundColor': 'rgba(0,0,0,0.6)',
                    'backdropFilter': 'blur(4px)',
                    'overflow': 'auto'
                },
                children=[
                    html.Div(
                        style={
                            'backgroundColor': 'white',
                            'margin': '40px auto',
                            'padding': '32px',
                            'borderRadius': '20px',
                            'width': '95%',
                            'maxWidth': '1800px',
                            'maxHeight': '90vh',
                            'overflow': 'auto',
                            'boxShadow': '0 25px 50px -12px rgba(0,0,0,0.25)'
                        },
                        children=[
                            # Modal Header
                            html.Div(
                                style={
                                    'display': 'flex',
                                    'justifyContent': 'space-between',
                                    'alignItems': 'center',
                                    'marginBottom': '24px',
                                    'borderBottom': '2px solid #e5e7eb',
                                    'paddingBottom': '16px'
                                },
                                children=[
                                    html.H3("Sample Configuration", style={
                                        'margin': '0',
                                        'color': '#2563eb',
                                        'fontSize': '24px',
                                        'fontWeight': '700'
                                    }),
                                    html.Button("×", id='close-config-modal-btn', style={
                                        'background': '#f3f4f6',
                                        'border': 'none',
                                        'fontSize': '32px',
                                        'cursor': 'pointer',
                                        'color': '#6b7280',
                                        'width': '40px',
                                        'height': '40px',
                                        'borderRadius': '50%',
                                        'display': 'flex',
                                        'alignItems': 'center',
                                        'justifyContent': 'center',
                                        'lineHeight': '1'
                                    })
                                ]
                            ),

                            # Input Mode Selection
                            html.Div(
                                style={'marginBottom': '20px', 'padding': '16px', 'backgroundColor': '#f8fafc', 'borderRadius': '8px'},
                                children=[
                                    # Row container for Input Mode and ID Type
                                    html.Div(
                                        style={'display': 'grid', 'gridTemplateColumns': '1fr 1fr', 'gap': '24px'},
                                        children=[
                                            # Left: Input Mode
                                            html.Div([
                                                html.Label("Input Mode:", style={
                                                    'fontWeight': '600',
                                                    'color': '#374151',
                                                    'fontSize': '14px',
                                                    'marginBottom': '8px',
                                                    'display': 'block'
                                                }),
                                                dcc.RadioItems(
                                                    id='input-mode-selector',
                                                    options=[
                                                        {'label': ' Interactive Table', 'value': 'datatable'},
                                                        {'label': ' Excel Upload', 'value': 'excel'}
                                                    ],
                                                    value='excel',  # Default to Excel mode
                                                    labelStyle={'display': 'block', 'marginBottom': '6px'}
                                                )
                                            ]),
                                            # Right: ID Type
                                            html.Div([
                                                html.Label("ID Type:", style={
                                                    'fontWeight': '600',
                                                    'color': '#374151',
                                                    'fontSize': '14px',
                                                    'marginBottom': '8px',
                                                    'display': 'block'
                                                }),
                                                dcc.Dropdown(
                                                    id='id-type-dropdown',
                                                    options=[
                                                        {'label': 'Result ID', 'value': 'result_id'},
                                                        {'label': 'Sample ID', 'value': 'sample_id'}
                                                    ],
                                                    value='result_id',
                                                    clearable=False
                                                )
                                            ])
                                        ]
                                    )
                                ]
                            ),

                            # Side-by-side tables container
                            html.Div(
                                style={
                                    'display': 'grid',
                                    'gridTemplateColumns': '1fr 1fr',
                                    'gap': '24px',
                                    'marginBottom': '24px'
                                },
                                children=[
                                    # Left Column - Configuration (DataTable or Excel mode)
                                    html.Div(
                                        children=[
                                            # Configuration Table - DataTable Mode
                                            html.Div(
                                                id='datatable-mode-section',
                                                style={
                                                    'backgroundColor': '#f8fafc',
                                                    'borderRadius': '12px',
                                                    'padding': '20px',
                                                    'border': '2px solid #e5e7eb',
                                                    'display': 'block'  # Visible by default
                                                },
                                                children=[
                                            html.Div(
                                                style={
                                                    'display': 'flex',
                                                    'justifyContent': 'space-between',
                                                    'alignItems': 'center',
                                                    'marginBottom': '16px'
                                                },
                                                children=[
                                                    html.H4("Configuration", style={
                                                        'margin': '0',
                                                        'color': '#374151',
                                                        'fontSize': '18px',
                                                        'fontWeight': '600'
                                                    }),
                                                    html.Div(
                                                        style={'display': 'flex', 'gap': '8px'},
                                                        children=[
                                                            html.Button("➕", id='add-row-btn', title="Add Row", style={
                                                                'backgroundColor': '#059669',
                                                                'color': 'white',
                                                                'border': 'none',
                                                                'padding': '8px 12px',
                                                                'fontSize': '16px',
                                                                'cursor': 'pointer',
                                                                'borderRadius': '6px',
                                                                'fontWeight': '600'
                                                            }),
                                                            html.Button("📋", id='load-sample-btn', title="Load Sample", style={
                                                                'backgroundColor': '#6b7280',
                                                                'color': 'white',
                                                                'border': 'none',
                                                                'padding': '8px 12px',
                                                                'fontSize': '16px',
                                                                'cursor': 'pointer',
                                                                'borderRadius': '6px',
                                                                'fontWeight': '600'
                                                            }),
                                                            html.Button("🗑️", id='clear-table-btn', title="Clear All", style={
                                                                'backgroundColor': '#dc2626',
                                                                'color': 'white',
                                                                'border': 'none',
                                                                'padding': '8px 12px',
                                                                'fontSize': '16px',
                                                                'cursor': 'pointer',
                                                                'borderRadius': '6px',
                                                                'fontWeight': '600'
                                                            })
                                                        ]
                                                    )
                                                ]
                                            ),

                                            # Alert
                                            html.Div(id='table-alert', style={'display': 'none'}),

                                            # Peak Mode Info
                                            html.Div(
                                                style={
                                                    'backgroundColor': '#eff6ff',
                                                    'border': '1px solid #93c5fd',
                                                    'borderRadius': '8px',
                                                    'padding': '12px',
                                                    'marginBottom': '12px',
                                                    'fontSize': '12px',
                                                    'color': '#1e40af'
                                                },
                                                children=[
                                                    html.Div([
                                                        html.Strong("Peak Mode Options:"),
                                                    ], style={'marginBottom': '6px'}),
                                                    html.Div([
                                                        html.Span("1", style={'fontWeight': 'bold', 'marginRight': '6px'}),
                                                        "= Highest Peak (each sample uses its own highest peak as monomer)"
                                                    ], style={'marginBottom': '4px'}),
                                                    html.Div([
                                                        html.Span("2", style={'fontWeight': 'bold', 'marginRight': '6px'}),
                                                        "= Aligned to Reference (finds highest peak across all samples in plot, then aligns other samples to that reference)"
                                                    ])
                                                ]
                                            ),

                                            # Configuration Table
                                            dash_table.DataTable(
                                                id='config-table',
                                                columns=[
                                                    {'name': 'Project ID', 'id': 'project_id', 'type': 'text', 'editable': True},
                                                    {'name': 'Sample/Result ID', 'id': 'sample_result_id', 'type': 'text', 'editable': True},
                                                    {'name': 'System Name', 'id': 'system_name', 'type': 'text', 'editable': True},
                                                    {'name': 'Label', 'id': 'label', 'type': 'text', 'editable': True},
                                                    {'name': 'Plot #', 'id': 'plot_number', 'type': 'numeric', 'editable': True},
                                                    {'name': 'Peak Mode (1 or 2)', 'id': 'peak_mode', 'type': 'numeric', 'editable': True}
                                                ],
                                                data=[
                                                    {'project_id': '', 'sample_result_id': '', 'system_name': '', 'label': '', 'plot_number': 1, 'peak_mode': 1}
                                                ],
                                                editable=True,
                                                row_deletable=True,
                                                style_table={'maxHeight': '500px', 'overflowY': 'auto'},
                                                style_cell={
                                                    'textAlign': 'left',
                                                    'padding': '10px',
                                                    'fontSize': '13px',
                                                    'fontFamily': 'system-ui',
                                                    'border': '1px solid #e5e7eb'
                                                },
                                                style_header={
                                                    'backgroundColor': '#374151',
                                                    'color': 'white',
                                                    'fontWeight': '700',
                                                    'fontSize': '12px',
                                                    'textTransform': 'uppercase'
                                                },
                                                style_data={
                                                    'backgroundColor': 'white',
                                                    'color': '#374151'
                                                },
                                                style_data_conditional=[
                                                    {'if': {'row_index': 'odd'}, 'backgroundColor': '#f9fafb'}
                                                ],
                                                page_action='none',
                                                fixed_rows={'headers': True}
                                                )
                                            ]
                                        ),

                                        # Excel Upload Mode
                                        html.Div(
                                            id='excel-mode-section',
                                            style={
                                                'backgroundColor': '#f8fafc',
                                                'borderRadius': '12px',
                                                'padding': '20px',
                                                'border': '2px solid #e5e7eb',
                                                'display': 'none'  # Hidden by default
                                            },
                                            children=[
                                            html.H4("Excel Upload", style={
                                                'margin': '0 0 16px 0',
                                                'color': '#374151',
                                                'fontSize': '18px',
                                                'fontWeight': '600'
                                            }),

                                            # Download Template Button
                                            html.Div([
                                                html.Button([
                                                    html.Span("📥 ", style={'marginRight': '8px'}),
                                                    "Download Template"
                                                ], id='download-template-btn', style={
                                                    'backgroundColor': '#2563eb',
                                                    'color': 'white',
                                                    'border': 'none',
                                                    'padding': '12px 24px',
                                                    'fontSize': '14px',
                                                    'cursor': 'pointer',
                                                    'borderRadius': '8px',
                                                    'fontWeight': '600',
                                                    'marginBottom': '16px',
                                                    'width': '100%'
                                                }),
                                                dcc.Download(id='download-excel-template')
                                            ]),

                                            # Upload Section
                                            html.Div([
                                                html.Label("Upload Excel Template:", style={
                                                    'fontWeight': '600',
                                                    'color': '#374151',
                                                    'fontSize': '14px',
                                                    'marginBottom': '8px',
                                                    'display': 'block'
                                                }),
                                                dcc.Upload(
                                                    id='upload-excel-template',
                                                    children=html.Div([
                                                        html.Span("📤 ", style={'fontSize': '24px', 'marginBottom': '8px', 'display': 'block'}),
                                                        'Drag and Drop or ',
                                                        html.A('Select Excel File', style={'color': '#2563eb', 'fontWeight': '600'})
                                                    ]),
                                                    style={
                                                        'width': '100%',
                                                        'height': '120px',
                                                        'lineHeight': '120px',
                                                        'borderWidth': '2px',
                                                        'borderStyle': 'dashed',
                                                        'borderRadius': '8px',
                                                        'borderColor': '#cbd5e1',
                                                        'textAlign': 'center',
                                                        'backgroundColor': 'white',
                                                        'cursor': 'pointer',
                                                        'transition': 'all 0.3s ease'
                                                    },
                                                    multiple=False
                                                ),
                                            ], style={'marginBottom': '16px'}),

                                            # Upload Status
                                            html.Div(id='upload-status', style={'marginBottom': '12px'}),

                                            # Preview
                                            html.Div(id='excel-preview'),

                                            # Info box
                                            html.Div([
                                                html.P([
                                                    html.Strong("Required Columns:"),
                                                    html.Br(),
                                                    "• project_id",
                                                    html.Br(),
                                                    "• sample_result_id",
                                                    html.Br(),
                                                    "• system_name",
                                                    html.Br(),
                                                    "• label",
                                                    html.Br(),
                                                    "• plot_number",
                                                    html.Br(),
                                                    "• peak_mode"
                                                ], style={'margin': '0', 'fontSize': '12px', 'color': '#6b7280'})
                                            ], style={
                                                'padding': '12px',
                                                'backgroundColor': '#eff6ff',
                                                'border': '1px solid #93c5fd',
                                                'borderRadius': '8px',
                                                'marginTop': '16px'
                                            })
                                        ]
                                        )
                                    ]),

                                    # Right Column - Reference Table
                                    html.Div(
                                        style={
                                            'backgroundColor': '#f8fafc',
                                            'borderRadius': '12px',
                                            'padding': '20px',
                                            'border': '2px solid #e5e7eb'
                                        },
                                        children=[
                                            html.H4("Reference - Available Samples", style={
                                                'margin': '0 0 16px 0',
                                                'color': '#374151',
                                                'fontSize': '18px',
                                                'fontWeight': '600'
                                            }),

                                            # Filters
                                            html.Div(
                                                style={'marginBottom': '16px', 'display': 'flex', 'gap': '12px', 'flexWrap': 'wrap'},
                                                children=[
                                                    html.Div([
                                                        html.Label("Sample Type:", style={
                                                            'fontSize': '12px',
                                                            'fontWeight': '600',
                                                            'color': '#6b7280',
                                                            'display': 'block',
                                                            'marginBottom': '4px'
                                                        }),
                                                        dcc.Dropdown(
                                                            id='sample-type-filter',
                                                            options=[
                                                                {'label': 'All', 'value': 'all'},
                                                                {'label': 'UP', 'value': 'UP'},
                                                                {'label': 'UPFB', 'value': 'UPFB'},
                                                                {'label': 'FB', 'value': 'FB'},
                                                                {'label': 'PD', 'value': 'PD'},
                                                                {'label': 'FD', 'value': 'FD'}
                                                            ],
                                                            value='all',
                                                            clearable=False,
                                                            style={'width': '120px'}
                                                        )
                                                    ]),
                                                    html.Div([
                                                        html.Label("Sample Set:", style={
                                                            'fontSize': '12px',
                                                            'fontWeight': '600',
                                                            'color': '#6b7280',
                                                            'display': 'block',
                                                            'marginBottom': '4px'
                                                        }),
                                                        dcc.Dropdown(
                                                            id='sample-set-filter',
                                                            options=[{'label': 'All', 'value': 'all'}],
                                                            value='all',
                                                            clearable=False,
                                                            style={'width': '200px'}
                                                        )
                                                    ])
                                                ]
                                            ),

                                            # Reference Table
                                            dash_table.DataTable(
                                                id='reference-table',
                                                columns=[
                                                    {'name': 'Result ID', 'id': 'result_id'},
                                                    {'name': 'System Name', 'id': 'system_name'},
                                                    {'name': 'Sample Name', 'id': 'sample_name'},
                                                    {'name': 'Sample Set', 'id': 'sample_set_name'},
                                                    {'name': 'Sample Set ID', 'id': 'sample_set_id'},
                                                    {'name': 'Date Acquired', 'id': 'date_acquired'}
                                                ],
                                                data=[],
                                                page_size=20,
                                                sort_action='native',
                                                filter_action='native',
                                                style_table={'maxHeight': '500px', 'overflowY': 'auto'},
                                                style_cell={
                                                    'textAlign': 'left',
                                                    'padding': '10px',
                                                    'fontSize': '12px',
                                                    'fontFamily': 'system-ui',
                                                    'border': '1px solid #e5e7eb',
                                                    'overflow': 'hidden',
                                                    'textOverflow': 'ellipsis',
                                                    'maxWidth': 0
                                                },
                                                style_header={
                                                    'backgroundColor': '#374151',
                                                    'color': 'white',
                                                    'fontWeight': '700',
                                                    'fontSize': '11px',
                                                    'textTransform': 'uppercase'
                                                },
                                                style_data={
                                                    'backgroundColor': 'white',
                                                    'color': '#374151'
                                                },
                                                style_data_conditional=[
                                                    {'if': {'row_index': 'odd'}, 'backgroundColor': '#f9fafb'}
                                                ],
                                                fixed_rows={'headers': True}
                                            )
                                        ]
                                    )
                                ]
                            ),

                            # Modal Footer
                            html.Div(
                                style={
                                    'display': 'flex',
                                    'justifyContent': 'flex-end',
                                    'gap': '12px',
                                    'paddingTop': '16px',
                                    'borderTop': '2px solid #e5e7eb'
                                },
                                children=[
                                    html.Button("Cancel", id='cancel-config-btn', style={
                                        'backgroundColor': '#6b7280',
                                        'color': 'white',
                                        'border': 'none',
                                        'padding': '12px 24px',
                                        'fontSize': '14px',
                                        'cursor': 'pointer',
                                        'borderRadius': '8px',
                                        'fontWeight': '600'
                                    }),
                                    html.Button("Apply Configuration", id='apply-config-btn', style={
                                        'backgroundColor': '#2563eb',
                                        'color': 'white',
                                        'border': 'none',
                                        'padding': '12px 24px',
                                        'fontSize': '14px',
                                        'cursor': 'pointer',
                                        'borderRadius': '8px',
                                        'fontWeight': '600',
                                        'boxShadow': '0 4px 12px rgba(37, 99, 235, 0.3)'
                                    })
                                ]
                            )
                        ]
                    )
                ]
            )
        ]
    ),

    # Main content area with side-by-side layout
    html.Div(
        style={
            'display': 'flex',
            'padding': '24px',
            'backgroundColor': '#f1f5f9',
            'minHeight': 'calc(100vh - 100px)',
            'gap': '24px'
        },
        children=[
            # Left - Plot Display and Results
            html.Div(
                style={'flex': '1', 'minWidth': '0'},
                children=[
                    # Plots Container
                    html.Div(
                        id='plots-container',
                        children=[
                            html.Div(
                                style={
                                    'backgroundColor': 'white',
                                    'borderRadius': '16px',
                                    'padding': '40px',
                                    'boxShadow': '0 4px 12px rgba(0,0,0,0.08)',
                                    'textAlign': 'center'
                                },
                                children=[
                                    html.P("⚙️ Click 'Configure Samples' to get started",
                                           style={'color': '#6b7280', 'fontSize': '16px', 'margin': '0'})
                                ]
                            )
                        ]
                    ),

                    # Results Tables Container
                    html.Div(
                        id='results-container',
                        style={'marginTop': '24px'},
                        children=[]
                    )
                ]
            ),

            # Right - Plot Settings
            html.Div(
                style={
                    'width': '320px',
                    'flexShrink': '0'
                },
                children=[
                    html.Div(
                        style={
                            'backgroundColor': 'white',
                            'borderRadius': '16px',
                            'padding': '24px',
                            'boxShadow': '0 4px 12px rgba(0,0,0,0.08)',
                            'position': 'sticky',
                            'top': '24px'
                        },
                        children=[
                            html.H4("Plot Settings", style={
                                'margin': '0 0 20px 0',
                                'color': '#374151',
                                'fontSize': '18px',
                                'fontWeight': '600'
                            }),

                            # Plot Selection
                            html.Div([
                                html.Label("Display:", style={'fontWeight': '600', 'marginBottom': '8px',
                                                             'display': 'block', 'color': '#374151', 'fontSize': '14px'}),
                                dcc.Dropdown(
                                    id='plot-selector',
                                    options=[{'label': 'All Plots', 'value': 'all'}],
                                    value='all',
                                    clearable=False,
                                    style={'marginBottom': '20px'}
                                )
                            ]),

                            html.Hr(style={'margin': '20px 0', 'borderColor': '#e5e7eb'}),

                            # Channel Selection
                            html.Div([
                                html.Label("Channels:", style={'fontWeight': '600', 'marginBottom': '10px',
                                                               'display': 'block', 'color': '#374151'}),
                                dcc.Checklist(
                                    id='channel-checklist',
                                    options=[
                                        {'label': ' UV280 (280 nm)', 'value': 'channel_1'},
                                        {'label': ' UV214 (214 nm)', 'value': 'channel_2'},
                                        {'label': ' Pressure', 'value': 'channel_3'}
                                    ],
                                    value=['channel_1'],
                                    style={'marginBottom': '15px'},
                                    labelStyle={'display': 'block', 'marginBottom': '8px'}
                                )
                            ]),

                            html.Hr(style={'margin': '20px 0', 'borderColor': '#e5e7eb'}),

                            # Peak Analysis
                            html.Div([
                                html.Label("Peak Analysis:", style={'fontWeight': '600', 'marginBottom': '10px',
                                                                   'display': 'block', 'color': '#374151'}),
                                dcc.Checklist(
                                    id='peak-analysis-checklist',
                                    options=[
                                        {'label': ' Enable Peak Shading', 'value': 'enable_shading'},
                                        {'label': ' Show Percentages', 'value': 'show_percentages'}
                                    ],
                                    value=[],  # Off by default
                                    labelStyle={'display': 'block', 'marginBottom': '8px'}
                                )
                            ]),

                            html.Hr(style={'margin': '20px 0', 'borderColor': '#e5e7eb'}),

                            # Normalization
                            html.Div([
                                html.Label("Normalization:", style={'fontWeight': '600', 'marginBottom': '10px',
                                                                   'display': 'block', 'color': '#374151'}),
                                dcc.Checklist(
                                    id='normalize-checkbox',
                                    options=[
                                        {'label': ' Scale to Maximum', 'value': 'enable_normalization'}
                                    ],
                                    value=[],  # Off by default
                                    labelStyle={'display': 'block', 'marginBottom': '8px'}
                                ),
                                html.Div(
                                    style={
                                        'backgroundColor': '#eff6ff',
                                        'border': '1px solid #93c5fd',
                                        'borderRadius': '6px',
                                        'padding': '8px',
                                        'marginTop': '8px',
                                        'fontSize': '11px',
                                        'color': '#1e40af'
                                    },
                                    children=[
                                        html.Div("Scales all samples to match the highest total peak area. Keeps AU units for easy visual comparison.")
                                    ]
                                )
                            ]),

                            html.Hr(style={'margin': '20px 0', 'borderColor': '#e5e7eb'}),

                            # Manual Scaling
                            html.Div([
                                html.Label("Axis Scaling:", style={'fontWeight': '600', 'marginBottom': '10px',
                                                                   'display': 'block', 'color': '#374151'}),
                                dcc.Checklist(
                                    id='manual-scaling-checkbox',
                                    options=[{'label': ' Manual Scaling', 'value': 'enable_manual_scaling'}],
                                    value=[],
                                    style={'marginBottom': '15px'}
                                ),

                                html.Div(
                                    id='manual-scaling-inputs',
                                    style={'display': 'none'},
                                    children=[
                                        html.Label("X-axis:", style={'fontSize': '13px', 'fontWeight': '600',
                                                                    'marginBottom': '6px', 'display': 'block'}),
                                        html.Div([
                                            dcc.Input(id='x-min-input', type='number', placeholder='Min',
                                                     style={'width': '48%', 'padding': '6px', 'border': '1px solid #d1d5db',
                                                           'borderRadius': '6px', 'fontSize': '12px', 'marginRight': '4%'}),
                                            dcc.Input(id='x-max-input', type='number', placeholder='Max',
                                                     style={'width': '48%', 'padding': '6px', 'border': '1px solid #d1d5db',
                                                           'borderRadius': '6px', 'fontSize': '12px'})
                                        ], style={'marginBottom': '12px'}),

                                        html.Label("Y-axis:", style={'fontSize': '13px', 'fontWeight': '600',
                                                                    'marginBottom': '6px', 'display': 'block'}),
                                        html.Div([
                                            dcc.Input(id='y-min-input', type='number', placeholder='Min',
                                                     style={'width': '48%', 'padding': '6px', 'border': '1px solid #d1d5db',
                                                           'borderRadius': '6px', 'fontSize': '12px', 'marginRight': '4%'}),
                                            dcc.Input(id='y-max-input', type='number', placeholder='Max',
                                                     style={'width': '48%', 'padding': '6px', 'border': '1px solid #d1d5db',
                                                           'borderRadius': '6px', 'fontSize': '12px'})
                                        ])
                                    ]
                                )
                            ]),

                            html.Hr(style={'margin': '20px 0', 'borderColor': '#e5e7eb'}),

                            # Apply Settings Button
                            html.Button([
                                html.Span("⚙️ ", style={'marginRight': '8px'}),
                                "Apply Settings"
                            ], id='generate-plots-btn', style={
                                'backgroundColor': '#2563eb',
                                'color': 'white',
                                'border': 'none',
                                'padding': '14px 20px',
                                'fontSize': '15px',
                                'cursor': 'pointer',
                                'borderRadius': '10px',
                                'fontWeight': '700',
                                'width': '100%',
                                'boxShadow': '0 4px 12px rgba(37, 99, 235, 0.3)'
                            }),

                            # Export Config Button
                            html.Button([
                                html.Span("📥 ", style={'marginRight': '8px'}),
                                "Export Config"
                            ], id='export-table-btn', style={
                                'backgroundColor': '#059669',
                                'color': 'white',
                                'border': 'none',
                                'padding': '12px 20px',
                                'fontSize': '14px',
                                'cursor': 'pointer',
                                'borderRadius': '10px',
                                'fontWeight': '600',
                                'width': '100%',
                                'marginTop': '12px',
                                'boxShadow': '0 4px 12px rgba(5, 150, 105, 0.2)'
                            }),

                            # Export Results Button
                            html.Button([
                                html.Span("📊 ", style={'marginRight': '8px'}),
                                "Export Results"
                            ], id='export-results-btn', style={
                                'backgroundColor': '#7c3aed',
                                'color': 'white',
                                'border': 'none',
                                'padding': '12px 20px',
                                'fontSize': '14px',
                                'cursor': 'pointer',
                                'borderRadius': '10px',
                                'fontWeight': '600',
                                'width': '100%',
                                'marginTop': '12px',
                                'boxShadow': '0 4px 12px rgba(124, 58, 237, 0.2)'
                            }),

                            # Export All Plots as PNG Button
                            html.Button([
                                html.Span("🖼️ ", style={'marginRight': '8px'}),
                                "Export All Plots (PNG)"
                            ], id='export-all-plots-btn', style={
                                'backgroundColor': '#10b981',
                                'color': 'white',
                                'border': 'none',
                                'padding': '12px 20px',
                                'fontSize': '14px',
                                'cursor': 'pointer',
                                'borderRadius': '10px',
                                'fontWeight': '600',
                                'width': '100%',
                                'marginTop': '12px',
                                'boxShadow': '0 4px 12px rgba(16, 185, 129, 0.2)'
                            }),

                            # Export to PowerPoint Button
                            html.Button([
                                html.Span("📑 ", style={'marginRight': '8px'}),
                                "Export to PowerPoint"
                            ], id='export-ppt-btn', style={
                                'backgroundColor': '#ea580c',
                                'color': 'white',
                                'border': 'none',
                                'padding': '12px 20px',
                                'fontSize': '14px',
                                'cursor': 'pointer',
                                'borderRadius': '10px',
                                'fontWeight': '600',
                                'width': '100%',
                                'marginTop': '12px',
                                'boxShadow': '0 4px 12px rgba(234, 88, 12, 0.2)'
                            }),

                            dcc.Download(id='download-table-data'),
                            dcc.Download(id='download-results-data'),
                            dcc.Download(id='download-ppt-data'),
                            dcc.Download(id='download-all-plots-data')
                        ]
                    )
                ]
            )
        ]
    )
])
