"""
Export Layout Callbacks
Handles exporting the layout to various formats
"""

from dash import callback, Input, Output, State, no_update, dcc
from dash.exceptions import PreventUpdate
import json
import base64
from datetime import datetime

from ..utils.layout_helpers import export_table_to_csv
from ..utils.ppt_export import create_powerpoint_from_layout, create_powerpoint_from_layout_with_grouping


def register_callbacks(app):
    """Register export callbacks"""

    @app.callback(
        [Output('download-ppt', 'data'),
         Output('table-alert', 'children', allow_duplicate=True),
         Output('table-alert', 'color', allow_duplicate=True),
         Output('table-alert', 'is_open', allow_duplicate=True)],
        [Input('export-ppt-btn', 'n_clicks')],
        [State('grouped-data-store', 'data'),
         State('layout-mode-store', 'data')],
        prevent_initial_call=True
    )
    def export_to_powerpoint(n_clicks, grouped_data, layout_mode):
        """
        Export the current layout to PowerPoint

        Args:
            n_clicks: Number of clicks on export button
            grouped_data: Current grouped data
            layout_mode: Current layout mode

        Returns:
            Tuple of (download_data, alert_msg, alert_color, alert_open)
        """
        print(f"\n=== PowerPoint Export Debug ===")
        print(f"n_clicks: {n_clicks}")
        print(f"layout_mode: {layout_mode}")
        print(f"grouped_data keys: {grouped_data.keys() if grouped_data else None}")

        # Debug multi-group vs single-group
        if 'groups' in grouped_data:
            print(f"MULTI-GROUP format detected")
            print(f"Number of groups: {len(grouped_data['groups'])}")
            for idx, g in enumerate(grouped_data['groups']):
                print(f"  Group {idx}: {g.get('group_name')}")
                print(f"    Control: {g.get('control').get('project_id') if g.get('control') else 'NONE'}")
                print(f"    Alternatives: {len(g.get('alternatives', []))}")
        elif 'control' in grouped_data:
            print(f"SINGLE-GROUP format detected")
            print(f"  Controls: {len(grouped_data.get('control', []))}")
            print(f"  Alternatives: {len(grouped_data.get('alternatives', []))}")
        else:
            print(f"UNKNOWN format! Full data: {grouped_data}")

        if not n_clicks:
            print("No clicks detected - preventing update")
            raise PreventUpdate

        if not grouped_data:
            print("No grouped data - returning warning")
            return (
                no_update,
                "No layout generated. Please click 'Generate Layout' first.",
                "warning",
                True
            )

        try:
            print("Starting PowerPoint creation with grouping...")
            # Create PowerPoint with grouping (fallback to standard if grouping fails)
            ppt_io = create_powerpoint_from_layout_with_grouping(
                grouped_data,
                layout_mode=layout_mode,
                title="Molecular Image Arrangement"
            )
            print(f"PowerPoint created successfully, size: {len(ppt_io.getvalue())} bytes")

            # Create filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"image_arrangement_{timestamp}.pptx"
            print(f"Filename: {filename}")

            return (
                dcc.send_bytes(ppt_io.getvalue(), filename),
                "PowerPoint exported successfully!",
                "success",
                True
            )

        except Exception as e:
            print(f"ERROR exporting PowerPoint: {str(e)}")
            import traceback
            traceback.print_exc()
            return (
                no_update,
                f"Error exporting PowerPoint: {str(e)}",
                "danger",
                True
            )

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
