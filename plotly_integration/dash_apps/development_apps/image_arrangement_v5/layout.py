"""
Main Layout
Defines the main layout structure for the image arrangement app
"""

from dash import html, dcc
import dash_bootstrap_components as dbc

from .components.config_table import create_config_table, create_table_controls
from .components.image_display import create_image_display_container


def create_layout():
    """
    Create the main layout for the image arrangement app

    Returns:
        dbc.Container: The main layout container
    """
    return dbc.Container([
        # Header
        dbc.Row([
            dbc.Col([
                html.H2([
                    html.I(className="fas fa-images me-3"),
                    "Molecular Image Arrangement Tool"
                ], className='mt-4 mb-2'),
                html.P(
                    "Configure and arrange molecular images with grouping, phases, and annotations",
                    className='text-muted mb-4'
                )
            ])
        ]),

        html.Hr(),

        # Configuration table section
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.H5([
                            html.I(className="fas fa-cog me-2"),
                            "Configuration Table"
                        ], className='mb-0')
                    ]),
                    dbc.CardBody([
                        # Mode Selection
                        html.Div([
                            dbc.Label("Layout Mode:", className='fw-bold mb-2'),
                            dbc.RadioItems(
                                id='layout-mode-selector',
                                options=[
                                    {'label': 'Comparison Mode (Control vs Alternatives)', 'value': 'comparison'},
                                    {'label': 'Simple Grid Mode (Molecules Only)', 'value': 'simple_grid'}
                                ],
                                value='comparison',
                                inline=True,
                                className='mb-2'
                            ),
                            html.Small([
                                html.Strong("Comparison Mode: "), "Mark control items and arrange with alternatives by group. ",
                                html.Strong("Simple Grid Mode: "), "Display all molecules in a 5×5 grid (no labels)."
                            ], className='text-muted')
                        ], className='mb-3 p-3 bg-light rounded border border-primary'),

                        # Instructions for the unified layout (only shown in comparison mode)
                        html.Div([
                            dbc.Label("Image Arrangement Instructions:", className='fw-bold mb-2'),
                            html.P([
                                "Add molecule information to the table below. ",
                                "Images will be arranged by group with subsets displayed side-by-side."
                            ], className='text-muted mb-0')
                        ], id='comparison-instructions', className='mb-3 p-3 bg-light rounded'),

                        # Control Title Customization (only shown in comparison mode)
                        html.Div([
                            dbc.Label("Control Title (for display and export):", className='fw-bold mb-2'),
                            dbc.Input(
                                id='control-title-input',
                                type='text',
                                value='Control',
                                placeholder='Enter custom control title...',
                                style={'maxWidth': '300px'}
                            ),
                            html.Small("This title will be used in the display and PowerPoint export.", className='text-muted')
                        ], id='control-title-container', className='mb-4 p-3 bg-light rounded'),

                        # Table controls
                        create_table_controls(),

                        # Alerts
                        dbc.Alert(
                            id='table-alert',
                            is_open=False,
                            dismissable=True,
                            className='mb-3'
                        ),

                        # DataTable
                        create_config_table(),

                        # Generate Layout button
                        html.Div([
                            dbc.Button(
                                [html.I(className="fas fa-sync-alt me-2"), "Generate Layout"],
                                id='generate-layout-btn',
                                color='success',
                                size='lg',
                                className='mt-3'
                            )
                        ], className='text-center')
                    ])
                ], className='mb-4')
            ], width=12)
        ]),

        # Divider
        html.Hr(className='my-4'),

        # Image display section
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.H5([
                            html.I(className="fas fa-image me-2"),
                            "Image Layout"
                        ], className='mb-0')
                    ]),
                    dbc.CardBody([
                        create_image_display_container(),

                        # Export to PowerPoint button (shown after layout generation)
                        html.Div([
                            dbc.Button(
                                [html.I(className="fas fa-file-powerpoint me-2"), "Export to PowerPoint"],
                                id='export-ppt-btn',
                                color='primary',
                                size='lg',
                                className='mt-3'
                            )
                        ], id='export-ppt-btn-container', className='text-center', style={'display': 'none'})
                    ])
                ])
            ], width=12)
        ]),

        # Hidden components for state management
        dcc.Store(id='table-data-store', data=[]),
        dcc.Store(id='grouped-data-store', data={}),
        dcc.Store(id='selected-rows-store', data=[]),
        dcc.Store(id='control-title-store', data='Control'),
        dcc.Store(id='layout-mode-store', data='comparison'),
        dcc.Download(id='download-ppt'),

        # Modal for image preview
        dbc.Modal([
            dbc.ModalHeader(dbc.ModalTitle(id='modal-image-title')),
            dbc.ModalBody([
                html.Img(
                    id='modal-image-content',
                    style={'width': '100%', 'height': 'auto'}
                ),
                html.Hr(),
                html.Div(id='modal-image-metadata')
            ]),
            dbc.ModalFooter([
                dbc.Button("Close", id='close-modal-btn', className='ms-auto')
            ])
        ], id='image-modal', size='xl', is_open=False),

        # Footer
        html.Hr(className='mt-5'),
        dbc.Row([
            dbc.Col([
                html.P([
                    html.I(className="fas fa-info-circle me-2"),
                    "Images are fetched from: http://pipeline-srvr.systimmune.net/imgs/{molecule_id}.png"
                ], className='text-muted small text-center')
            ])
        ])

    ], fluid=True, className='py-3')
