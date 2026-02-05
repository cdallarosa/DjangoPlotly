"""
Main Layout
Defines the main layout structure for the image arrangement app
"""

from dash import html, dcc
import dash_bootstrap_components as dbc

from .components.config_table import create_config_table, create_table_controls
from .components.image_display import create_image_display_container
from .components.controls import (
    create_view_mode_controls,
    create_export_controls,
    create_image_selection_controls,
    create_stats_display,
    create_help_info
)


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

        # Main content
        dbc.Row([
            # Left column - Configuration table and controls
            dbc.Col([
                # Configuration section
                dbc.Card([
                    dbc.CardHeader([
                        html.H5([
                            html.I(className="fas fa-cog me-2"),
                            "Configuration Table"
                        ], className='mb-0')
                    ]),
                    dbc.CardBody([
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
                        create_config_table()
                    ])
                ], className='mb-4')
            ], lg=9),

            # Right column - View controls and stats
            dbc.Col([
                create_view_mode_controls(),
                create_stats_display(),
                create_image_selection_controls(),
                create_export_controls(),
                create_help_info()
            ], lg=3)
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
                            html.Span("Image Layout", id='display-mode-title')
                        ], className='mb-0')
                    ]),
                    dbc.CardBody([
                        create_image_display_container()
                    ])
                ])
            ], width=12)
        ]),

        # Hidden components for state management
        dcc.Store(id='current-view-mode', data='grid'),
        dcc.Store(id='table-data-store', data=[]),
        dcc.Store(id='selected-images-store', data=[]),
        dcc.Store(id='grouped-data-store', data={}),

        # Download components
        dcc.Download(id='download-csv'),
        dcc.Download(id='download-pdf'),
        dcc.Download(id='download-image'),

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
