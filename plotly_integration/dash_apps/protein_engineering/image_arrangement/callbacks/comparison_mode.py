"""
Comparison Mode Callbacks
Handles switching between grid and comparison views
"""

from dash import callback, Input, Output, State, html, ALL, no_update
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc

from ..components.image_display import create_comparison_view
from ..utils.layout_helpers import filter_images_by_selection


def register_callbacks(app):
    """Register comparison mode callbacks"""

    @app.callback(
        [Output('current-view-mode', 'data'),
         Output('grid-view-btn', 'active'),
         Output('grid-view-btn', 'outline'),
         Output('comparison-view-btn', 'active'),
         Output('comparison-view-btn', 'outline'),
         Output('selection-card', 'style'),
         Output('display-mode-title', 'children')],
        [Input('grid-view-btn', 'n_clicks'),
         Input('comparison-view-btn', 'n_clicks')],
        [State('current-view-mode', 'data')],
        prevent_initial_call=True
    )
    def toggle_view_mode(grid_clicks, comparison_clicks, current_mode):
        """
        Toggle between grid and comparison view modes

        Args:
            grid_clicks: Number of clicks on grid view button
            comparison_clicks: Number of clicks on comparison view button
            current_mode: Current view mode

        Returns:
            Tuple of (mode, grid_active, grid_outline, comp_active, comp_outline, selection_display, title)
        """
        from dash import callback_context

        if not callback_context.triggered:
            raise PreventUpdate

        button_id = callback_context.triggered[0]['prop_id'].split('.')[0]

        if button_id == 'grid-view-btn':
            return (
                'grid',
                True,      # grid active
                False,     # grid not outline
                False,     # comparison not active
                True,      # comparison outline
                {'display': 'none'},  # hide selection card
                "Image Layout - Grid View"
            )
        elif button_id == 'comparison-view-btn':
            return (
                'comparison',
                False,     # grid not active
                True,      # grid outline
                True,      # comparison active
                False,     # comparison not outline
                {'display': 'block'},  # show selection card
                "Image Layout - Comparison View"
            )

        return no_update

    @app.callback(
        Output('image-display-content', 'children', allow_duplicate=True),
        [Input('current-view-mode', 'data'),
         Input({'type': 'image-checkbox', 'index': ALL}, 'value')],
        [State('table-data-store', 'data'),
         State({'type': 'image-checkbox', 'index': ALL}, 'id')],
        prevent_initial_call=True
    )
    def update_display_based_on_mode(view_mode, checkbox_values, table_data, checkbox_ids):
        """
        Update the display content based on the current view mode

        Args:
            view_mode: Current view mode (grid or comparison)
            checkbox_values: List of checkbox states
            table_data: Current table data
            checkbox_ids: List of checkbox IDs

        Returns:
            Updated display content
        """
        from dash import callback_context

        if not callback_context.triggered:
            raise PreventUpdate

        trigger = callback_context.triggered[0]['prop_id']

        # If view mode changed to grid, don't update (grid is handled by generate_layout)
        if 'current-view-mode' in trigger and view_mode == 'grid':
            raise PreventUpdate

        # Handle comparison mode
        if view_mode == 'comparison':
            if not table_data:
                return html.Div([
                    html.I(className="fas fa-exclamation-circle fa-2x text-warning mb-3"),
                    html.P("No data available. Generate layout first.", className="text-muted")
                ], className='text-center py-5')

            # Get selected molecule IDs
            selected_ids = [
                checkbox_ids[i]['index']
                for i, value in enumerate(checkbox_values)
                if value
            ]

            if not selected_ids or len(selected_ids) < 2:
                return html.Div([
                    html.I(className="fas fa-info-circle fa-2x text-info mb-3"),
                    html.P("Please select at least 2 images to compare using the checkboxes on the right.",
                           className="text-muted")
                ], className='text-center py-5')

            # Filter and display selected images
            selected_images = filter_images_by_selection(table_data, selected_ids)

            return create_comparison_view(selected_images)

        return no_update

    @app.callback(
        Output('selected-images-store', 'data'),
        [Input({'type': 'image-checkbox', 'index': ALL}, 'value')],
        [State({'type': 'image-checkbox', 'index': ALL}, 'id')],
        prevent_initial_call=True
    )
    def store_selected_images(checkbox_values, checkbox_ids):
        """
        Store the selected image IDs

        Args:
            checkbox_values: List of checkbox states
            checkbox_ids: List of checkbox IDs

        Returns:
            List of selected molecule IDs
        """
        if not checkbox_values:
            return []

        selected_ids = [
            checkbox_ids[i]['index']
            for i, value in enumerate(checkbox_values)
            if value
        ]

        return selected_ids
