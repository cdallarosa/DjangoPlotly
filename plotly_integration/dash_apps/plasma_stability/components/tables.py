"""
Table components for UPFB Purification Tracking Dashboard.
"""

from dash import dash_table


def create_upfb_table():
    """
    Create the UPFB purification data table.

    This table displays all UPFB records with their associated:
    - Protein A (ProA) purification step DN# and date
    - PSEC purification step DN# and date
    - Output PD# with concentration and SEC metrics

    Returns:
        dash_table.DataTable component
    """
    return dash_table.DataTable(
        id='upfb-purification-table',
        columns=[
            {
                "name": "UPFB",
                "id": "upfb",
                "type": "text",
            },
            {
                "name": "Project ID",
                "id": "project_id",
                "type": "text",
            },
            {
                "name": "Fed Batch Volume (mL)",
                "id": "fed_batch_volume",
                "type": "numeric",
                "format": {"specifier": ",.1f"},
            },
            {
                "name": "Protein A Step",
                "id": "protein_a_step",
                "type": "text",
            },
            {
                "name": "PSEC Step",
                "id": "psec_step",
                "type": "text",
            },
            {
                "name": "PD#",
                "id": "pd_number",
                "type": "text",
            },
            {
                "name": "Volume (mL)",
                "id": "volume",
                "type": "numeric",
                "format": {"specifier": ",.1f"},
            },
            {
                "name": "Concentration (mg/mL)",
                "id": "concentration",
                "type": "numeric",
                "format": {"specifier": ",.2f"},
            },
            {
                "name": "%HMW",
                "id": "hmw",
                "type": "numeric",
                "format": {"specifier": ",.2f"},
            },
            {
                "name": "%MP",
                "id": "mp",
                "type": "numeric",
                "format": {"specifier": ",.2f"},
            },
            {
                "name": "%LMW",
                "id": "lmw",
                "type": "numeric",
                "format": {"specifier": ",.2f"},
            },
        ],
        data=[],  # Data will be populated by callback
        editable=False,
        row_selectable="single",
        selected_rows=[],
        style_table={
            "overflowX": "auto",
            "overflowY": "auto",
            "maxHeight": "calc(100vh - 320px)",
            "borderRadius": "8px",
            "boxShadow": "0 2px 4px rgba(0,0,0,0.1)",
        },
        style_cell={
            "textAlign": "left",
            "padding": "12px 16px",
            "fontSize": "13px",
            "fontFamily": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif",
            "border": "1px solid #e9ecef",
            "minWidth": "120px",
            "maxWidth": "250px",
            "overflow": "hidden",
            "textOverflow": "ellipsis",
        },
        style_header={
            "backgroundColor": "#0d6efd",
            "fontWeight": "600",
            "color": "#ffffff",
            "textAlign": "left",
            "fontSize": "12px",
            "textTransform": "uppercase",
            "letterSpacing": "0.5px",
            "padding": "12px 16px",
            "border": "1px solid #0d6efd",
        },
        style_data={
            "backgroundColor": "#ffffff",
            "color": "#212529",
        },
        style_data_conditional=[
            # Zebra striping for better readability
            {
                "if": {"row_index": "odd"},
                "backgroundColor": "#f8f9fa",
            },
            # Highlight rows on hover
            {
                "if": {"state": "active"},
                "backgroundColor": "#e7f1ff",
                "border": "1px solid #0d6efd",
            },
            # Highlight selected row
            {
                "if": {"state": "selected"},
                "backgroundColor": "#cfe2ff",
                "border": "2px solid #0d6efd",
            },
            # Highlight missing data
            {
                "if": {
                    "filter_query": "{protein_a_step} = ''",
                    "column_id": "protein_a_step"
                },
                "backgroundColor": "#fff3cd",
                "color": "#856404",
            },
            {
                "if": {
                    "filter_query": "{psec_step} = ''",
                    "column_id": "psec_step"
                },
                "backgroundColor": "#fff3cd",
                "color": "#856404",
            },
            {
                "if": {
                    "filter_query": "{pd_number} = ''",
                    "column_id": "pd_number"
                },
                "backgroundColor": "#f8d7da",
                "color": "#721c24",
            },
        ],
        # Enable pagination
        page_action="native",
        page_current=0,
        page_size=25,
        # Enable filtering
        filter_action="native",
        # Enable sorting
        sort_action="native",
        sort_mode="multi",
        # Tooltip configuration
        tooltip_delay=0,
        tooltip_duration=None,
        # CSS classes
        css=[{
            "selector": ".dash-spreadsheet",
            "rule": "font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;"
        }],
    )


def get_table_style_conditional():
    """
    Get conditional styling rules for the UPFB table.

    Returns:
        List of conditional styling dictionaries
    """
    return [
        # Zebra striping
        {
            "if": {"row_index": "odd"},
            "backgroundColor": "#f8f9fa",
        },
        # Hover effect
        {
            "if": {"state": "active"},
            "backgroundColor": "#e7f1ff",
            "border": "1px solid #0d6efd",
        },
        # Selected row
        {
            "if": {"state": "selected"},
            "backgroundColor": "#cfe2ff",
            "border": "2px solid #0d6efd",
        },
        # Missing Protein A data
        {
            "if": {
                "filter_query": "{protein_a_step} = ''",
                "column_id": "protein_a_step"
            },
            "backgroundColor": "#fff3cd",
            "color": "#856404",
        },
        # Missing PSEC data
        {
            "if": {
                "filter_query": "{psec_step} = ''",
                "column_id": "psec_step"
            },
            "backgroundColor": "#fff3cd",
            "color": "#856404",
        },
        # Missing PD# data (more critical)
        {
            "if": {
                "filter_query": "{pd_number} = ''",
                "column_id": "pd_number"
            },
            "backgroundColor": "#f8d7da",
            "color": "#721c24",
        },
    ]
