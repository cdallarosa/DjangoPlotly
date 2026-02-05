"""Table components for PD Samples Management app."""
from dash import dash_table, html
import dash_bootstrap_components as dbc

# PD Samples table column order
PD_COLUMN_ORDER = [
    ("sample_id", "PD#"),
    ("project_id", "Project ID"),
    ("dn", "Linked DN"),
    ("description", "Description"),
    ("sample_date", "Sample Date"),
    ("a280", "A280 (mg/mL)"),
    ("analyst", "Analyst"),
    ("status", "Status"),
    ("notes", "Notes"),
]


def create_pd_samples_table(table_id: str = "pd-samples-table"):
    """Create the main PD samples table with modern styling and inline editing."""
    # Define which columns are editable
    editable_columns = {"project_id", "description", "analyst", "notes", "status"}

    return dash_table.DataTable(
        id=table_id,
        columns=[
            {
                "name": label,
                "id": key,
                "editable": key in editable_columns,
                "presentation": "dropdown" if key == "status" else "input"
            } for key, label in PD_COLUMN_ORDER
        ],
        data=[],
        editable=True,  # Enable inline editing
        dropdown={
            "status": {
                "options": [
                    {"label": "In Progress", "value": "In Progress"},
                    {"label": "Complete", "value": "Complete"},
                    {"label": "Review", "value": "Review"},
                ]
            }
        },
        row_selectable="single",
        style_table={
            "overflowX": "auto",
            "overflowY": "auto",
            "maxHeight": "calc(100vh - 320px)",
        },
        style_cell={
            "textAlign": "left",
            "padding": "12px",
            "fontSize": "13px",
            "fontFamily": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
            "border": "1px solid #e9ecef",
            "borderBottom": "1px solid #e9ecef",
        },
        style_header={
            "backgroundColor": "#0d6efd",
            "fontWeight": "600",
            "color": "#ffffff",
            "textAlign": "left",
            "fontSize": "12px",
            "textTransform": "uppercase",
            "letterSpacing": "0.5px",
            "padding": "12px",
            "borderBottom": "2px solid #0a58ca",
            "position": "sticky",
            "top": 0,
            "zIndex": 1,
        },
        style_data={
            "backgroundColor": "#ffffff",
            "color": "#212529",
        },
        style_data_conditional=[
            # Completed samples - green highlight
            {
                "if": {"filter_query": '{status} = "Complete"'},
                "backgroundColor": "#d1e7dd",
                "color": "#0f5132",
            },
            # Hover effect
            {
                "if": {"state": "active"},
                "backgroundColor": "rgba(13, 110, 253, 0.1)",
                "border": "1px solid #0d6efd !important",
                "cursor": "pointer",
            },
            # Selected row
            {
                "if": {"state": "selected"},
                "backgroundColor": "#e7f1ff",
                "border": "1px solid #0d6efd",
            },
            # Status column badges
            {
                "if": {
                    "filter_query": '{status} = "Complete"',
                    "column_id": "status"
                },
                "backgroundColor": "#198754",
                "color": "#ffffff",
                "fontWeight": "600",
                "borderRadius": "4px",
                "padding": "4px 12px",
                "textAlign": "center",
            },
            {
                "if": {
                    "filter_query": '{status} = "In Progress"',
                    "column_id": "status"
                },
                "backgroundColor": "#0d6efd",
                "color": "#ffffff",
                "fontWeight": "600",
                "borderRadius": "4px",
                "padding": "4px 12px",
                "textAlign": "center",
            },
            {
                "if": {
                    "filter_query": '{status} = "Review"',
                    "column_id": "status"
                },
                "backgroundColor": "#ffc107",
                "color": "#000000",
                "fontWeight": "600",
                "borderRadius": "4px",
                "padding": "4px 12px",
                "textAlign": "center",
            },
            # PD# column styling
            {
                "if": {"column_id": "sample_id"},
                "fontWeight": "600",
                "color": "#0d6efd",
            },
            # DN column styling
            {
                "if": {"column_id": "dn"},
                "fontWeight": "500",
                "color": "#6c757d",
            },
        ],
        filter_action="native",
        sort_action="native",
    )


def create_pd_samples_table_with_buttons(pd_data: list):
    """
    Create PD samples table with View buttons (similar to DN assignment table).

    Args:
        pd_data: List of PD sample dictionaries from get_all_pd_samples()

    Returns:
        html.Div component with table and View buttons
    """
    if not pd_data:
        return html.Div(
            "No PD samples found. Click 'Add PD Samples' to get started!",
            className="text-center text-muted py-5"
        )

    # Table header
    header = html.Thead(html.Tr([
        html.Th("Actions", style={"width": "100px"}),
        html.Th("PD#"),
        html.Th("Project ID"),
        html.Th("Linked DN"),
        html.Th("Description"),
        html.Th("Sample Date"),
        html.Th("A280 (mg/mL)"),
        html.Th("Analyst"),
        html.Th("Status"),
        html.Th("Notes")
    ]))

    # Table rows
    rows = []
    for sample in pd_data:
        # Status badge
        status = sample.get("status", "In Progress")
        if status == "Complete":
            status_badge = dbc.Badge(status, color="success", className="me-1")
        elif status == "In Progress":
            status_badge = dbc.Badge(status, color="primary", className="me-1")
        elif status == "Review":
            status_badge = dbc.Badge(status, color="warning", className="me-1", text_color="dark")
        else:
            status_badge = dbc.Badge(status, color="secondary", className="me-1")

        row = html.Tr([
            html.Td([
                dbc.Button(
                    [html.I(className="bi bi-eye-fill me-1"), "View"],
                    id={'type': 'view-pd-btn', 'index': sample['sample_id']},
                    color="primary",
                    size="sm",
                    outline=False,
                    title=f"View {sample['sample_id']} Details"
                )
            ]),
            html.Td(sample.get("sample_id", ""), style={"fontWeight": "600", "color": "#0d6efd"}),
            html.Td(sample.get("project_id", "")),
            html.Td(sample.get("dn", ""), style={"color": "#198754", "fontWeight": "500"}),
            html.Td((sample.get("description") or "")[:50] + "..." if len(sample.get("description") or "") > 50 else (sample.get("description") or "")),
            html.Td(sample.get("sample_date", "")),
            html.Td(sample.get("a280", "")),
            html.Td(sample.get("analyst", "")),
            html.Td(status_badge),
            html.Td((sample.get("notes") or "")[:50] + "..." if len(sample.get("notes") or "") > 50 else (sample.get("notes") or ""))
        ], style={
            "backgroundColor": "#d1e7dd" if status == "Complete" else "#ffffff"
        })
        rows.append(row)

    body = html.Tbody(rows)

    return html.Div([
        dbc.Table(
            [header, body],
            bordered=True,
            hover=True,
            responsive=True,
            striped=True,
            className="mb-0",
            style={
                "fontSize": "13px",
                "fontFamily": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
            }
        )
    ], style={
        "maxHeight": "calc(100vh - 320px)",
        "overflowY": "auto",
        "overflowX": "auto"
    })
