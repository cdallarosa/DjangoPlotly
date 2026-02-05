"""
Export Layout Callbacks
Handles exporting the layout to various formats
"""

from dash import callback, Input, Output, State, no_update
from dash.exceptions import PreventUpdate
import json

from ..utils.layout_helpers import export_table_to_csv


def register_callbacks(app):
    """Register export callbacks"""

    @app.callback(
        [Output('download-csv', 'data'),
         Output('table-alert', 'children', allow_duplicate=True),
         Output('table-alert', 'color', allow_duplicate=True),
         Output('table-alert', 'is_open', allow_duplicate=True)],
        [Input('export-pdf-btn', 'n_clicks'),
         Input('export-image-btn', 'n_clicks')],
        [State('table-data-store', 'data'),
         State('current-view-mode', 'data')],
        prevent_initial_call=True
    )
    def export_layout(pdf_clicks, image_clicks, table_data, view_mode):
        """
        Export the current layout

        Args:
            pdf_clicks: Number of clicks on PDF export button
            image_clicks: Number of clicks on image export button
            table_data: Current table data
            view_mode: Current view mode

        Returns:
            Tuple of (download_data, alert_msg, alert_color, alert_open)
        """
        from dash import callback_context

        if not callback_context.triggered:
            raise PreventUpdate

        if not table_data:
            return (
                no_update,
                "No data to export. Please configure images first.",
                "warning",
                True
            )

        button_id = callback_context.triggered[0]['prop_id'].split('.')[0]

        if button_id == 'export-pdf-btn':
            # For PDF export, we'll export the configuration as CSV for now
            # Future enhancement: Generate actual PDF with images using reportlab
            csv_data = export_table_to_csv(table_data)
            return (
                dict(content=csv_data, filename="image_arrangement_config.csv"),
                "Configuration exported as CSV. PDF export with images coming soon!",
                "info",
                True
            )

        elif button_id == 'export-image-btn':
            # For image export, we'll export the configuration as JSON for now
            # Future enhancement: Generate actual screenshot using html2image or similar
            json_data = json.dumps(table_data, indent=2)
            return (
                dict(content=json_data, filename="image_arrangement_config.json"),
                "Configuration exported as JSON. Image export coming soon!",
                "info",
                True
            )

        return no_update, no_update, no_update, no_update

    @app.callback(
        Output('download-csv', 'data', allow_duplicate=True),
        [Input('image-config-table', 'export_format')],
        [State('image-config-table', 'data')],
        prevent_initial_call=True
    )
    def export_table_data(export_format, table_data):
        """
        Export table data when using DataTable's built-in export

        Args:
            export_format: Export format requested
            table_data: Current table data

        Returns:
            Download data dictionary
        """
        if not export_format or not table_data:
            raise PreventUpdate

        csv_data = export_table_to_csv(table_data)
        return dict(content=csv_data, filename="table_export.csv")
