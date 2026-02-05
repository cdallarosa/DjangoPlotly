"""Components for Samples & Results tab."""
from dash import html, dash_table
import dash_bootstrap_components as dbc


def create_samples_results_view(dn_number: int, samples_data: list, source_materials_data: list):
    """
    Create comprehensive samples & results view for a DN experiment - Single Flat Table.

    Args:
        dn_number: DN experiment number
        samples_data: List of PD sample dictionaries with analytical results
        source_materials_data: List of source material dictionaries with origin info

    Returns:
        html.Div with samples & results display as single flat table
    """
    if not samples_data:
        return html.Div([
            dbc.Alert([
                html.I(className="bi bi-info-circle me-2"),
                f"No samples found for DN{dn_number}."
            ], color="info")
        ])

    # Create flat table data
    table_data = []
    for sample in samples_data:
        # Get first result from each assay type (or empty if no results)
        sec_result = sample.get("sec_results", [{}])[0] if sample.get("sec_results") else {}
        cief_result = sample.get("cief_results", [{}])[0] if sample.get("cief_results") else {}
        cesds_result = sample.get("cesds_results", [{}])[0] if sample.get("cesds_results") else {}

        row = {
            "sample_id": sample.get("sample_id", ""),
            "description": sample.get("description", ""),
            "sample_date": sample.get("sample_date", ""),
            "a280": sample.get("a280", ""),
            "analyst": sample.get("analyst", ""),
            "status": sample.get("status", ""),
            # SEC results
            "sec_monomer": sec_result.get("monomer", ""),
            "sec_hmw": sec_result.get("hmw", ""),
            "sec_lmw": sec_result.get("lmw", ""),
            # cIEF results
            "cief_main": cief_result.get("main_peak", ""),
            # CE-SDS results
            "cesds_purity": cesds_result.get("purity", ""),
            "notes": sample.get("notes", "")
        }
        table_data.append(row)

    # Create DataTable
    table = dash_table.DataTable(
        id="samples-results-table",
        columns=[
            {"name": "Sample ID", "id": "sample_id"},
            {"name": "Description", "id": "description"},
            {"name": "Date", "id": "sample_date"},
            {"name": "A280 (mg/mL)", "id": "a280", "type": "numeric"},
            {"name": "Analyst", "id": "analyst"},
            {"name": "Status", "id": "status"},
            {"name": "SEC Monomer%", "id": "sec_monomer", "type": "numeric"},
            {"name": "SEC HMW%", "id": "sec_hmw", "type": "numeric"},
            {"name": "SEC LMW%", "id": "sec_lmw", "type": "numeric"},
            {"name": "cIEF Main%", "id": "cief_main", "type": "numeric"},
            {"name": "CE-SDS Purity%", "id": "cesds_purity", "type": "numeric"},
            {"name": "Notes", "id": "notes"},
        ],
        data=table_data,
        editable=False,
        filter_action="native",
        sort_action="native",
        style_table={
            "overflowX": "auto",
            "overflowY": "auto",
            "maxHeight": "calc(100vh - 400px)",
        },
        style_cell={
            "textAlign": "left",
            "padding": "10px",
            "fontSize": "12px",
            "fontFamily": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
            "border": "1px solid #e9ecef",
            "minWidth": "80px",
            "maxWidth": "150px",
            "whiteSpace": "normal"
        },
        style_header={
            "backgroundColor": "#0d6efd",
            "fontWeight": "600",
            "color": "#ffffff",
            "textAlign": "center",
            "fontSize": "11px",
            "textTransform": "uppercase",
            "letterSpacing": "0.5px",
            "padding": "10px",
            "borderBottom": "2px solid #0a58ca",
            "position": "sticky",
            "top": 0,
            "zIndex": 1,
        },
        style_data_conditional=[
            # Sample ID column - bold blue
            {
                "if": {"column_id": "sample_id"},
                "fontWeight": "600",
                "color": "#0d6efd",
            },
            # Status badges
            {
                "if": {"filter_query": '{status} = "complete"', "column_id": "status"},
                "backgroundColor": "#d1e7dd",
                "color": "#0f5132",
                "fontWeight": "600",
            },
            {
                "if": {"filter_query": '{status} = "in_progress"', "column_id": "status"},
                "backgroundColor": "#fff3cd",
                "color": "#856404",
                "fontWeight": "600",
            },
        ],
        export_format="xlsx",
        export_headers="display",
    )

    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H6([
                    html.I(className="bi bi-flask me-2"),
                    f"Samples & Results for DN{dn_number}"
                ], className="mb-0")
            ], width="auto"),
            dbc.Col([
                html.Small(f"{len(table_data)} sample(s)", className="text-muted")
            ], className="text-end"),
        ], className="mb-3"),
        table
    ])


def create_source_material_display(source_materials: list):
    """
    Display source material origin information.

    Args:
        source_materials: List of source material dictionaries

    Returns:
        html.Div with source material info
    """
    if not source_materials:
        return html.Div("No source material data available.", className="text-muted")

    rows = []
    for sm in source_materials:
        # Header for this SM
        sm_header = html.Div([
            html.H6(f"SM{sm['sm_id']}: {sm['name']}", className="text-primary mb-2")
        ])

        # Properties table
        props = dbc.Row([
            dbc.Col([
                html.Small("Project:", className="text-muted"),
                html.P(sm.get("project_id", "N/A"), className="mb-0")
            ], md=3),
            dbc.Col([
                html.Small("Volume:", className="text-muted"),
                html.P(f"{sm.get('volume', 'N/A')} mL", className="mb-0")
            ], md=2),
            dbc.Col([
                html.Small("Concentration:", className="text-muted"),
                html.P(f"{sm.get('concentration', 'N/A')} mg/mL", className="mb-0")
            ], md=2),
            dbc.Col([
                html.Small("pH:", className="text-muted"),
                html.P(sm.get("pH", "N/A"), className="mb-0")
            ], md=2),
            dbc.Col([
                html.Small("Conductivity:", className="text-muted"),
                html.P(f"{sm.get('conductivity', 'N/A')} mS/cm", className="mb-0")
            ], md=3),
        ], className="mb-3")

        # Input samples
        input_samples = sm.get("input_samples", [])
        if input_samples:
            samples_badges = html.Div([
                html.Small("Input Samples:", className="text-muted d-block mb-2"),
                html.Div([
                    dbc.Badge(
                        sample["sample_id"],
                        color="secondary" if sample["sample_type"] == "PD" else "info",
                        className="me-2 mb-1",
                        style={"fontSize": "11px"}
                    )
                    for sample in input_samples
                ])
            ])
        else:
            samples_badges = html.Div()

        rows.append(html.Div([
            sm_header,
            props,
            samples_badges,
            html.Hr() if sm != source_materials[-1] else html.Div()
        ]))

    return html.Div(rows)


def create_samples_table_display(samples: list):
    """
    Display PD samples with their analytical results.

    Args:
        samples: List of sample dictionaries with results

    Returns:
        html.Div with samples table
    """
    if not samples:
        return html.Div("No output samples found.", className="text-muted")

    # Group results by sample
    sample_rows = []

    for sample in samples:
        # Sample header row
        sample_header = html.Tr([
            html.Td([
                html.Strong(sample["sample_id"]),
                html.Br(),
                html.Small(sample.get("description", ""), className="text-muted")
            ], colSpan=6, style={"backgroundColor": "#f8f9fa", "borderLeft": "4px solid #0d6efd"})
        ])

        # Sample metadata row
        metadata_row = html.Tr([
            html.Td([
                html.Small("Date:", className="text-muted d-block"),
                html.Span(sample.get("sample_date", "N/A"))
            ]),
            html.Td([
                html.Small("A280:", className="text-muted d-block"),
                html.Span(f"{sample.get('a280', 'N/A')} mg/mL")
            ]),
            html.Td([
                html.Small("Analyst:", className="text-muted d-block"),
                html.Span(sample.get("analyst", "N/A"))
            ]),
            html.Td([
                html.Small("Status:", className="text-muted d-block"),
                dbc.Badge(sample.get("status", "N/A"), color="info", className="text-capitalize")
            ]),
            html.Td([
                html.Small("Notes:", className="text-muted d-block"),
                html.Span(sample.get("notes", "")[:50] + "..." if len(sample.get("notes", "")) > 50 else sample.get("notes", ""))
            ], colSpan=2)
        ])

        # Analytical results header
        results_header = html.Tr([
            html.Td(
                html.Strong("Analytical Results"),
                colSpan=6,
                style={"backgroundColor": "#e9ecef", "fontSize": "12px", "padding": "8px"}
            )
        ])

        # Results rows
        result_rows = []

        # SEC Results
        sec_results = sample.get("sec_results", [])
        if sec_results:
            for sec in sec_results:
                result_rows.append(html.Tr([
                    html.Td("SEC", style={"fontWeight": "500"}),
                    html.Td(f"Monomer: {sec.get('monomer', 'N/A')}%"),
                    html.Td(f"HMW: {sec.get('hmw', 'N/A')}%"),
                    html.Td(f"LMW: {sec.get('lmw', 'N/A')}%"),
                    html.Td(sec.get("method", "N/A"), colSpan=2)
                ]))

        # cIEF Results
        cief_results = sample.get("cief_results", [])
        if cief_results:
            for cief in cief_results:
                result_rows.append(html.Tr([
                    html.Td("cIEF", style={"fontWeight": "500"}),
                    html.Td(f"Main: {cief.get('main_peak', 'N/A')}%"),
                    html.Td(f"pI: {cief.get('pi', 'N/A')}"),
                    html.Td(cief.get("method", "N/A"), colSpan=3)
                ]))

        # CE-SDS Results
        cesds_results = sample.get("cesds_results", [])
        if cesds_results:
            for cesds in cesds_results:
                result_rows.append(html.Tr([
                    html.Td("CE-SDS", style={"fontWeight": "500"}),
                    html.Td(f"Purity: {cesds.get('purity', 'N/A')}%"),
                    html.Td(cesds.get("method", "N/A"), colSpan=4)
                ]))

        if not result_rows:
            result_rows.append(html.Tr([
                html.Td(
                    html.Span("No analytical results available", className="text-muted fst-italic"),
                    colSpan=6
                )
            ]))

        sample_rows.extend([sample_header, metadata_row, results_header] + result_rows)

    # Create table
    table = dbc.Table(
        html.Tbody(sample_rows),
        bordered=True,
        hover=True,
        responsive=True,
        size="sm",
        className="mb-0",
        style={"fontSize": "13px"}
    )

    return html.Div(table, style={"maxHeight": "500px", "overflowY": "auto"})
