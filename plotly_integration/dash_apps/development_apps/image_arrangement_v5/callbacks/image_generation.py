"""
Image Generation Callbacks
Handles generating the visual layout from table data
"""

from dash import callback, Input, Output, State, html, no_update, ALL
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc
import time

from ..components.image_display import (
    create_image_card,
    create_group_card,
    create_empty_state,
    create_alternative_comparison_view,
    create_multi_group_comparison_view
)
from ..utils.layout_helpers import (
    validate_table_data,
    get_image_url,
    get_raw_image_url
)


def create_simple_grouped_view(groups_dict):
    """
    Create a simplified grouped view showing images by group and subset (no control/alternative)

    Args:
        groups_dict: Dictionary of {group_name: {subset_name: [images...]}}

    Returns:
        html.Div: Grouped layout display
    """
    group_rows = []

    for group_name in sorted(groups_dict.keys()):
        subsets = groups_dict[group_name]

        # Create subset sections for this group
        subset_sections = []
        for subset_name in sorted(subsets.keys()):
            images = subsets[subset_name]

            # Create image cards for this subset
            image_cards = []
            for img_data in images:
                card = create_image_card(
                    molecule_id=img_data.get('molecule_id', ''),
                    phase=img_data.get('phase', ''),
                    project_id=img_data['project_id'],
                    group=img_data.get('group', ''),
                    subset=img_data.get('subset', ''),
                    notes=img_data.get('notes', ''),
                    image_url=img_data['image_url']
                )
                image_cards.append(card)

            # Create subset section
            subset_section = html.Div([
                html.H6(
                    subset_name,
                    className='mb-2 text-secondary text-center',
                    style={'fontSize': '14px', 'marginTop': '0px'}
                ),
                html.Hr(className='mt-0 mb-2', style={'margin': '0'}),
                html.Div(image_cards, style={'display': 'flex', 'flexWrap': 'wrap', 'gap': '10px'})
            ], style={'display': 'inline-block', 'verticalAlign': 'top', 'marginRight': '30px'})

            subset_sections.append(subset_section)

        # Create row for this group
        group_row = html.Div([
            html.Div([
                html.H5(f"Group: {group_name}", className='text-primary mb-3')
            ]),
            html.Div(
                subset_sections,
                style={'overflowX': 'auto', 'whiteSpace': 'nowrap'}
            )
        ], style={
            'borderBottom': '2px solid #dee2e6',
            'paddingBottom': '30px',
            'marginBottom': '30px',
            'paddingTop': '10px'
        })

        group_rows.append(group_row)

    # Remove bottom border from last row
    if group_rows:
        group_rows[-1].style['borderBottom'] = 'none'

    return html.Div(group_rows, style={'padding': '20px'})


def generate_simple_grid_layout(table_data):
    """
    Generate a simple grid layout showing all molecules (no labels, no grouping)

    Args:
        table_data: List of table rows with molecule/project IDs

    Returns:
        Tuple of (layout_children, alert_msg, alert_color, alert_open, grouped_data, export_btn_style)
    """
    print(f"\n{'='*80}")
    print(f"[DEBUG] generate_simple_grid_layout: Starting layout generation")
    print(f"[DEBUG] generate_simple_grid_layout: Received {len(table_data) if table_data else 0} rows")

    if not table_data:
        print(f"[WARN] generate_simple_grid_layout: No table data provided")
        return create_empty_state(), "No molecules to display", "warning", True, {}, {'display': 'none'}

    # Collect all molecule IDs with their image URLs
    molecules = []
    failed_molecules = []
    placeholder_image = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mN8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="

    # THROTTLING: Add delay between requests to prevent shared drive overload
    REQUEST_DELAY_SECONDS = 0.05  # 50ms between each image request
    print(f"[DEBUG] generate_simple_grid_layout: Using {REQUEST_DELAY_SECONDS}s delay between image requests to protect shared drive")

    for idx, row in enumerate(table_data):
        if row.get('project_id'):
            print(f"[DEBUG] generate_simple_grid_layout: Processing row {idx+1}/{len(table_data)}: {row['project_id']}")

            # Add delay BEFORE fetching (except for first image)
            if idx > 0:
                print(f"[THROTTLE] Waiting {REQUEST_DELAY_SECONDS}s before next request...")
                time.sleep(REQUEST_DELAY_SECONDS)

            start_time = time.time()
            image_url = get_image_url(
                molecule_id=row.get('molecule_id'),
                project_id=row.get('project_id')
            )
            elapsed = time.time() - start_time
            print(f"[TIMING] Image fetch took {elapsed:.2f}s")

            # Check if image load failed (returned placeholder)
            is_placeholder = (image_url == placeholder_image)

            molecules.append({
                'project_id': row['project_id'],
                'molecule_id': row.get('molecule_id') or row.get('project_id'),
                'image_url': image_url,
                'export_url': get_raw_image_url(
                    molecule_id=row.get('molecule_id'),
                    project_id=row.get('project_id')
                ),
                'load_failed': is_placeholder
            })

            if is_placeholder:
                failed_molecules.append(row['project_id'])
                print(f"[ERROR] generate_simple_grid_layout: Image load FAILED for {row['project_id']}")
            else:
                print(f"[SUCCESS] generate_simple_grid_layout: Image load SUCCESS for {row['project_id']}")

    if not molecules:
        print(f"[WARN] generate_simple_grid_layout: No valid molecule IDs found")
        return create_empty_state(), "No valid molecule IDs found", "warning", True, {}, {'display': 'none'}

    print(f"[DEBUG] generate_simple_grid_layout: Total molecules: {len(molecules)}")
    print(f"[DEBUG] generate_simple_grid_layout: Failed loads: {len(failed_molecules)}")
    print(f"[DEBUG] generate_simple_grid_layout: Success rate: {(len(molecules) - len(failed_molecules)) / len(molecules) * 100:.1f}%")

    # Create grid layout (5 per row) - NO debug UI, just images
    grid_rows = []
    for i in range(0, len(molecules), 5):
        row_molecules = molecules[i:i+5]

        # Create image cards for this row
        image_cards = []
        for mol in row_molecules:
            card = dbc.Col([
                html.Div([
                    html.Img(
                        src=mol['image_url'],
                        style={
                            'height': '200px',  # Fixed height
                            'width': 'auto',     # Width varies to maintain aspect ratio
                            'objectFit': 'contain',
                            'border': '1px solid #dee2e6',
                            'borderRadius': '4px',
                            'cursor': 'pointer',
                            'display': 'block',
                            'margin': '0 auto'   # Center horizontally
                        },
                        id={'type': 'image-item', 'index': mol['project_id']}
                    ),
                    html.Div(mol['project_id'],
                            className='text-center mt-2 small fw-bold')
                ], style={'textAlign': 'center'})  # Center container
            ], width=12//5, className='mb-3')
            image_cards.append(card)

        grid_rows.append(dbc.Row(image_cards, className='g-2'))

    layout = html.Div([
        dbc.Card([
            dbc.CardHeader([
                html.H5([
                    html.I(className="fas fa-th me-2"),
                    "Simple Grid View"
                ], className='mb-0')
            ]),
            dbc.CardBody(grid_rows)
        ])
    ])

    # Store data for export
    simple_grid_data = {
        'mode': 'simple_grid',
        'molecules': molecules
    }

    success_msg = f"Generated simple grid with {len(molecules)} molecule(s)"

    print(f"[DEBUG] generate_simple_grid_layout: Layout generation complete")
    print(f"[DEBUG] generate_simple_grid_layout: Success summary: {len(molecules) - len(failed_molecules)} loaded, {len(failed_molecules)} failed")
    print(f"{'='*80}\n")

    return layout, success_msg, "success", True, simple_grid_data, {'display': 'block'}


def register_callbacks(app):
    """Register image generation callbacks"""

    # Layout mode callback removed - now using unified single mode

    @app.callback(
        Output('control-title-store', 'data'),
        [Input('control-title-input', 'value')],
        prevent_initial_call=False
    )
    def update_control_title_store(title):
        """Update the control title store when input changes"""
        return title or 'Control'

    @app.callback(
        [Output('image-display-content', 'children'),
         Output('table-alert', 'children', allow_duplicate=True),
         Output('table-alert', 'color', allow_duplicate=True),
         Output('table-alert', 'is_open', allow_duplicate=True),
         Output('grouped-data-store', 'data'),
         Output('export-ppt-btn-container', 'style')],
        [Input('generate-layout-btn', 'n_clicks')],
        [State('table-data-store', 'data'),
         State('selected-rows-store', 'data'),
         State('control-title-store', 'data'),
         State('layout-mode-store', 'data')],
        prevent_initial_call=True
    )
    def generate_image_layout(n_clicks, table_data, selected_rows, control_title, layout_mode):
        """
        Generate the image layout from table data (comparison or simple grid mode)

        Args:
            n_clicks: Number of clicks on generate button
            table_data: Current table data
            selected_rows: List of selected row indices (marked as control)
            control_title: Custom title for control items
            layout_mode: Layout mode ('comparison' or 'simple_grid')

        Returns:
            Tuple of (layout_children, alert_msg, alert_color, alert_open, grouped_data, export_btn_style)
        """
        if not n_clicks:
            raise PreventUpdate

        # Handle Simple Grid Mode (validate differently)
        if layout_mode == 'simple_grid':
            return generate_simple_grid_layout(table_data)

        # Validate data for comparison mode
        is_valid, errors = validate_table_data(table_data)

        if not is_valid:
            error_msg = html.Div([
                html.Strong("Validation errors:"),
                html.Ul([html.Li(err) for err in errors])
            ])
            return no_update, error_msg, "danger", True, {}, {'display': 'none'}

        # Comparison Layout Mode: Control vs Alternatives based on selected rows

        # Prepare all data with image URLs
        all_rows_with_urls = []
        for idx, row in enumerate(table_data):
            row_with_url = row.copy()
            row_with_url['image_url'] = get_image_url(
                molecule_id=row.get('molecule_id'),
                project_id=row.get('project_id')
            )
            # Add raw URL for export (PowerPoint, etc.)
            row_with_url['export_url'] = get_raw_image_url(
                molecule_id=row.get('molecule_id'),
                project_id=row.get('project_id')
            )
            row_with_url['_row_index'] = idx  # Store original index
            all_rows_with_urls.append(row_with_url)

        # Separate control and alternative rows based on selection
        control_rows = []
        alternative_rows = []

        if selected_rows and len(selected_rows) > 0:
            # User has selected specific rows as controls
            for row_data in all_rows_with_urls:
                if row_data['_row_index'] in selected_rows:
                    control_rows.append(row_data)
                else:
                    alternative_rows.append(row_data)
        else:
            # No selection: use first row as control, rest as alternatives
            if all_rows_with_urls:
                control_rows = [all_rows_with_urls[0]]
                alternative_rows = all_rows_with_urls[1:]

        # Group by group name
        groups_dict = {}

        for row_data in all_rows_with_urls:
            group_name = row_data.get('group', 'Ungrouped')
            if group_name not in groups_dict:
                groups_dict[group_name] = {
                    'control': [],
                    'alternatives': []
                }

            # Check if this row is a control or alternative
            if row_data['_row_index'] in [r['_row_index'] for r in control_rows]:
                groups_dict[group_name]['control'].append(row_data)
            else:
                groups_dict[group_name]['alternatives'].append(row_data)

        if not groups_dict:
            return create_empty_state(), "No images to display", "warning", True, {}, {'display': 'none'}

        # Format data for multi-group comparison view
        grouped_data = []
        for group_name in sorted(groups_dict.keys()):
            group_info = groups_dict[group_name]
            # Use first control as THE control, rest become alternatives
            controls = group_info['control']
            alternatives = group_info['alternatives']

            grouped_data.append({
                'group_name': group_name,
                'control': controls[0] if controls else None,
                'alternatives': (controls[1:] if len(controls) > 1 else []) + alternatives
            })

        # Create multi-group comparison view with control vs alternatives
        layout = create_multi_group_comparison_view(grouped_data, control_title or 'Control')

        total_images = len(all_rows_with_urls)
        num_controls = len(control_rows)
        num_alternatives = len(alternative_rows)
        success_msg = f"Generated comparison layout: {num_controls} control(s), {num_alternatives} alternative(s) across {len(groups_dict)} group(s)"

        return (
            layout,
            success_msg,
            "success",
            True,
            {'groups': grouped_data},
            {'display': 'block'}
        )


    @app.callback(
        [Output('image-modal', 'is_open'),
         Output('modal-image-title', 'children'),
         Output('modal-image-content', 'src'),
         Output('modal-image-metadata', 'children')],
        [Input({'type': 'image-item', 'index': ALL}, 'n_clicks')],
        [State('table-data-store', 'data'),
         State('image-modal', 'is_open')],
        prevent_initial_call=True
    )
    def toggle_image_modal(n_clicks, table_data, is_open):
        """
        Toggle the image preview modal when an image is clicked

        Args:
            n_clicks: Number of clicks on image
            table_data: Current table data
            is_open: Current modal state

        Returns:
            Tuple of (is_open, title, src, metadata)
        """
        from dash import callback_context

        if not callback_context.triggered:
            raise PreventUpdate

        # Get the molecule ID from the triggered component
        triggered_id = callback_context.triggered[0]['prop_id']

        if 'image-item' not in triggered_id:
            raise PreventUpdate

        # Check if any image was actually clicked (n_clicks > 0)
        if not any(n_clicks) or all(click is None for click in n_clicks):
            raise PreventUpdate

        # Extract project ID from the pattern-matching ID
        import json
        try:
            id_dict = json.loads(triggered_id.split('.')[0])
            project_id = id_dict['index']
        except:
            return not is_open, "", "", ""

        # Find the image data by project_id
        image_data = next((row for row in table_data if row['project_id'] == project_id), None)

        if not image_data:
            return not is_open, "", "", ""

        # Create metadata display
        from ..utils.layout_helpers import get_image_url
        image_url = get_image_url(
            molecule_id=image_data.get('molecule_id'),
            project_id=image_data.get('project_id')
        )

        metadata = html.Div([
            dbc.Row([
                dbc.Col([
                    html.P([html.Strong("Project ID: "), image_data['project_id']]),
                    html.P([html.Strong("Phase: "), image_data['phase']])
                ], md=6),
                dbc.Col([
                    html.P([html.Strong("Group: "), image_data['group']]),
                    html.P([html.Strong("Subset: "), image_data['subset']]),
                    html.P([html.Strong("Notes: "), image_data.get('notes', 'N/A')])
                ], md=6)
            ])
        ])

        return True, f"Image Details: {project_id}", image_url, metadata

    @app.callback(
        Output('image-modal', 'is_open', allow_duplicate=True),
        [Input('close-modal-btn', 'n_clicks')],
        [State('image-modal', 'is_open')],
        prevent_initial_call=True
    )
    def close_modal(n_clicks, is_open):
        """Close the image modal"""
        if n_clicks:
            return False
        return is_open
