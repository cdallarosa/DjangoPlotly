"""Main layout for Source Material Generation app using DBC components."""
import dash_bootstrap_components as dbc
from dash import dcc, html
from .components.forms import (
    create_labeled_input,
    create_labeled_dropdown,
    create_labeled_radio,
    create_info_display,
    create_searchable_dropdown
)
from .components.tables import create_process_steps_table, create_sm_management_table
from .layout_helpers import create_manage_existing_tab
from .entry_mode_layouts import create_single_entry_layout, create_bulk_entry_layout


def create_layout():
    """Create the main app layout with modern DBC components."""

    return dbc.Container([
        # Store components for state management
        dcc.Store(id="sm-gen-context", data={}),
        dcc.Store(id="sm-edit-selected-id", data=None),

        # Confirmation Modal
        dbc.Modal([
            dbc.ModalHeader("Confirm Source Material Changes"),
            dbc.ModalBody(
                id="sm-gen-modal-body",
                children="Changes detected. Do you want to overwrite the existing Source Material?"
            ),
            dbc.ModalFooter([
                dbc.Button(
                    "Cancel",
                    id="sm-gen-cancel-overwrite",
                    color="secondary",
                    size="sm",
                    className="me-2"
                ),
                dbc.Button(
                    "Confirm Overwrite",
                    id="sm-gen-confirm-overwrite",
                    color="primary",
                    size="sm"
                )
            ])
        ], id="sm-gen-overwrite-modal", is_open=False, centered=True),

        # Header
        dbc.Row([
            dbc.Col([
                html.H3(
                    "Source Material Generation",
                    className="mb-1",
                    style={"color": "#0d6efd", "fontWeight": "600"}
                ),
                html.P(
                    "Create and manage source materials for downstream processing experiments",
                    className="text-muted mb-0",
                    style={"fontSize": "14px"}
                )
            ])
        ], className="mb-4 pb-3", style={"borderBottom": "2px solid #e9ecef"}),

        # Alert for feedback messages
        html.Div(id="sm-gen-alert-container", className="mb-3"),

        # Main Tabs using DBC.Tabs
        dbc.Tabs([
            # CREATE NEW TAB
            dbc.Tab(
                label="Create New Source Material",
                tab_id="create-tab",
                label_style={"color": "#6c757d"},
                active_label_style={"color": "#0d6efd", "fontWeight": "600"},
                children=[
                    html.Div([
                        # Entry Mode Toggle
                        dbc.Card([
                            dbc.CardBody([
                                dbc.Label("Entry Mode", className="fw-bold mb-2"),
                                dbc.RadioItems(
                                    id="sm-gen-entry-mode",
                                    options=[
                                        {"label": " Single Entry", "value": "single"},
                                        {"label": " Bulk Entry", "value": "bulk"}
                                    ],
                                    value="bulk",
                                    inline=True,
                                    className="mb-0"
                                ),
                                html.Small(
                                    id="sm-gen-mode-help-text",
                                    className="text-muted",
                                    children="Create multiple source materials at once - paste from Excel or enter manually"
                                )
                            ], className="py-2")
                        ], className="mb-4", style={"borderLeft": "4px solid #0d6efd"}),

                        # Container for mode-specific content
                        html.Div(
                            id="sm-gen-entry-mode-container",
                            children=[create_bulk_entry_layout()]
                        ),
                    ], style={"padding": "20px"})  # Close CREATE TAB content div
                ]
            ),  # Close CREATE TAB

            # MANAGE EXISTING TAB
            dbc.Tab(
                label="Manage Existing Source Materials",
                tab_id="manage-tab",
                label_style={"color": "#6c757d"},
                active_label_style={"color": "#0d6efd", "fontWeight": "600"},
                children=[
                    create_manage_existing_tab()
                ]
            )
        ], id="sm-gen-tabs", active_tab="create-tab")  # Close DBC.Tabs

    ], fluid=True, className="py-4")

