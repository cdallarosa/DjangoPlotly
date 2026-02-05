"""
Excel Template Callbacks for SEC App
Handles template download, upload, and mode switching
"""

from dash import Input, Output, State, no_update, html, dash_table
from dash.exceptions import PreventUpdate
import pandas as pd
import io
import base64


def register_excel_callbacks(app):
    """Register all Excel template callbacks with the app instance"""

    @app.callback(
        Output('input-mode-store', 'data'),
        Input('input-mode-selector', 'value'),
        prevent_initial_call=False
    )
    def update_input_mode(mode):
        """Update the input mode store when radio button changes"""
        print(f"📝 Input mode changed to: {mode}")
        return mode

    @app.callback(
        [Output('datatable-mode-section', 'style'),
         Output('excel-mode-section', 'style')],
        Input('input-mode-store', 'data'),
        prevent_initial_call=False
    )
    def toggle_input_mode_display(mode):
        """
        Toggle visibility between DataTable and Excel mode sections

        Args:
            mode: 'datatable' or 'excel'

        Returns:
            Tuple of (datatable_style, excel_style)
        """
        base_style = {
            'backgroundColor': '#f8fafc',
            'borderRadius': '12px',
            'padding': '20px',
            'border': '2px solid #e5e7eb'
        }

        if mode == 'datatable':
            datatable_style = {**base_style, 'display': 'block'}
            excel_style = {**base_style, 'display': 'none'}
        else:  # excel mode
            datatable_style = {**base_style, 'display': 'none'}
            excel_style = {**base_style, 'display': 'block'}

        print(f"🔄 Toggling input mode: {mode}")
        print(f"   DataTable display: {datatable_style.get('display')}")
        print(f"   Excel display: {excel_style.get('display')}")

        return datatable_style, excel_style

    @app.callback(
        Output('download-excel-template', 'data'),
        Input('download-template-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    def download_template(n_clicks):
        """
        Generate and download an Excel template with the correct columns

        Args:
            n_clicks: Number of button clicks

        Returns:
            Download dict for dcc.Download component
        """
        # Create a DataFrame with the template columns
        template_data = {
            'project_id': ['Example-001', 'Example-001', 'Example-002'],
            'sample_result_id': ['12345', '12346', '12347'],
            'system_name': ['Alliance', 'Alliance', 'Alliance'],
            'label': ['Sample A', 'Sample B', 'Sample C'],
            'plot_number': [1, 1, 2],
            'peak_mode': [1, 1, 2]
        }

        df = pd.DataFrame(template_data)

        # Create Excel file in memory
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='SEC Configuration', index=False)

            # Get the worksheet to add some formatting
            worksheet = writer.sheets['SEC Configuration']

            # Set column widths
            worksheet.column_dimensions['A'].width = 15  # project_id
            worksheet.column_dimensions['B'].width = 20  # sample_result_id
            worksheet.column_dimensions['C'].width = 15  # system_name
            worksheet.column_dimensions['D'].width = 15  # label
            worksheet.column_dimensions['E'].width = 10  # plot_number
            worksheet.column_dimensions['F'].width = 15  # peak_mode

        output.seek(0)

        # Base64 encode the content for Dash download component
        content_base64 = base64.b64encode(output.getvalue()).decode('utf-8')

        return {
            'content': content_base64,
            'filename': 'sec_configuration_template.xlsx',
            'type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'base64': True
        }

    @app.callback(
        [Output('config-table', 'data'),
         Output('table-data-store', 'data'),
         Output('id-type-store', 'data'),
         Output('upload-status', 'children'),
         Output('excel-preview', 'children')],
        Input('upload-excel-template', 'contents'),
        [State('upload-excel-template', 'filename'),
         State('id-type-dropdown', 'value')],
        prevent_initial_call=True
    )
    def upload_excel_template(contents, filename, id_type):
        """
        Parse uploaded Excel file and update the configuration table

        Args:
            contents: Base64 encoded file contents
            filename: Name of uploaded file

        Returns:
            Tuple of (table_data, status_message, preview_component)
        """
        if contents is None:
            raise PreventUpdate

        try:
            # Decode the base64 string
            content_type, content_string = contents.split(',')
            decoded = base64.b64decode(content_string)

            # Read Excel file
            df = pd.read_excel(io.BytesIO(decoded))

            # Validate required columns
            required_columns = ['project_id', 'sample_result_id', 'system_name', 'label', 'plot_number', 'peak_mode']
            missing_columns = [col for col in required_columns if col not in df.columns]

            if missing_columns:
                error_message = html.Div([
                    html.Div([
                        html.Span("❌ ", style={'marginRight': '8px'}),
                        f"Missing required columns: {', '.join(missing_columns)}"
                    ], style={
                        'padding': '12px',
                        'backgroundColor': '#fee2e2',
                        'border': '1px solid #dc2626',
                        'borderRadius': '8px',
                        'color': '#991b1b',
                        'fontSize': '13px',
                        'fontWeight': '500'
                    })
                ])
                return no_update, no_update, no_update, error_message, no_update

            # Convert DataFrame to list of dicts for DataTable
            table_data = df[required_columns].to_dict('records')

            # Create success message
            success_message = html.Div([
                html.Div([
                    html.Span("✅ ", style={'marginRight': '8px'}),
                    f"Successfully loaded {len(table_data)} rows from {filename}"
                ], style={
                    'padding': '12px',
                    'backgroundColor': '#d1fae5',
                    'border': '1px solid #10b981',
                    'borderRadius': '8px',
                    'color': '#065f46',
                    'fontSize': '13px',
                    'fontWeight': '500'
                })
            ])

            # Create preview with actual data table
            preview = html.Div([
                html.H5("Preview:", style={
                    'margin': '0 0 12px 0',
                    'color': '#374151',
                    'fontSize': '14px',
                    'fontWeight': '600'
                }),
                html.Div([
                    html.Div(f"📊 {len(table_data)} samples loaded", style={'fontSize': '13px', 'marginBottom': '4px'}),
                    html.Div(f"🔢 {len(set([r['plot_number'] for r in table_data]))} unique plot numbers", style={'fontSize': '13px', 'marginBottom': '12px'}),
                    html.Div("💡 Switch to 'Manual DataTable Entry' mode to edit the data or click 'Generate Plots' to proceed.",
                             style={'fontSize': '12px', 'marginBottom': '12px', 'color': '#2563eb', 'fontWeight': '600'})
                ], style={
                    'padding': '12px',
                    'backgroundColor': '#f3f4f6',
                    'borderRadius': '8px',
                    'fontSize': '12px',
                    'color': '#374151',
                    'marginBottom': '12px'
                }),
                # Show actual data in a non-editable table
                dash_table.DataTable(
                    data=table_data,
                    columns=[
                        {'name': 'Project ID', 'id': 'project_id'},
                        {'name': 'Sample/Result ID', 'id': 'sample_result_id'},
                        {'name': 'System Name', 'id': 'system_name'},
                        {'name': 'Label', 'id': 'label'},
                        {'name': 'Plot #', 'id': 'plot_number'},
                        {'name': 'Peak Mode', 'id': 'peak_mode'}
                    ],
                    style_table={'overflowX': 'auto', 'maxHeight': '300px', 'overflowY': 'auto'},
                    style_cell={
                        'textAlign': 'left',
                        'padding': '8px',
                        'fontSize': '12px',
                        'fontFamily': 'system-ui'
                    },
                    style_header={
                        'backgroundColor': '#374151',
                        'color': 'white',
                        'fontWeight': '600',
                        'fontSize': '11px'
                    },
                    style_data_conditional=[
                        {'if': {'row_index': 'odd'}, 'backgroundColor': '#f9fafb'}
                    ]
                )
            ])

            print(f"✅ Excel upload successful: {len(table_data)} rows loaded")
            print(f"   Columns in data: {list(table_data[0].keys()) if table_data else 'None'}")
            print(f"   Updating config-table with {len(table_data)} rows")
            print(f"   id_type: {id_type or 'result_id'}")
            print(f"   First 3 rows: {table_data[:3] if len(table_data) > 0 else 'None'}")
            return table_data, table_data, id_type or 'result_id', success_message, preview

        except Exception as e:
            error_message = html.Div([
                html.Div([
                    html.Span("❌ ", style={'marginRight': '8px'}),
                    f"Error processing file: {str(e)}"
                ], style={
                    'padding': '12px',
                    'backgroundColor': '#fee2e2',
                    'border': '1px solid #dc2626',
                    'borderRadius': '8px',
                    'color': '#991b1b',
                    'fontSize': '13px',
                    'fontWeight': '500'
                })
            ])
            return no_update, no_update, no_update, error_message, no_update
