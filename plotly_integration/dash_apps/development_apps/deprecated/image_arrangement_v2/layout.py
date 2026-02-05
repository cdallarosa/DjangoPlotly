"""
Main Layout
Defines the main layout structure for the image arrangement app
"""

from dash import html, dcc
import dash_bootstrap_components as dbc

# Handle both direct execution and module import
try:
    from .components.config_table import create_config_table, create_table_controls
    from .components.image_display import create_image_display_container
except ImportError:
    from components.config_table import create_config_table, create_table_controls
    from components.image_display import create_image_display_container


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
                        # Save/Load Configuration Sets
                        html.Div([
                            dbc.Row([
                                dbc.Col([
                                    dbc.Label("Saved Sets:", className='fw-bold mb-2'),
                                    dcc.Dropdown(
                                        id='saved-sets-dropdown',
                                        placeholder='Select a saved configuration...',
                                        options=[],
                                        clearable=True
                                    )
                                ], width=6),
                                dbc.Col([
                                    dbc.Label("Save Current Configuration:", className='fw-bold mb-2'),
                                    dbc.InputGroup([
                                        dbc.Input(
                                            id='new-set-name-input',
                                            placeholder='Enter set name...',
                                            type='text'
                                        ),
                                        dbc.Button(
                                            [html.I(className="fas fa-save me-1"), "Save"],
                                            id='save-set-btn',
                                            color='primary'
                                        )
                                    ])
                                ], width=6)
                            ]),
                            dbc.Row([
                                dbc.Col([
                                    dbc.ButtonGroup([
                                        dbc.Button(
                                            [html.I(className="fas fa-download me-1"), "Load"],
                                            id='load-set-btn',
                                            color='success',
                                            size='sm',
                                            className='mt-2'
                                        ),
                                        dbc.Button(
                                            [html.I(className="fas fa-trash me-1"), "Delete"],
                                            id='delete-set-btn',
                                            color='danger',
                                            size='sm',
                                            className='mt-2'
                                        )
                                    ])
                                ], width=12)
                            ])
                        ], className='mb-4 p-3 bg-light rounded'),

                        # Layout Mode Toggle
                        html.Div([
                            dbc.Label("Layout Mode:", className='fw-bold mb-2'),
                            dbc.RadioItems(
                                id='layout-mode-radio',
                                options=[
                                    {'label': 'Standard Layout', 'value': 'standard'},
                                    {'label': 'Alternative Comparison', 'value': 'alternative'}
                                ],
                                value='alternative',
                                inline=True
                            ),
                            html.Small([
                                html.Strong("Alternative Comparison: "),
                                "Check the boxes in the leftmost column (Control) to mark rows as controls. Unchecked rows will be alternatives."
                            ], className='text-muted')
                        ], className='mb-4 p-3 bg-light rounded'),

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
        dcc.Store(id='layout-mode-store', data='alternative'),
        dcc.Store(id='selected-rows-store', data=[]),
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
                    "Images are fetched from: http://fs2.systimmune.net/imgs/{molecule_id}.png"
                ], className='text-muted small text-center')
            ])
        ])

    ], fluid=True, className='py-3')
