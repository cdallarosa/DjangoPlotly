"""
Layout for UPFB Purification Tracking Dashboard.
"""

from dash import html, dcc
import dash_bootstrap_components as dbc

from ..components.tables import create_upfb_table


def create_layout():
    """
    Create the main layout for the UPFB Purification Tracking Dashboard.

    Returns:
        Dash HTML layout component
    """
    return dbc.Container(
        [
            # Store for data
            dcc.Store(id='upfb-data-store'),

            # Page Header
            dbc.Row(
                [
                    dbc.Col(
                        [
                            html.H2(
                                "UPFB Purification Tracking",
                                className="mb-2",
                                style={
                                    "fontWeight": "600",
                                    "color": "#212529",
                                }
                            ),
                            html.P(
                                "Track UPFB purification steps, DN assignments, and output PD samples with SEC metrics",
                                className="text-muted mb-0",
                                style={"fontSize": "14px"}
                            ),
                        ],
                        width=8,
                    ),
                    dbc.Col(
                        [
                            dbc.Button(
                                [
                                    html.I(className="bi bi-arrow-clockwise me-2"),
                                    "Refresh Data"
                                ],
                                id="refresh-upfb-data-btn",
                                color="primary",
                                size="md",
                                className="float-end",
                                style={"fontWeight": "500"}
                            ),
                        ],
                        width=4,
                        className="d-flex align-items-center justify-content-end",
                    ),
                ],
                className="mb-4 pb-3 border-bottom",
            ),

            # Info Cards Row
            dbc.Row(
                [
                    dbc.Col(
                        dbc.Card(
                            dbc.CardBody(
                                [
                                    html.Div(
                                        [
                                            html.I(
                                                className="bi bi-flask-fill",
                                                style={
                                                    "fontSize": "24px",
                                                    "color": "#0d6efd",
                                                }
                                            ),
                                        ],
                                        className="mb-2",
                                    ),
                                    html.H4(
                                        id="total-upfbs-count",
                                        children="0",
                                        className="mb-0",
                                        style={"fontWeight": "700", "color": "#212529"}
                                    ),
                                    html.P(
                                        "Total UPFBs",
                                        className="text-muted mb-0",
                                        style={"fontSize": "13px"}
                                    ),
                                ]
                            ),
                            className="shadow-sm",
                        ),
                        width=3,
                    ),
                    dbc.Col(
                        dbc.Card(
                            dbc.CardBody(
                                [
                                    html.Div(
                                        [
                                            html.I(
                                                className="bi bi-diagram-3-fill",
                                                style={
                                                    "fontSize": "24px",
                                                    "color": "#198754",
                                                }
                                            ),
                                        ],
                                        className="mb-2",
                                    ),
                                    html.H4(
                                        id="proa-complete-count",
                                        children="0",
                                        className="mb-0",
                                        style={"fontWeight": "700", "color": "#212529"}
                                    ),
                                    html.P(
                                        "Protein A Complete",
                                        className="text-muted mb-0",
                                        style={"fontSize": "13px"}
                                    ),
                                ]
                            ),
                            className="shadow-sm",
                        ),
                        width=3,
                    ),
                    dbc.Col(
                        dbc.Card(
                            dbc.CardBody(
                                [
                                    html.Div(
                                        [
                                            html.I(
                                                className="bi bi-funnel-fill",
                                                style={
                                                    "fontSize": "24px",
                                                    "color": "#0dcaf0",
                                                }
                                            ),
                                        ],
                                        className="mb-2",
                                    ),
                                    html.H4(
                                        id="psec-complete-count",
                                        children="0",
                                        className="mb-0",
                                        style={"fontWeight": "700", "color": "#212529"}
                                    ),
                                    html.P(
                                        "PSEC Complete",
                                        className="text-muted mb-0",
                                        style={"fontSize": "13px"}
                                    ),
                                ]
                            ),
                            className="shadow-sm",
                        ),
                        width=3,
                    ),
                    dbc.Col(
                        dbc.Card(
                            dbc.CardBody(
                                [
                                    html.Div(
                                        [
                                            html.I(
                                                className="bi bi-check-circle-fill",
                                                style={
                                                    "fontSize": "24px",
                                                    "color": "#20c997",
                                                }
                                            ),
                                        ],
                                        className="mb-2",
                                    ),
                                    html.H4(
                                        id="pd-complete-count",
                                        children="0",
                                        className="mb-0",
                                        style={"fontWeight": "700", "color": "#212529"}
                                    ),
                                    html.P(
                                        "With PD# & SEC Data",
                                        className="text-muted mb-0",
                                        style={"fontSize": "13px"}
                                    ),
                                ]
                            ),
                            className="shadow-sm",
                        ),
                        width=3,
                    ),
                ],
                className="mb-4",
            ),

            # Legend/Info Row
            dbc.Row(
                [
                    dbc.Col(
                        dbc.Alert(
                            [
                                html.I(className="bi bi-info-circle-fill me-2"),
                                html.Strong("Color Legend: "),
                                html.Span("Yellow = Missing ProA or PSEC data", className="me-3"),
                                html.Span("Red = Missing PD# data", className="me-3"),
                                html.Span("Click a row to select it")
                            ],
                            color="info",
                            className="mb-3 py-2",
                            style={"fontSize": "13px"}
                        ),
                    ),
                ],
            ),

            # Main Table Row
            dbc.Row(
                [
                    dbc.Col(
                        dbc.Card(
                            dbc.CardBody(
                                [
                                    # Table
                                    create_upfb_table(),
                                ],
                                className="p-0",
                            ),
                            className="shadow-sm",
                        ),
                        width=12,
                    ),
                ],
                className="mb-4",
            ),

            # Loading spinner
            dcc.Loading(
                id="loading-upfb-data",
                type="circle",
                children=html.Div(id="loading-output"),
                fullscreen=False,
            ),

            # Toast for notifications
            dbc.Toast(
                id="upfb-toast",
                header="Notification",
                is_open=False,
                dismissable=True,
                icon="info",
                duration=3000,
                style={"position": "fixed", "top": 66, "right": 10, "width": 350, "zIndex": 9999},
            ),
        ],
        fluid=True,
        className="px-4 py-3",
        style={"backgroundColor": "#f8f9fa", "minHeight": "100vh"}
    )
