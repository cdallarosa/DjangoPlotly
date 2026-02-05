"""
Image Generation Callbacks
Handles generating the visual layout from table data
"""

from dash import callback, Input, Output, State, html, no_update
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc

from ..components.image_display import (
    create_image_card,
    create_group_section,
    create_empty_state
)
from ..utils.layout_helpers import (
    validate_table_data,
    group_images_by_group_and_subset,
    sort_grouped_data
)


def register_callbacks(app):
    """Register image generation callbacks"""

    @app.callback(
        [Output('image-display-content', 'children'),
         Output('table-alert', 'children', allow_duplicate=True),
         Output('table-alert', 'color', allow_duplicate=True),
         Output('table-alert', 'is_open', allow_duplicate=True),
         Output('grouped-data-store', 'data'),
         Output('image-selection-checklist', 'children')],
        [Input('generate-layout-btn', 'n_clicks')],
        [State('table-data-store', 'data'),
         State('current-view-mode', 'data')],
        prevent_initial_call=True
    )
    def generate_image_layout(n_clicks, table_data, view_mode):
        """
        Generate the image layout from table data

        Args:
            n_clicks: Number of clicks on generate button
            table_data: Current table data
            view_mode: Current view mode (grid or comparison)

        Returns:
            Tuple of (layout_children, alert_msg, alert_color, alert_open, grouped_data, checklist)
        """
        if not n_clicks:
            raise PreventUpdate

        # Validate data
        is_valid, errors = validate_table_data(table_data)

        if not is_valid:
            error_msg = html.Div([
                html.Strong("Validation errors:"),
                html.Ul([html.Li(err) for err in errors])
            ])
            return no_update, error_msg, "danger", True, {}, no_update

        # Group images by group and subset
        grouped_data = group_images_by_group_and_subset(table_data)
        sorted_groups = sort_grouped_data(grouped_data)

        if not sorted_groups:
            return create_empty_state(), "No images to display", "warning", True, {}, []

        # Create the layout sections
        layout_sections = []
        for group, subset, images in sorted_groups:
            # Create image cards for this group
            cards = []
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
                cards.append(card)

            # Create the group section
            section = create_group_section(group, subset, cards)
            layout_sections.append(section)

        # Create checklist for image selection (for comparison mode)
        checklist_items = []
        for row in table_data:
            checklist_items.append(
                dbc.Checkbox(
                    id={'type': 'image-checkbox', 'index': row['molecule_id']},
                    label=f"{row['molecule_id']} ({row['phase']})",
                    value=False,
                    className='mb-2'
                )
            )

        success_msg = f"Generated layout with {len(table_data)} images in {len(sorted_groups)} group(s)"

        return (
            html.Div(layout_sections),
            success_msg,
            "success",
            True,
            grouped_data,
            checklist_items
        )

    @app.callback(
        [Output('image-modal', 'is_open'),
         Output('modal-image-title', 'children'),
         Output('modal-image-content', 'src'),
         Output('modal-image-metadata', 'children')],
        [Input({'type': 'image-item', 'index': State}, 'n_clicks')],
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
            return not is_open, "", "", ""

        # Extract molecule ID from the pattern-matching ID
        import json
        try:
            id_dict = json.loads(triggered_id.split('.')[0])
            molecule_id = id_dict['index']
        except:
            return not is_open, "", "", ""

        # Find the image data
        image_data = next((row for row in table_data if row['molecule_id'] == molecule_id), None)

        if not image_data:
            return not is_open, "", "", ""

        # Create metadata display
        from ..utils.layout_helpers import get_image_url
        image_url = get_image_url(molecule_id)

        metadata = html.Div([
            dbc.Row([
                dbc.Col([
                    html.P([html.Strong("Molecule ID: "), molecule_id]),
                    html.P([html.Strong("Phase: "), image_data['phase']]),
                    html.P([html.Strong("Project ID: "), image_data['project_id']])
                ], md=6),
                dbc.Col([
                    html.P([html.Strong("Group: "), image_data['group']]),
                    html.P([html.Strong("Subset: "), image_data['subset']]),
                    html.P([html.Strong("Notes: "), image_data.get('notes', 'N/A')])
                ], md=6)
            ])
        ])

        return True, f"Image Details: {molecule_id}", image_url, metadata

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
