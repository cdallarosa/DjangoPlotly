"""
Image Display Components
Functions to create the visual display of arranged images
"""

from dash import html
import dash_bootstrap_components as dbc


def create_image_card(molecule_id, phase, project_id, group, subset, notes, image_url):
    """
    Create a simple image component with labels below

    Args:
        molecule_id: The molecule identifier
        phase: Project phase
        project_id: Project identifier
        group: Group name
        subset: Subset identifier
        notes: Additional notes
        image_url: URL to the image

    Returns:
        html.Div: Simple div with image and labels
    """
    return html.Div([
        # Image
        html.Img(
            src=image_url,
            style={
                'width': '200px',
                'height': '200px',
                'objectFit': 'contain',
                'cursor': 'pointer',
                'border': '1px solid #dee2e6',
                'borderRadius': '4px',
                'padding': '5px',
                'backgroundColor': 'white'
            },
            id={'type': 'image-item', 'index': project_id}
        ),
        # Labels below image
        html.Div([
            html.Div(project_id, className='fw-bold text-center mt-2', style={'fontSize': '16px'}),
            html.Div([
                html.Span(phase, className='badge bg-primary', style={'fontSize': '13px'})
            ], className='text-center mt-1'),
            html.Div(notes if notes else '', className='text-muted text-center mt-1',
                    style={'fontSize': '13px', 'maxWidth': '200px', 'wordWrap': 'break-word'})
        ])
    ], style={'display': 'inline-block', 'textAlign': 'center', 'margin': '5px'})


def create_subset_section(subset_name, cards):
    """
    Create a subset section with a heading and images arranged horizontally

    Args:
        subset_name: Name of the subset
        cards: List of card components for this subset

    Returns:
        html.Div: Subset section with heading and images in a row
    """
    return html.Div([
        html.H6(
            subset_name,
            className='mb-2 text-secondary text-center',
            style={'fontSize': '14px', 'marginTop': '20px'}
        ),
        html.Hr(className='mt-0 mb-2', style={'margin': '0'}),
        html.Div(cards, style={'display': 'flex', 'flexWrap': 'nowrap', 'gap': '10px'})
    ], style={'display': 'inline-block', 'verticalAlign': 'top', 'marginRight': '30px'})


def create_group_card(group_name, subsets_list):
    """
    Create a simple row for a group containing all its subsets horizontally

    Args:
        group_name: Name of the group
        subsets_list: List of tuples (subset_name, [list of image cards]) in order

    Returns:
        html.Div: Simple div with group label and horizontally scrollable subsets
    """
    # Create subset sections
    subset_sections = []
    for subset_name, cards in subsets_list:
        subset_section = create_subset_section(subset_name, cards)
        subset_sections.append(subset_section)

    return html.Div([
        # Group name on the left
        html.Div([
            html.H5(
                f"Group: {group_name}",
                className='mb-0 text-primary'
            )
        ], style={'display': 'inline-block', 'verticalAlign': 'top', 'minWidth': '150px', 'marginRight': '20px'}),
        # Subsets in a scrollable horizontal container
        html.Div(
            subset_sections,
            style={
                'display': 'inline-block',
                'whiteSpace': 'nowrap',
                'overflowX': 'auto',
                'maxWidth': 'calc(100% - 170px)',
                'verticalAlign': 'top'
            }
        )
    ], style={
        'borderBottom': '2px solid #dee2e6',
        'paddingBottom': '20px',
        'marginBottom': '30px',
        'paddingTop': '10px'
    })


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


def create_multi_group_comparison_view(groups_data):
    """
    Create a multi-group comparison view with each group in its own row
    Each row shows: Group Label | Control → Alternatives

    Args:
        groups_data: List of group dictionaries with 'group_name', 'control', 'alternatives'

    Returns:
        html.Div: Multi-group comparison view with one row per group
    """
    if not groups_data:
        return html.Div([
            html.I(className="fas fa-exclamation-circle fa-2x text-warning mb-3"),
            html.P("No groups to display.", className="text-muted")
        ], className='text-center py-5')

    group_rows = []

    for group_info in groups_data:
        group_name = group_info.get('group_name', 'Ungrouped')
        control = group_info.get('control')
        alternatives = group_info.get('alternatives', [])

        # Create control card
        control_card = None
        if control:
            control_card = create_image_card(
                molecule_id=control.get('molecule_id'),
                phase=control.get('phase'),
                project_id=control.get('project_id'),
                group=control.get('group'),
                subset=control.get('subset'),
                notes=control.get('notes', ''),
                image_url=control.get('image_url')
            )

        # Group alternatives by subset
        alternatives_by_subset = {}
        for img_data in alternatives:
            subset = img_data.get('subset', 'No Subset')
            if subset not in alternatives_by_subset:
                alternatives_by_subset[subset] = []
            alternatives_by_subset[subset].append(img_data)

        # Create alternative subset sections (WITHOUT individual underlines)
        alternative_sections = []
        for subset_name, images in alternatives_by_subset.items():
            subset_cards = []
            for img_data in images:
                card = create_image_card(
                    molecule_id=img_data.get('molecule_id'),
                    phase=img_data.get('phase'),
                    project_id=img_data.get('project_id'),
                    group=img_data.get('group'),
                    subset=img_data.get('subset'),
                    notes=img_data.get('notes', ''),
                    image_url=img_data.get('image_url')
                )
                subset_cards.append(card)

            # Create subset section WITHOUT underline (will add spanning underline later)
            alternative_sections.append(
                html.Div([
                    html.Div(subset_cards, style={'display': 'flex', 'flexWrap': 'nowrap', 'gap': '10px'})
                ], style={'display': 'inline-block', 'verticalAlign': 'top', 'marginRight': '20px'})
            )

        # Create single spanning header with underline for ALL alternatives
        if len(alternatives_by_subset) > 1:
            subset_names = list(alternatives_by_subset.keys())
            alternatives_header = html.Div([
                html.H6(
                    " | ".join(subset_names),
                    className='mb-2 text-secondary text-center',
                    style={
                        'fontSize': '18px',
                        'marginTop': '0px',
                        'textDecoration': 'underline',
                        'width': '100%',
                        'fontWeight': 'bold'
                    }
                )
            ], style={'marginBottom': '10px'})
        else:
            alternatives_header = None

        # Create the row for this group
        group_row = html.Div([
            # Group name header
            html.Div([
                html.H5(group_name, className='text-primary fw-bold',
                         style={'fontSize': '20px', 'marginBottom': '5px', 'display': 'block'})
            ]),
            # Row content
            html.Div([
                # Control section
                html.Div([
                    # Control label
                    html.H6("Control", className='text-success fw-bold d-block text-center mb-1',
                             style={'fontSize': '16px'}),
                    # Control card
                    control_card if control_card else html.Div("No Control", className='text-muted')
                ], style={'display': 'inline-block', 'verticalAlign': 'top', 'marginRight': '20px'}),

                # Arrow
                html.Div([
                    html.I(className="fas fa-arrow-right fa-2x text-primary",
                          style={'marginTop': '80px'})
                ], style={'display': 'inline-block', 'verticalAlign': 'top', 'marginRight': '20px'}),

                # Alternatives with spanning header
                html.Div([
                    # Spanning header for all alternatives (if multiple subsets)
                    alternatives_header if alternatives_header else html.Div(),
                    # Alternative sections
                    html.Div(
                        alternative_sections if alternative_sections else [html.Div("No Alternatives", className='text-muted')],
                        style={'display': 'flex', 'flexWrap': 'nowrap', 'gap': '10px'}
                    )
                ], style={'display': 'inline-block', 'verticalAlign': 'top', 'whiteSpace': 'nowrap'})
            ], style={'whiteSpace': 'nowrap'})
        ], style={
            'padding': '15px 10px',
            'borderBottom': '2px solid #dee2e6',
            'marginBottom': '20px',
            'overflowX': 'auto'
        })

        group_rows.append(group_row)

    return html.Div(group_rows, style={'padding': '20px'})


def create_alternative_comparison_view(control_images, alternative_images):
    """
    Create an alternative comparison view with control on left and alternatives grouped by subset on right

    Args:
        control_images: List of images marked as control
        alternative_images: List of images not marked as control

    Returns:
        html.Div: Comparison view with control -> arrow -> alternatives (grouped by subset)
    """
    if not control_images:
        return html.Div([
            html.I(className="fas fa-exclamation-circle fa-2x text-warning mb-3"),
            html.P("Please mark at least one row as 'Control' in the table.", className="text-muted")
        ], className='text-center py-5')

    # Create control section
    control_cards = []
    for img_data in control_images:
        card = create_image_card(
            molecule_id=img_data['molecule_id'],
            phase=img_data['phase'],
            project_id=img_data['project_id'],
            group=img_data['group'],
            subset=img_data['subset'],
            notes=img_data.get('notes', ''),
            image_url=img_data['image_url']
        )
        control_cards.append(card)

    # Group alternatives by subset
    alternatives_by_subset = {}
    for img_data in alternative_images:
        subset = img_data.get('subset', 'No Subset')
        if subset not in alternatives_by_subset:
            alternatives_by_subset[subset] = []
        alternatives_by_subset[subset].append(img_data)

    # Create alternative subset sections WITHOUT individual underlines
    alternative_sections = []
    for subset_name, images in alternatives_by_subset.items():
        subset_cards = []
        for img_data in images:
            card = create_image_card(
                molecule_id=img_data['molecule_id'],
                phase=img_data['phase'],
                project_id=img_data['project_id'],
                group=img_data['group'],
                subset=img_data['subset'],
                notes=img_data.get('notes', ''),
                image_url=img_data['image_url']
            )
            subset_cards.append(card)

        # Create subset section WITHOUT underline
        alternative_sections.append(
            html.Div(
                subset_cards,
                style={'display': 'inline-flex', 'flexWrap': 'nowrap', 'gap': '10px', 'marginRight': '20px'}
            )
        )

    # Create single spanning header with underline for ALL alternatives
    if len(alternatives_by_subset) > 1:
        subset_names = list(alternatives_by_subset.keys())
        alternatives_header = html.Div([
            html.H6(
                " | ".join(subset_names),
                className='text-secondary text-center',
                style={
                    'fontSize': '14px',
                    'marginTop': '0px',
                    'marginBottom': '8px',
                    'textDecoration': 'underline',
                    'width': '100%'
                }
            )
        ])
    else:
        alternatives_header = html.Div(style={'height': '0px'})

    return html.Div([
        # Control on the left
        html.Div([
            html.H6("Control", className='text-center mb-2 text-success fw-bold',
                    style={'fontSize': '16px'}),
            html.Hr(className='mt-0 mb-2', style={'margin': '0', 'width': '100%'}),
            html.Div(control_cards, style={'display': 'flex', 'flexDirection': 'column', 'gap': '10px'})
        ], style={'display': 'inline-block', 'verticalAlign': 'top', 'marginRight': '40px'}),

        # Arrow
        html.Div([
            html.I(className="fas fa-arrow-right fa-3x text-primary",
                   style={'marginTop': '80px'})
        ], style={'display': 'inline-block', 'verticalAlign': 'top', 'marginRight': '40px'}),

        # Alternatives with spanning header
        html.Div([
            alternatives_header,
            html.Div(
                alternative_sections,
                style={'display': 'flex', 'flexWrap': 'nowrap', 'gap': '0px'}
            )
        ], style={'display': 'inline-block', 'verticalAlign': 'top', 'whiteSpace': 'nowrap'})
    ], style={'padding': '20px', 'overflowX': 'auto', 'whiteSpace': 'nowrap'})
