"""
Image Generation Callbacks
Handles generating the visual layout from table data
"""

from dash import callback, Input, Output, State, html, no_update, ALL
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc

from ..components.image_display import (
    create_image_card,
    create_group_card,
    create_empty_state,
    create_alternative_comparison_view,
    create_multi_group_comparison_view
)
from ..utils.layout_helpers import (
    validate_table_data,
    get_image_url
)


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
         State('control-title-store', 'data')],
        prevent_initial_call=True
    )
    def generate_image_layout(n_clicks, table_data, selected_rows, control_title):
        """
        Generate the unified image layout from table data

        Args:
            n_clicks: Number of clicks on generate button
            table_data: Current table data
            selected_rows: List of selected row indices (marked as control)
            control_title: Custom title for control items

        Returns:
            Tuple of (layout_children, alert_msg, alert_color, alert_open, grouped_data, export_btn_style)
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
            return no_update, error_msg, "danger", True, {}, {'display': 'none'}

        # Unified Layout Mode: group controls with their alternatives
        selected_rows_set = set(selected_rows or [])

        # Group data by group name
        groups_dict = {}
        for idx, row in enumerate(table_data):
            # Add image URL to row (with automatic local fallback)
            row_with_url = row.copy()
            row_with_url['image_url'] = get_image_url(
                molecule_id=row.get('molecule_id'),
                project_id=row.get('project_id')
            )

            group_name = row_with_url.get('group', 'Ungrouped')
            if group_name not in groups_dict:
                groups_dict[group_name] = {'control': None, 'alternatives': []}

            if idx in selected_rows_set:
                groups_dict[group_name]['control'] = row_with_url
            else:
                groups_dict[group_name]['alternatives'].append(row_with_url)

        # Convert to list format for PowerPoint export
        grouped_data = []
        for group_name in sorted(groups_dict.keys()):
            group_info = groups_dict[group_name]
            if group_info['control'] or group_info['alternatives']:
                grouped_data.append({
                    'group_name': group_name,
                    'control': group_info['control'],
                    'alternatives': group_info['alternatives']
                })

        if not grouped_data:
            return create_empty_state(), "No images to display", "warning", True, {}, {'display': 'none'}

        # Use unified multi-group comparison view for all cases
        total_controls = sum(1 for g in grouped_data if g['control'])
        total_alternatives = sum(len(g['alternatives']) for g in grouped_data)

        layout = create_multi_group_comparison_view(grouped_data, control_title)
        
        if len(grouped_data) == 1:
            success_msg = f"Generated layout with {total_controls} control(s) and {total_alternatives} alternative(s)"
        else:
            success_msg = f"Generated multi-group layout with {total_controls} control(s) and {total_alternatives} alternative(s) across {len(grouped_data)} groups"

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
