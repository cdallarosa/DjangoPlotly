"""
Table Management Callbacks for Simplified SEC App
Handles adding, deleting, and clearing table rows
"""

from dash import callback, Input, Output, State, no_update
from dash.exceptions import PreventUpdate


def get_sample_data():
    """
    Get sample data for demonstration

    Returns:
        list: Sample table rows
    """
    return [
        {
            'project_id': 'P12345',
            'system_name': 'Alliance',
            'sample_result_id': 'FD-001-123',
            'label': 'Day 0',
            'plot_number': 1,
            'peak_mode': 1
        },
        {
            'project_id': 'P12345',
            'system_name': 'Alliance',
            'sample_result_id': 'FD-001-124',
            'label': 'Day 0',
            'plot_number': 1,
            'peak_mode': 1
        },
        {
            'project_id': 'P12345',
            'system_name': 'Alliance',
            'sample_result_id': 'FD-001-125',
            'label': 'Day 1',
            'plot_number': 2,
            'peak_mode': 1
        },
        {
            'project_id': 'P12345',
            'system_name': 'Alliance',
            'sample_result_id': 'FD-001-126',
            'label': 'Day 2',
            'plot_number': 2,
            'peak_mode': 1
        },
        {
            'project_id': 'P12345',
            'system_name': 'Alliance',
            'sample_result_id': 'FD-001-127',
            'label': 'Day 3',
            'plot_number': 2,
            'peak_mode': 1
        }
    ]


@callback(
    [Output('config-table', 'data'),
     Output('table-alert', 'children'),
     Output('table-alert', 'style')],
    [Input('add-row-btn', 'n_clicks'),
     Input('load-sample-btn', 'n_clicks'),
     Input('clear-table-btn', 'n_clicks')],
    [State('config-table', 'data')],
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
        Tuple of (table_data, alert_message, alert_style)
    """
    from dash import callback_context

    if not callback_context.triggered:
        raise PreventUpdate

    button_id = callback_context.triggered[0]['prop_id'].split('.')[0]

    # Default alert style
    alert_style_hidden = {
        'padding': '12px',
        'borderRadius': '8px',
        'marginBottom': '16px',
        'display': 'none',
        'fontSize': '14px',
        'fontWeight': '500'
    }

    alert_style_success = {
        **alert_style_hidden,
        'display': 'block',
        'backgroundColor': '#d1fae5',
        'color': '#065f46',
        'border': '1px solid #10b981'
    }

    alert_style_warning = {
        **alert_style_hidden,
        'display': 'block',
        'backgroundColor': '#fef3c7',
        'color': '#92400e',
        'border': '1px solid #f59e0b'
    }

    if button_id == 'add-row-btn':
        # Add a new empty row
        new_row = {
            'project_id': '',
            'system_name': '',
            'sample_result_id': '',
            'label': '',
            'plot_number': 1,
            'peak_mode': 1
        }
        new_data = (current_data or []) + [new_row]
        return new_data, "✓ New row added successfully", alert_style_success

    elif button_id == 'load-sample-btn':
        # Load sample data
        sample_data = get_sample_data()
        return sample_data, "✓ Sample data loaded successfully", alert_style_success

    elif button_id == 'clear-table-btn':
        # Clear all data
        return [], "⚠ Table cleared", alert_style_warning

    return no_update, no_update, no_update


@callback(
    Output('id-type-store', 'data'),
    Input('id-type-dropdown', 'value'),
    prevent_initial_call=False
)
def update_id_type(id_type):
    """
    Update the ID type store when dropdown changes

    Args:
        id_type: Selected ID type ('result_id' or 'sample_id')

    Returns:
        str: ID type value
    """
    return id_type


@callback(
    Output('table-data-store', 'data'),
    Input('config-table', 'data'),
    prevent_initial_call=False
)
def update_table_store(table_data):
    """
    Update table data store when table changes

    Args:
        table_data: Current table data

    Returns:
        list: Table data
    """
    return table_data or []
