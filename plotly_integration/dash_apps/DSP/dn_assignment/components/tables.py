"""Reusable table components for DN Assignment app."""
from dash import dash_table, html
import dash_bootstrap_components as dbc

# Table styling constants
TABLE_STYLE_CELL = {
    "textAlign": "left",
    "padding": "2px 4px",
    "fontSize": "11px",
    "border": "1px solid #ddd",
    "borderRight": "1px solid #ddd",
    "minWidth": "100px",
    "width": "100px",
    "maxWidth": "200px",
    "overflow": "hidden",
    "textOverflow": "ellipsis",
}

TABLE_STYLE_HEADER = {
    "backgroundColor": "#0056b3",
    "fontWeight": "bold",
    "color": "white",
    "textAlign": "center",
    "fontSize": "11px",
    "padding": "2px 4px"
}

# Column definitions
COLUMN_ORDER = [
    ("dn", "DN"),
    ("link", "Chromatogram"),
    ("project_id", "Project ID"),
    ("unit_operation", "Unit Op"),
    ("input_pd", "Input PD#"),
    ("output_pd", "Output PD#"),
    ("scouting_details", "Scouting Details"),
    ("notes", "Notes"),
    ("created_by", "Created By"),
    ("assigned_to", "Assigned To"),
    ("status", "Status"),
    ("date_created", "Date Created"),
    ("date_updated", "Date Updated")
]

UNIT_OPS = [
    "ProA", "AEX", "CEX", "CHT", "VI",
    "UFDF", "DF"
]


def create_dn_view_table(table_id: str = "dn-table"):
    """Create the main DN view table with modern styling."""
    return dash_table.DataTable(
        id=table_id,
        columns=[
            {
                "name": label,
                "id": key,
                "presentation": "markdown" if key == "link" else None,
                "type": "numeric" if key == "dn" else "text",
                "editable": False  # Inline editing disabled, use modal instead
            } for key, label in COLUMN_ORDER
        ],
        data=[],
        editable=False,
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
            # Completed rows - green highlight
            {
                "if": {"filter_query": '{status} = "Completed"'},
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
                    "filter_query": '{status} = "Completed"',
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
                    "filter_query": '{status} = "Pending"',
                    "column_id": "status"
                },
                "backgroundColor": "#ffc107",
                "color": "#000000",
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
            # DN column styling
            {
                "if": {"column_id": "dn"},
                "fontWeight": "600",
                "color": "#0d6efd",
            },
        ],
        filter_action="native",
        sort_action="native",
        markdown_options={"link_target": "_blank"},
        css=[
            {
                "selector": "table",
                "rule": "table-layout: auto !important; width: 100% !important;"
            },
            {
                "selector": ".dash-spreadsheet-container .dash-spreadsheet-inner table",
                "rule": "border-collapse: separate !important; border-spacing: 0 4px !important;"
            },
            {
                "selector": ".dash-table-container .row",
                "rule": "transition: all 0.2s ease !important;"
            }
        ]
    )


def create_dn_bulk_table(table_id: str = "dn-bulk-table"):
    """Create the bulk DN creation table."""
    return dash_table.DataTable(
        id=table_id,
        columns=[
            {"name": label, "id": key, "editable": True, "presentation": "dropdown"}
            if key in ("created_by", "assigned_to")
            else {"name": label, "id": key, "editable": True}
            for key, label in COLUMN_ORDER
            if key not in ("dn", "date_created", "date_updated", "id", "source_material_status", "link")
        ],
        data=[{col: "" for col in [
            "dn",
            "project_id",
            "study_name",
            "assigned_to",
            "created_by",
            "scouting_details",
            "unit_operation",
            "notes",
            "status"
        ]}],
        editable=True,
        row_deletable=True,
        style_cell=TABLE_STYLE_CELL,
        style_header=TABLE_STYLE_HEADER,
        style_table={"overflowX": "auto"},
        dropdown={
            "created_by": {"options": []},
            "assigned_to": {"options": []}
        }
    )


def create_dn_edit_table(table_id: str = "edit-dn-table"):
    """Create the single DN edit table."""
    return dash_table.DataTable(
        id=table_id,
        columns=[
            {"name": label, "id": key, "editable": True, "presentation": "dropdown"}
            if key in ("created_by", "assigned_to")
            else {"name": label, "id": key, "editable": True}
            for key, label in COLUMN_ORDER
            if key not in ("date_created", "date_updated", "id", "source_material_status", "link")
        ],
        data=[],
        editable=True,
        style_cell=TABLE_STYLE_CELL,
        style_header=TABLE_STYLE_HEADER,
        style_table={"overflowX": "auto"},
        dropdown={
            "created_by": {"options": []},
            "assigned_to": {"options": []}
        }
    )


def create_pd_sample_table(table_id: str = "view-pd-table"):
    """Create the PD sample view/edit table."""
    return dash_table.DataTable(
        id=table_id,
        columns=[
            {"name": "PD#", "id": "sample_id", "editable": False},
            {"name": "Project ID", "id": "project_id", "editable": True},
            {"name": "Linked DN", "id": "dn", "editable": True, "type": "numeric"},
            {"name": "Description", "id": "description", "editable": True},
            {"name": "Sample Date (YYYY-MM-DD)", "id": "sample_date", "editable": True},
            {"name": "A280 (mg/mL)", "id": "a280", "editable": True, "type": "numeric"},
            {"name": "Analyst", "id": "analyst", "editable": True},
            {"name": "Notes", "id": "notes", "editable": True},
        ],
        data=[],
        editable=True,
        style_cell=TABLE_STYLE_CELL,
        style_header=TABLE_STYLE_HEADER,
        style_table={"overflowX": "auto", "overflowY": "auto", "maxHeight": "calc(100vh - 400px)"},
        filter_action="native",
        sort_action="native",
    )


def create_pd_bulk_table(table_id: str = "pd-bulk-table"):
    """Create the bulk PD sample creation table."""
    from datetime import datetime

    return dash_table.DataTable(
        id=table_id,
        columns=[
            {"name": "Project ID", "id": "project_id", "editable": True},
            {"name": "Linked DN", "id": "dn", "editable": True},
            {"name": "Description", "id": "description", "editable": True},
            {"name": "Sample Date (YYYY-MM-DD)", "id": "sample_date", "editable": True},
            {"name": "A280", "id": "a280", "editable": True},
            {"name": "Analyst", "id": "analyst", "editable": True},
            {"name": "Notes", "id": "notes", "editable": True},
        ],
        data=[{
            "sample_id": "",
            "sample_date": datetime.now().strftime("%Y-%m-%d"),
            "description": "",
            "a280": "",
            "notes": "",
            "dn": "",
            "project_id": "",
            "analyst": ""
        }],
        editable=True,
        row_deletable=True,
        style_cell=TABLE_STYLE_CELL,
        style_header=TABLE_STYLE_HEADER,
        style_table={"overflowX": "auto"}
    )


def create_sample_info_existing_table(table_id: str = "existing-sample-table"):
    """Create the existing samples table for Sample Info tab."""
    return dash_table.DataTable(
        id=table_id,
        columns=[
            {"name": "Sample ID", "id": "sample_id", "editable": False},
            {"name": "Sample Date (YYYY-MM-DD)", "id": "sample_date", "editable": True, "type": "datetime"},
            {"name": "Description", "id": "description", "editable": True},
            {"name": "A280", "id": "a280_result", "editable": True, "type": "numeric"},
            {"name": "Notes", "id": "notes", "editable": True}
        ],
        data=[],
        editable=True,
        style_cell=TABLE_STYLE_CELL,
        style_header=TABLE_STYLE_HEADER,
        style_table={"overflowX": "auto"}
    )


def create_sample_info_new_table(table_id: str = "new-sample-table"):
    """Create the new samples table for Sample Info tab."""
    return dash_table.DataTable(
        id=table_id,
        columns=[
            {"name": "Sample ID", "id": "sample_id", "editable": False},
            {"name": "Sample Date (YYYY-MM-DD)", "id": "sample_date", "editable": True, "type": "datetime"},
            {"name": "Description", "id": "description", "editable": True},
            {"name": "A280", "id": "a280_result", "editable": True, "type": "numeric"},
            {"name": "Notes", "id": "notes", "editable": True}
        ],
        data=[],
        editable=True,
        row_deletable=True,
        style_cell=TABLE_STYLE_CELL,
        style_header=TABLE_STYLE_HEADER,
        style_table={"overflowX": "auto"}
    )


def create_mass_balance_summary(dn_data: list):
    """
    Create mass balance summary table showing key metrics for all DNs.

    Args:
        dn_data: List of DN dictionaries from get_all_dn_assignments()

    Returns:
        html.Div with mass balance table and summary statistics
    """
    if not dn_data:
        return html.Div(
            "No DN experiments available.",
            className="text-center text-muted py-3"
        )

    # Calculate metrics for all DNs
    table_data = []
    total_input_protein = 0
    total_output_protein = 0
    dns_with_complete_data = 0

    for dn in dn_data:
        in_vol = dn.get("input_volume") or 0
        in_conc = dn.get("input_concentration") or 0
        out_vol = dn.get("output_volume") or 0
        out_conc = dn.get("output_concentration") or 0

        input_amount = in_vol * in_conc if (in_vol and in_conc) else 0
        output_amount = out_vol * out_conc if (out_vol and out_conc) else 0
        yield_pct = (output_amount / input_amount * 100) if input_amount > 0 else 0

        if input_amount > 0 and output_amount > 0:
            total_input_protein += input_amount
            total_output_protein += output_amount
            dns_with_complete_data += 1

        table_data.append({
            "dn": dn["dn"],
            "project_id": dn.get("project_id", ""),
            "unit_operation": dn.get("unit_operation", ""),
            "input_volume": in_vol,
            "input_concentration": in_conc,
            "output_volume": out_vol,
            "output_concentration": out_conc,
            "input_amount": round(input_amount, 2),
            "output_amount": round(output_amount, 2),
            "yield_pct": round(yield_pct, 1),
            "date_created": dn.get("date_created", ""),
        })

    # Editable DataTable
    table = dash_table.DataTable(
        id="mass-balance-table",
        columns=[
            {"name": "DN", "id": "dn", "editable": False, "type": "numeric"},
            {"name": "Project", "id": "project_id", "editable": False},
            {"name": "Unit Op", "id": "unit_operation", "editable": False},
            {"name": "Input Vol (mL)", "id": "input_volume", "editable": True, "type": "numeric"},
            {"name": "Input Conc (mg/mL)", "id": "input_concentration", "editable": True, "type": "numeric"},
            {"name": "Output Vol (mL)", "id": "output_volume", "editable": True, "type": "numeric"},
            {"name": "Output Conc (mg/mL)", "id": "output_concentration", "editable": True, "type": "numeric"},
            {"name": "Input Amount (mg)", "id": "input_amount", "editable": False, "type": "numeric"},
            {"name": "Output Amount (mg)", "id": "output_amount", "editable": False, "type": "numeric"},
            {"name": "Yield (%)", "id": "yield_pct", "editable": False, "type": "numeric"},
        ],
        data=table_data,
        editable=True,
        filter_action="native",
        sort_action="native",
        style_table={
            "overflowX": "auto",
            "overflowY": "auto",
            "maxHeight": "calc(100vh - 350px)",
        },
        style_cell={
            "textAlign": "left",
            "padding": "12px",
            "fontSize": "13px",
            "fontFamily": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
            "border": "1px solid #e9ecef",
            "minWidth": "100px",
            "maxWidth": "200px",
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
            # Shade calculated fields (read-only) with light blue-gray background
            {
                "if": {"column_id": "input_amount"},
                "backgroundColor": "#e8f4f8",
                "fontStyle": "italic",
            },
            {
                "if": {"column_id": "output_amount"},
                "backgroundColor": "#e8f4f8",
                "fontStyle": "italic",
            },
            # Highlight rows with complete data
            {
                "if": {
                    "filter_query": "{input_protein} > 0 && {output_protein} > 0"
                },
                "backgroundColor": "#f8f9fa",
            },
            # Color code yield (overrides the base calculated field shading for yield_pct)
            {
                "if": {
                    "filter_query": "{yield_pct} >= 80",
                    "column_id": "yield_pct"
                },
                "backgroundColor": "#d1e7dd",
                "color": "#0f5132",
                "fontWeight": "600",
                "fontStyle": "italic",
            },
            {
                "if": {
                    "filter_query": "{yield_pct} >= 60 && {yield_pct} < 80",
                    "column_id": "yield_pct"
                },
                "backgroundColor": "#fff3cd",
                "color": "#856404",
                "fontWeight": "600",
                "fontStyle": "italic",
            },
            {
                "if": {
                    "filter_query": "{yield_pct} < 60 && {yield_pct} > 0",
                    "column_id": "yield_pct"
                },
                "backgroundColor": "#f8d7da",
                "color": "#842029",
                "fontWeight": "600",
                "fontStyle": "italic",
            },
            # Base shading for yield_pct when no value or zero
            {
                "if": {"column_id": "yield_pct"},
                "backgroundColor": "#e8f4f8",
                "fontStyle": "italic",
            },
        ],
    )

    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H6("Mass Balance for All Experiments", className="mb-0")
            ], width="auto"),
            dbc.Col([
                html.Span(id="mass-balance-save-status", className="text-success", style={"fontSize": "12px"})
            ], className="text-end"),
        ], className="mb-3"),
        table
    ])


def create_dn_table_with_buttons(dn_data: list):
    """
    Create DN table with View buttons (USP-style).

    Args:
        dn_data: List of DN dictionaries from get_all_dn_assignments()

    Returns:
        dbc.Table component with View buttons
    """
    if not dn_data:
        return html.Div(
            "No DN experiments found. Click 'Create New DN' to get started!",
            className="text-center text-muted py-5"
        )

    # Table header
    header = html.Thead(html.Tr([
        html.Th("Actions", style={"width": "100px"}),
        html.Th("DN"),
        html.Th("Chromatogram"),
        html.Th("Project ID"),
        html.Th("Unit Op"),
        html.Th("Input PD#"),
        html.Th("Output PD#"),
        html.Th("Scouting Details"),
        html.Th("Notes"),
        html.Th("Created By"),
        html.Th("Assigned To"),
        html.Th("Status"),
        html.Th("Date Created"),
        html.Th("Date Updated")
    ]))

    # Table rows
    rows = []
    for dn in dn_data:
        # Status badge
        status = dn.get("status", "")
        if status == "Completed":
            status_badge = dbc.Badge(status, color="success", className="me-1")
        elif status == "In Progress":
            status_badge = dbc.Badge(status, color="primary", className="me-1")
        elif status == "Pending":
            status_badge = dbc.Badge(status, color="warning", className="me-1", text_color="dark")
        else:
            status_badge = dbc.Badge(status, color="secondary", className="me-1")

        row = html.Tr([
            html.Td([
                dbc.Button(
                    [html.I(className="bi bi-eye-fill me-1"), "View"],
                    id={'type': 'view-dn-btn', 'index': dn['dn']},
                    color="primary",
                    size="sm",
                    outline=False,
                    title=f"View DN{dn['dn']} Details"
                )
            ]),
            html.Td(f"DN{dn['dn']}", style={"fontWeight": "600", "color": "#0d6efd"}),
            html.Td(html.A(
                "📊 View",
                href=dn.get("link", "").split("](")[1].rstrip(")") if "](" in dn.get("link", "") else "#",
                target="_blank",
                className="text-decoration-none"
            ) if dn.get("link") else ""),
            html.Td(dn.get("project_id", "")),
            html.Td(dn.get("unit_operation", "")),
            html.Td(dn.get("input_pd", ""), style={"color": "#198754", "fontWeight": "500"}),
            html.Td(dn.get("output_pd", ""), style={"color": "#0d6efd", "fontWeight": "500"}),
            html.Td((dn.get("scouting_details") or "")[:50] + "..." if len(dn.get("scouting_details") or "") > 50 else (dn.get("scouting_details") or "")),
            html.Td((dn.get("notes") or "")[:50] + "..." if len(dn.get("notes") or "") > 50 else (dn.get("notes") or "")),
            html.Td(dn.get("created_by", "")),
            html.Td(dn.get("assigned_to", "")),
            html.Td(status_badge),
            html.Td(dn.get("date_created", "")),
            html.Td(dn.get("date_updated", ""))
        ], style={
            "backgroundColor": "#d1e7dd" if status == "Completed" else "#ffffff"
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
