"""
Export Callbacks for Simplified SEC App
Handles exporting table data and plots
"""

import pandas as pd
from dash import callback, Input, Output, State, no_update
from dash.exceptions import PreventUpdate
import io


@callback(
    Output('download-table-data', 'data'),
    Input('export-table-btn', 'n_clicks'),
    State('config-table', 'data'),
    prevent_initial_call=True
)
def export_table_data(n_clicks, table_data):
    """
    Export configuration table data to Excel

    Args:
        n_clicks: Number of clicks on export button
        table_data: Current table data

    Returns:
        dict: Download data
    """
    if not table_data:
        raise PreventUpdate

    # Convert to DataFrame
    df = pd.DataFrame(table_data)

    # Export to Excel
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Configuration', index=False)

    output.seek(0)

    return {
        'content': output.getvalue(),
        'filename': 'sec_plot_configuration.xlsx',
        'type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    }
