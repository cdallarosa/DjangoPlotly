"""
Table Management Callbacks
Handles operations on the configuration DataTable
"""

from dash import callback, Input, Output, State, no_update
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc

from ..components.config_table import get_sample_data, get_multi_group_sample_data
from ..utils.layout_helpers import calculate_stats


def register_callbacks(app):
    """Register table management callbacks"""

    @app.callback(
        [Output('image-config-table', 'data'),
         Output('image-config-table', 'selected_rows'),
         Output('table-alert', 'children'),
         Output('table-alert', 'color'),
         Output('table-alert', 'is_open')],
        [Input('add-row-btn', 'n_clicks'),
         Input('load-sample-btn', 'n_clicks'),
         Input('load-multi-group-btn', 'n_clicks'),
         Input('clear-table-btn', 'n_clicks')],
        [State('image-config-table', 'data')],
        prevent_initial_call=True
    )
    def manage_table_rows(add_clicks, load_clicks, load_multi_clicks, clear_clicks, current_data):
        """
        Handle adding rows, loading sample data, and clearing the table

        Args:
            add_clicks: Number of clicks on add row button
            load_clicks: Number of clicks on load sample button
            load_multi_clicks: Number of clicks on load multi-group button
            clear_clicks: Number of clicks on clear button
            current_data: Current table data

        Returns:
            Tuple of (table_data, selected_rows, alert_message, alert_color, alert_is_open)
        """
        from dash import callback_context

        if not callback_context.triggered:
            raise PreventUpdate

        button_id = callback_context.triggered[0]['prop_id'].split('.')[0]

        if button_id == 'add-row-btn':
            # Add a new empty row
            new_row = {
                'project_id': '',
                'phase': '',
                'group': '',
                'subset': '',
                'notes': ''
            }
            new_data = (current_data or []) + [new_row]
            return new_data, no_update, "New row added", "success", True

        elif button_id == 'load-sample-btn':
            # Load sample data and select control row (index 0 - SI-207X6)
            sample_data = get_sample_data()
            control_rows = [0]
            return sample_data, control_rows, "Sample data loaded (first row selected as control)", "info", True

        elif button_id == 'load-multi-group-btn':
            # Load multi-group sample data and select control rows
            # Controls are at indices: 0 (SI-207X6), 9 (SI-207T3), 11 (SI-207T5), 13 (SI-207X19)
            multi_group_data = get_multi_group_sample_data()
            control_rows = [0, 9, 11, 13]
            return multi_group_data, control_rows, "Multi-group data loaded (4 controls selected from 4 groups)", "info", True

        elif button_id == 'clear-table-btn':
            # Clear all data
            return [], [], "Table cleared", "warning", True

        return no_update, no_update, no_update, no_update, no_update

    @app.callback(
        Output('table-data-store', 'data'),
        [Input('image-config-table', 'data')],
        prevent_initial_call=False
    )
    def update_table_store(table_data):
        """
        Update table data store

        Args:
            table_data: Current table data

        Returns:
            Table data for storage
        """
        return table_data or []

    @app.callback(
        Output('selected-rows-store', 'data'),
        [Input('image-config-table', 'selected_rows')],
        prevent_initial_call=False
    )
    def update_selected_rows_store(selected_rows):
        """
        Update selected rows store

        Args:
            selected_rows: Currently selected row indices

        Returns:
            Selected row indices for storage
        """
        return selected_rows or []
