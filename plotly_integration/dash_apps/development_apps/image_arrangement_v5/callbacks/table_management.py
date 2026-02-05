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
            # Load sample data with first row pre-selected as control
            sample_data = get_sample_data()
            return sample_data, [0], "Sample data loaded", "info", True

        elif button_id == 'load-multi-group-btn':
            # Load multi-group sample data with one control per group pre-selected
            # Controls: SI-207X6 (idx 0), SI-207T3 (idx 9), SI-207T5 (idx 11), SI-207X19 (idx 13)
            multi_group_data = get_multi_group_sample_data()
            return multi_group_data, [0, 9, 11, 13], "Multi-group data loaded", "info", True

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

    @app.callback(
        [Output('layout-mode-store', 'data'),
         Output('comparison-instructions', 'style'),
         Output('control-title-container', 'style'),
         Output('image-config-table', 'columns'),
         Output('image-config-table', 'row_selectable')],
        [Input('layout-mode-selector', 'value')],
        prevent_initial_call=False
    )
    def toggle_layout_mode(mode):
        """
        Toggle between comparison mode and simple grid mode
        Show/hide mode-specific UI elements and update table columns
        Enable/disable row selection based on mode

        Args:
            mode: Selected layout mode ('comparison' or 'simple_grid')

        Returns:
            Tuple of (mode, instructions_style, control_title_style, table_columns, row_selectable)
        """
        # Import here to avoid circular dependency
        from ..components.config_table import PHASE_OPTIONS

        if mode == 'simple_grid':
            # Simple grid mode: only show Project ID column, disable row selection
            simple_columns = [
                {
                    'name': 'Molecule ID / Project ID',
                    'id': 'project_id',
                    'type': 'text',
                    'editable': True
                }
            ]
            # Hide comparison-specific UI elements, disable row selection
            return mode, {'display': 'none'}, {'display': 'none'}, simple_columns, False
        else:
            # Comparison mode: show all columns, enable row selection
            comparison_columns = [
                {
                    'name': 'Project ID',
                    'id': 'project_id',
                    'type': 'text',
                    'editable': True
                },
                {
                    'name': 'Phase',
                    'id': 'phase',
                    'presentation': 'dropdown',
                    'editable': True
                },
                {
                    'name': 'Group',
                    'id': 'group',
                    'type': 'text',
                    'editable': True
                },
                {
                    'name': 'Subset',
                    'id': 'subset',
                    'type': 'text',
                    'editable': True
                },
                {
                    'name': 'Annotations',
                    'id': 'notes',
                    'type': 'text',
                    'editable': True
                }
            ]
            # Show comparison-specific UI elements (default behavior), enable row selection
            return mode, {}, {}, comparison_columns, 'multi'
