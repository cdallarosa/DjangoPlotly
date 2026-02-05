"""
Image Display Components
Functions to create the visual display of arranged images
"""

from dash import html
import dash_bootstrap_components as dbc


def create_image_card(molecule_id, phase, project_id, group, subset, notes, image_url):
    """
    Create a card component for a single image with labels and metadata

    Args:
        molecule_id: The molecule identifier
        phase: Project phase
        project_id: Project identifier
        group: Group name
        subset: Subset identifier
        notes: Additional notes
        image_url: URL to the image

    Returns:
        dbc.Card: Card component with image and labels
    """
    return dbc.Card([
        dbc.CardHeader([
            html.Div([
                html.Strong(f"{molecule_id}", className="me-2"),
                dbc.Badge(phase, color="primary", className="me-1"),
                dbc.Badge(f"Project: {project_id}", color="info")
            ])
        ], style={'fontSize': '14px'}),
        dbc.CardBody([
            html.Img(
                src=image_url,
                style={
                    'width': '100%',
                    'height': 'auto',
                    'maxHeight': '300px',
                    'objectFit': 'contain',
                    'cursor': 'pointer'
                },
                className='mb-2',
                id={'type': 'image-item', 'index': molecule_id}
            ),
            html.Div([
                html.Small([
                    html.Strong("Group: "), f"{group} | ",
                    html.Strong("Subset: "), f"{subset}"
                ], className='text-muted d-block mb-1'),
                html.Small([
                    html.Strong("Notes: "), notes if notes else "No notes"
                ], className='text-muted')
            ])
        ], style={'padding': '10px'})
    ], className='mb-3 shadow-sm', style={'height': '100%'})


def create_group_section(group_name, subset_name, cards):
    """
    Create a section for a group of images

    Args:
        group_name: Name of the group
        subset_name: Name of the subset
        cards: List of card components

    Returns:
        html.Div: Group section with header and cards
    """
    return html.Div([
        html.Div([
            html.H5([
                html.I(className="fas fa-folder-open me-2"),
                f"Group: {group_name} | Subset: {subset_name}"
            ], className='mb-0')
        ], className='bg-light p-3 border-start border-primary border-5 mb-3'),
        dbc.Row([
            dbc.Col(card, xs=12, sm=6, md=4, lg=3, xl=2)
            for card in cards
        ], className='g-3')
    ], className='mb-4')


def create_image_display_container():
    """
    Create the main container for the image display

    Returns:
        html.Div: Container for displaying arranged images
    """
    return html.Div([
        dbc.Alert(
            [
                html.I(className="fas fa-info-circle me-2"),
                "Configure images in the table above, then click 'Generate Layout' to visualize your arrangement."
            ],
            color="info",
            className="mb-3",
            id='image-display-info'
        ),
        html.Div(
            id='image-display-content',
            children=[
                html.Div([
                    html.I(className="fas fa-images fa-3x text-muted mb-3"),
                    html.P("No images to display yet.", className="text-muted")
                ], className='text-center py-5')
            ]
        )
    ], id='image-display-container')


def create_comparison_view(selected_images):
    """
    Create a side-by-side comparison view for selected images

    Args:
        selected_images: List of image data dictionaries

    Returns:
        html.Div: Comparison view layout
    """
    if not selected_images or len(selected_images) < 2:
        return html.Div([
            html.I(className="fas fa-exclamation-circle fa-2x text-warning mb-3"),
            html.P("Please select at least 2 images to compare.", className="text-muted")
        ], className='text-center py-5')

    comparison_cards = []
    for img_data in selected_images:
        comparison_cards.append(
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.Strong(f"{img_data['molecule_id']}"),
                        html.Br(),
                        html.Small([
                            dbc.Badge(img_data['phase'], color="primary", className="me-1"),
                            dbc.Badge(f"Proj: {img_data['project_id']}", color="info")
                        ])
                    ]),
                    dbc.CardBody([
                        html.Img(
                            src=img_data['image_url'],
                            style={
                                'width': '100%',
                                'height': 'auto',
                                'maxHeight': '500px',
                                'objectFit': 'contain'
                            }
                        ),
                        html.Hr(),
                        html.Div([
                            html.P([html.Strong("Group: "), img_data['group']], className='mb-1'),
                            html.P([html.Strong("Subset: "), img_data['subset']], className='mb-1'),
                            html.P([html.Strong("Notes: "), img_data.get('notes', 'N/A')], className='mb-0 small')
                        ])
                    ])
                ])
            ], xs=12, md=6 if len(selected_images) == 2 else 4)
        )

    return dbc.Row(comparison_cards, className='g-3')


def create_empty_state():
    """
    Create an empty state display when no images are configured

    Returns:
        html.Div: Empty state component
    """
    return html.Div([
        html.I(className="fas fa-images fa-4x text-muted mb-3"),
        html.H5("No Images Configured", className="text-muted mb-3"),
        html.P("Add rows to the configuration table above and click 'Generate Layout' to begin.",
               className="text-muted")
    ], className='text-center py-5')
