"""
Simplified SEC App Layout
Table-based configuration for generating multiple separate SEC plots
"""

from dash import html, dcc, dash_table
import plotly.graph_objects as go

# Layout for the simplified SEC app
app_layout = html.Div([
    # Data stores
    dcc.Store(id='table-data-store', data=[]),
    dcc.Store(id='id-type-store', data='result_id'),  # 'result_id' or 'sample_id'
    dcc.Store(id='plot-figures-store', data={}),  # Store individual plot figures

    # Header section
    html.Div(
        style={
            'padding': '20px',
            'backgroundColor': '#ffffff',
            'borderBottom': '2px solid #e3e6ea',
            'boxShadow': '0 2px 8px rgba(0,0,0,0.08)'
        },
        children=[
            html.H2("SEC Plotting Tool", style={
                'margin': '0 0 10px 0',
                'color': '#2563eb',
                'fontSize': '28px',
                'fontWeight': '700'
            }),
            html.P("Configure and generate individual SEC plots using table-based configuration", style={
                'margin': '0',
                'color': '#6b7280',
                'fontSize': '14px'
            })
        ]
    ),

    # Main content area
    html.Div(
        style={
            'padding': '24px',
            'backgroundColor': '#f1f5f9',
            'minHeight': '100vh'
        },
        children=[
            # Configuration section
            html.Div(
                style={
                    'backgroundColor': 'white',
                    'borderRadius': '16px',
                    'padding': '24px',
                    'marginBottom': '24px',
                    'boxShadow': '0 4px 12px rgba(0,0,0,0.08)'
                },
                children=[
                    html.H4("Configuration Table", style={
                        'margin': '0 0 20px 0',
                        'color': '#374151',
                        'fontSize': '18px',
                        'fontWeight': '600'
                    }),

                    # Controls row
                    html.Div(
                        style={
                            'display': 'flex',
                            'justifyContent': 'space-between',
                            'alignItems': 'center',
                            'marginBottom': '20px',
                            'gap': '12px',
                            'flexWrap': 'wrap'
                        },
                        children=[
                            # Left side - ID type toggle
                            html.Div(
                                style={'display': 'flex', 'alignItems': 'center', 'gap': '12px'},
                                children=[
                                    html.Label("ID Type:", style={
                                        'fontWeight': '600',
                                        'color': '#374151',
                                        'fontSize': '14px'
                                    }),
                                    dcc.Dropdown(
                                        id='id-type-dropdown',
                                        options=[
                                            {'label': 'Result ID', 'value': 'result_id'},
                                            {'label': 'Sample ID', 'value': 'sample_id'}
                                        ],
                                        value='result_id',
                                        clearable=False,
                                        style={'width': '160px'}
                                    )
                                ]
                            ),

                            # Right side - Table control buttons
                            html.Div(
                                style={'display': 'flex', 'gap': '10px'},
                                children=[
                                    html.Button([
                                        html.Span("➕ ", style={'marginRight': '5px'}),
                                        "Add Row"
                                    ], id='add-row-btn', style={
                                        'backgroundColor': '#059669',
                                        'color': 'white',
                                        'border': 'none',
                                        'padding': '10px 18px',
                                        'fontSize': '13px',
                                        'cursor': 'pointer',
                                        'borderRadius': '8px',
                                        'fontWeight': '600',
                                        'transition': 'all 0.2s ease',
                                        'boxShadow': '0 2px 8px rgba(5, 150, 105, 0.2)'
                                    }),
                                    html.Button([
                                        html.Span("📋 ", style={'marginRight': '5px'}),
                                        "Load Sample"
                                    ], id='load-sample-btn', style={
                                        'backgroundColor': '#6b7280',
                                        'color': 'white',
                                        'border': 'none',
                                        'padding': '10px 18px',
                                        'fontSize': '13px',
                                        'cursor': 'pointer',
                                        'borderRadius': '8px',
                                        'fontWeight': '600',
                                        'transition': 'all 0.2s ease',
                                        'boxShadow': '0 2px 8px rgba(107, 114, 128, 0.2)'
                                    }),
                                    html.Button([
                                        html.Span("🗑️ ", style={'marginRight': '5px'}),
                                        "Clear All"
                                    ], id='clear-table-btn', style={
                                        'backgroundColor': '#dc2626',
                                        'color': 'white',
                                        'border': 'none',
                                        'padding': '10px 18px',
                                        'fontSize': '13px',
                                        'cursor': 'pointer',
                                        'borderRadius': '8px',
                                        'fontWeight': '600',
                                        'transition': 'all 0.2s ease',
                                        'boxShadow': '0 2px 8px rgba(220, 38, 38, 0.2)'
                                    })
                                ]
                            )
                        ]
                    ),

                    # Alert message
                    html.Div(id='table-alert', style={
                        'padding': '12px',
                        'borderRadius': '8px',
                        'marginBottom': '16px',
                        'display': 'none',
                        'fontSize': '14px',
                        'fontWeight': '500'
                    }),

                    # Configuration DataTable
                    dash_table.DataTable(
                        id='config-table',
                        columns=[
                            {'name': 'Project ID', 'id': 'project_id', 'type': 'text', 'editable': True},
                            {'name': 'Sample/Result ID', 'id': 'sample_result_id', 'type': 'text', 'editable': True},
                            {'name': 'Label', 'id': 'label', 'type': 'text', 'editable': True},
                            {'name': 'Plot #', 'id': 'plot_number', 'type': 'numeric', 'editable': True}
                        ],
                        data=[],
                        editable=True,
                        row_deletable=True,
                        style_table={
                            'overflowX': 'auto',
                            'maxHeight': '400px',
                            'overflowY': 'auto'
                        },
                        style_cell={
                            'textAlign': 'left',
                            'padding': '12px 16px',
                            'fontFamily': 'system-ui, -apple-system, sans-serif',
                            'fontSize': '14px',
                            'border': '1px solid #e5e7eb'
                        },
                        style_header={
                            'backgroundColor': '#f8fafc',
                            'fontWeight': '700',
                            'color': '#374151',
                            'border': '1px solid #d1d5db',
                            'textTransform': 'uppercase',
                            'fontSize': '12px',
                            'letterSpacing': '0.5px'
                        },
                        style_data={
                            'backgroundColor': 'white',
                            'color': '#374151',
                            'border': '1px solid #e5e7eb'
                        },
                        style_data_conditional=[
                            {
                                'if': {'row_index': 'odd'},
                                'backgroundColor': '#fafbfc'
                            }
                        ],
                        page_action='none',
                        fixed_rows={'headers': True}
                    ),

                    # Action buttons
                    html.Div(
                        style={
                            'marginTop': '20px',
                            'display': 'flex',
                            'justifyContent': 'center',
                            'gap': '12px',
                            'flexWrap': 'wrap'
                        },
                        children=[
                            html.Button([
                                html.Span("📊 ", style={'marginRight': '8px'}),
                                "Generate Plots"
                            ], id='generate-plots-btn', style={
                                'backgroundColor': '#2563eb',
                                'color': 'white',
                                'border': 'none',
                                'padding': '14px 32px',
                                'fontSize': '16px',
                                'cursor': 'pointer',
                                'borderRadius': '12px',
                                'fontWeight': '700',
                                'transition': 'all 0.2s ease',
                                'boxShadow': '0 4px 12px rgba(37, 99, 235, 0.3)'
                            }),
                            html.Button([
                                html.Span("📥 ", style={'marginRight': '8px'}),
                                "Export Table"
                            ], id='export-table-btn', style={
                                'backgroundColor': '#059669',
                                'color': 'white',
                                'border': 'none',
                                'padding': '14px 32px',
                                'fontSize': '16px',
                                'cursor': 'pointer',
                                'borderRadius': '12px',
                                'fontWeight': '700',
                                'transition': 'all 0.2s ease',
                                'boxShadow': '0 4px 12px rgba(5, 150, 105, 0.3)'
                            })
                        ]
                    ),

                    # Download component
                    dcc.Download(id='download-table-data')
                ]
            ),

            # Plot Settings Panel
            html.Div(
                style={
                    'backgroundColor': 'white',
                    'borderRadius': '16px',
                    'padding': '24px',
                    'marginBottom': '24px',
                    'boxShadow': '0 4px 12px rgba(0,0,0,0.08)'
                },
                children=[
                    html.H4("Plot Settings", style={
                        'margin': '0 0 20px 0',
                        'color': '#374151',
                        'fontSize': '18px',
                        'fontWeight': '600'
                    }),

                    html.Div(
                        style={
                            'display': 'grid',
                            'gridTemplateColumns': 'repeat(auto-fit, minmax(300px, 1fr))',
                            'gap': '24px'
                        },
                        children=[
                            # Channel selection
                            html.Div([
                                html.Label("Channels:", style={'fontWeight': '600', 'marginBottom': '10px',
                                                               'display': 'block', 'color': '#374151'}),
                                dcc.Checklist(
                                    id='channel-checklist',
                                    options=[
                                        {'label': ' UV280', 'value': 'channel_1'},
                                        {'label': ' UV260', 'value': 'channel_2'},
                                        {'label': ' Pressure', 'value': 'channel_3'}
                                    ],
                                    value=['channel_1'],
                                    style={'marginBottom': '15px'},
                                    labelStyle={'display': 'block', 'marginBottom': '8px'}
                                )
                            ]),

                            # Manual Scaling
                            html.Div([
                                html.Label("Axis Scaling:", style={'fontWeight': '600', 'marginBottom': '10px',
                                                                   'display': 'block', 'color': '#374151'}),
                                dcc.Checklist(
                                    id='manual-scaling-checkbox',
                                    options=[
                                        {'label': ' Enable Manual Scaling', 'value': 'enable_manual_scaling'}
                                    ],
                                    value=[],
                                    style={'marginBottom': '15px'}
                                ),

                                # Manual scaling inputs
                                html.Div(
                                    id='manual-scaling-inputs',
                                    style={'display': 'none'},
                                    children=[
                                        html.Div([
                                            html.Label("X-axis Range:", style={'fontWeight': '500', 'marginBottom': '8px',
                                                                               'display': 'block', 'color': '#6b7280', 'fontSize': '13px'}),
                                            html.Div([
                                                dcc.Input(
                                                    id='x-min-input',
                                                    type='number',
                                                    placeholder='X min',
                                                    style={
                                                        'width': '48%',
                                                        'padding': '8px',
                                                        'border': '1px solid #d1d5db',
                                                        'borderRadius': '6px',
                                                        'fontSize': '13px',
                                                        'marginRight': '4%'
                                                    }
                                                ),
                                                dcc.Input(
                                                    id='x-max-input',
                                                    type='number',
                                                    placeholder='X max',
                                                    style={
                                                        'width': '48%',
                                                        'padding': '8px',
                                                        'border': '1px solid #d1d5db',
                                                        'borderRadius': '6px',
                                                        'fontSize': '13px'
                                                    }
                                                )
                                            ], style={'marginBottom': '12px'})
                                        ]),

                                        html.Div([
                                            html.Label("Y-axis Range:", style={'fontWeight': '500', 'marginBottom': '8px',
                                                                               'display': 'block', 'color': '#6b7280', 'fontSize': '13px'}),
                                            html.Div([
                                                dcc.Input(
                                                    id='y-min-input',
                                                    type='number',
                                                    placeholder='Y min',
                                                    style={
                                                        'width': '48%',
                                                        'padding': '8px',
                                                        'border': '1px solid #d1d5db',
                                                        'borderRadius': '6px',
                                                        'fontSize': '13px',
                                                        'marginRight': '4%'
                                                    }
                                                ),
                                                dcc.Input(
                                                    id='y-max-input',
                                                    type='number',
                                                    placeholder='Y max',
                                                    style={
                                                        'width': '48%',
                                                        'padding': '8px',
                                                        'border': '1px solid #d1d5db',
                                                        'borderRadius': '6px',
                                                        'fontSize': '13px'
                                                    }
                                                )
                                            ])
                                        ])
                                    ]
                                )
                            ])
                        ]
                    )
                ]
            ),

            # Plot display area
            html.Div(
                id='plots-container',
                style={
                    'display': 'grid',
                    'gridTemplateColumns': '1fr',
                    'gap': '24px'
                },
                children=[
                    html.Div(
                        style={
                            'backgroundColor': 'white',
                            'borderRadius': '16px',
                            'padding': '24px',
                            'boxShadow': '0 4px 12px rgba(0,0,0,0.08)',
                            'textAlign': 'center'
                        },
                        children=[
                            html.P("Configure samples in the table above and click 'Generate Plots' to view results",
                                   style={
                                       'color': '#6b7280',
                                       'fontSize': '14px',
                                       'margin': '40px 0'
                                   })
                        ]
                    )
                ]
            )
        ]
    )
])
