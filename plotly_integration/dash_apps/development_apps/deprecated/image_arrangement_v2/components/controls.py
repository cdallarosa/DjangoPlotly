"""
Control Components
Buttons and controls for the image arrangement app
"""

from dash import html
import dash_bootstrap_components as dbc


def create_view_mode_controls():
    """
    Create controls for switching between different view modes

    Returns:
        dbc.Card: Card containing view mode controls
    """
    return dbc.Card([
        dbc.CardBody([
            html.H5([
                html.I(className="fas fa-eye me-2"),
                "View Controls"
            ], className='mb-3'),
            dbc.ButtonGroup([
                dbc.Button(
                    [html.I(className="fas fa-th me-2"), "Grid View"],
                    id='grid-view-btn',
                    color='primary',
                    active=True
                ),
                dbc.Button(
                    [html.I(className="fas fa-columns me-2"), "Comparison View"],
                    id='comparison-view-btn',
                    color='primary',
                    outline=True
                )
            ], className='w-100 mb-3'),
            dbc.Button(
                [html.I(className="fas fa-sync-alt me-2"), "Generate Layout"],
                id='generate-layout-btn',
                color='success',
                className='w-100'
            )
        ])
    ], className='mb-3')


def create_export_controls():
    """
    Create controls for exporting the layout

    Returns:
        dbc.Card: Card containing export controls
    """
    return dbc.Card([
        dbc.CardBody([
            html.H5([
                html.I(className="fas fa-download me-2"),
                "Export"
            ], className='mb-3'),
            dbc.Button(
                [html.I(className="fas fa-file-pdf me-2"), "Export as PDF"],
                id='export-pdf-btn',
                color='danger',
                outline=True,
                className='w-100 mb-2'
            ),
            dbc.Button(
                [html.I(className="fas fa-file-image me-2"), "Export as Image"],
                id='export-image-btn',
                color='secondary',
                outline=True,
                className='w-100'
            )
        ])
    ], className='mb-3')


def create_image_selection_controls():
    """
    Create controls for selecting images for comparison

    Returns:
        dbc.Card: Card containing image selection controls
    """
    return dbc.Card([
        dbc.CardBody([
            html.H5([
                html.I(className="fas fa-check-square me-2"),
                "Image Selection"
            ], className='mb-3'),
            html.Div([
                html.P("Select images to compare:", className='mb-2 small text-muted'),
                html.Div(
                    id='image-selection-checklist',
                    children=[
                        html.P("Generate layout first to see available images.",
                               className='text-muted small')
                    ]
                )
            ])
        ])
    ], className='mb-3', id='selection-card', style={'display': 'none'})


def create_stats_display():
    """
    Create a display showing statistics about the current configuration

    Returns:
        dbc.Card: Card showing configuration statistics
    """
    return dbc.Card([
        dbc.CardBody([
            html.H5([
                html.I(className="fas fa-chart-bar me-2"),
                "Configuration Stats"
            ], className='mb-3'),
            html.Div(id='config-stats', children=[
                html.Div([
                    dbc.Row([
                        dbc.Col([
                            html.Div([
                                html.H3("0", className='mb-0', id='stat-total-images'),
                                html.Small("Total Images", className='text-muted')
                            ], className='text-center')
                        ], width=6),
                        dbc.Col([
                            html.Div([
                                html.H3("0", className='mb-0', id='stat-total-groups'),
                                html.Small("Groups", className='text-muted')
                            ], className='text-center')
                        ], width=6)
                    ], className='mb-3'),
                    dbc.Row([
                        dbc.Col([
                            html.Div([
                                html.H3("0", className='mb-0', id='stat-total-phases'),
                                html.Small("Phases", className='text-muted')
                            ], className='text-center')
                        ], width=6),
                        dbc.Col([
                            html.Div([
                                html.H3("0", className='mb-0', id='stat-total-projects'),
                                html.Small("Projects", className='text-muted')
                            ], className='text-center')
                        ], width=6)
                    ])
                ])
            ])
        ])
    ], className='mb-3')


def create_help_info():
    """
    Create a help information card

    Returns:
        dbc.Card: Card with help information
    """
    return dbc.Card([
        dbc.CardBody([
            html.H5([
                html.I(className="fas fa-question-circle me-2"),
                "How to Use"
            ], className='mb-3'),
            html.Ol([
                html.Li("Add rows to the configuration table above"),
                html.Li("Fill in Molecule ID, Phase, Project ID, Group, and Subset"),
                html.Li("Add notes if needed"),
                html.Li("Click 'Generate Layout' to visualize your arrangement"),
                html.Li("Switch to 'Comparison View' to compare selected images"),
                html.Li("Export your layout when ready")
            ], className='small mb-0')
        ])
    ], className='mb-3', color='light')
