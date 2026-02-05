"""
Table Management Callbacks
Handles operations on the configuration DataTable
"""

from dash import callback, Input, Output, State, no_update
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc

from ..components.config_table import get_sample_data
from ..utils.layout_helpers import calculate_stats


def register_callbacks(app):
    """Register table management callbacks"""

    @app.callback(
        [Output('image-config-table', 'data'),
         Output('table-alert', 'children'),
         Output('table-alert', 'color'),
         Output('table-alert', 'is_open')],
        [Input('add-row-btn', 'n_clicks'),
         Input('load-sample-btn', 'n_clicks'),
         Input('clear-table-btn', 'n_clicks')],
        [State('image-config-table', 'data')],
        prevent_initial_call=True
    )
    def manage_table_rows(add_clicks, load_clicks, clear_clicks, current_data):
        """
        Handle adding rows, loading sample data, and clearing the table

        Args:
            add_clicks: Number of clicks on add row button
            load_clicks: Number of clicks on load sample button
            clear_clicks: Number of clicks on clear button
            current_data: Current table data

        Returns:
            Tuple of (table_data, alert_message, alert_color, alert_is_open)
        """
        from dash import callback_context

        if not callback_context.triggered:
            raise PreventUpdate

        button_id = callback_context.triggered[0]['prop_id'].split('.')[0]

        if button_id == 'add-row-btn':
            # Add a new empty row
            new_row = {
                'molecule_id': '',
                'phase': '',
                'project_id': '',
                'group': '',
                'subset': '',
                'notes': ''
            }
            new_data = (current_data or []) + [new_row]
            return new_data, "New row added", "success", True

        elif button_id == 'load-sample-btn':
            # Load sample data
            sample_data = get_sample_data()
            return sample_data, "Sample data loaded", "info", True

        elif button_id == 'clear-table-btn':
            # Clear all data
            return [], "Table cleared", "warning", True

        return no_update, no_update, no_update, no_update

    @app.callback(
        [Output('stat-total-images', 'children'),
         Output('stat-total-groups', 'children'),
         Output('stat-total-phases', 'children'),
         Output('stat-total-projects', 'children'),
         Output('table-data-store', 'data')],
        [Input('image-config-table', 'data')],
        prevent_initial_call=False
    )
    def update_stats(table_data):
        """
        Update statistics based on table data

        Args:
            table_data: Current table data

        Returns:
            Tuple of stat values and stored data
        """
        if not table_data:
            return "0", "0", "0", "0", []

        stats = calculate_stats(table_data)

        return (
            str(stats['total_images']),
            str(stats['total_groups']),
            str(stats['total_phases']),
            str(stats['total_projects']),
            table_data
        )
