"""Layout helpers for different entry modes (Single, Bulk, Clone)."""
import dash_bootstrap_components as dbc
from dash import dcc, html
from .components.forms import (
    create_labeled_input,
    create_searchable_dropdown,
    create_info_display
)
from .components.tables import create_process_steps_table, create_bulk_entry_table


def create_single_entry_layout():
    """Create the layout for single entry mode (original interface)."""
    return html.Div([
        # Main Content Card
        dbc.Card([
            dbc.CardHeader([
                html.H5("Source Material Configuration", className="mb-0")
            ]),
            dbc.CardBody([
                # Project ID Searchable Dropdown
                create_searchable_dropdown(
                    label="Project ID",
                    dropdown_id="sm-gen-project-id",
                    placeholder="Select existing or type new project ID...",
                    help_text="Required to filter samples and source materials. Select from existing or type a new one.",
                    required=True
                ),

                html.Hr(),

                # Source Material Name
                create_labeled_input(
                    label="Source Material Name",
                    input_id="sm-gen-name",
                    placeholder="Enter descriptive name",
                    required=True
                )
            ])
        ], className="mb-4"),

        # Sample Pooling Card
        dbc.Card([
            dbc.CardHeader([
                html.H5("Sample Pooling", className="mb-0")
            ]),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        dbc.Label("Sample Types to Pool", className="fw-bold"),
                        dcc.Checklist(
                            id="sm-gen-sample-type-multi",
                            options=[
                                {"label": " USP (UPFB)", "value": 1},
                                {"label": " Fed Batch (FB)", "value": 2},
                                {"label": " Process Development (PD)", "value": 3}
                            ],
                            value=[3],  # Default to PD
                            inline=True,
                            labelStyle={"marginRight": "20px", "cursor": "pointer"}
                        ),
                        html.Small("Select one or more sample types to display", className="text-muted")
                    ], md=12, className="mb-3"),
                ]),
                # DataTable for sample selection
                html.Div(id="sm-gen-pooling-table-container")
            ])
        ], className="mb-4"),

        # Sample Details Card
        dbc.Card([
            dbc.CardHeader([
                html.H5("Final Sample Properties", className="mb-0")
            ]),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        create_labeled_input(
                            label="Final pH",
                            input_id="sm-gen-final-ph",
                            input_type="number",
                            placeholder="pH"
                        )
                    ], md=3),
                    dbc.Col([
                        create_labeled_input(
                            label="Conductivity (mS/cm)",
                            input_id="sm-gen-final-conductivity",
                            input_type="number",
                            placeholder="Conductivity"
                        )
                    ], md=3),
                    dbc.Col([
                        create_labeled_input(
                            label="Concentration (mg/mL)",
                            input_id="sm-gen-final-concentration",
                            input_type="number",
                            placeholder="Concentration"
                        )
                    ], md=3),
                    dbc.Col([
                        create_labeled_input(
                            label="Volume (mL)",
                            input_id="sm-gen-final-volume",
                            input_type="number",
                            placeholder="Volume"
                        )
                    ], md=3)
                ]),

                html.Hr(),

                # Resulting Sample ID Display
                create_info_display(
                    label="Resulting Sample ID",
                    display_id="sm-gen-result-sample-id",
                    value="Will be auto-generated"
                ),

                # DN Number Display
                create_info_display(
                    label="DN Number",
                    display_id="sm-gen-result-dn-number",
                    value="Will be auto-generated"
                )
            ])
        ], className="mb-4"),

        # Process Steps Card
        dbc.Card([
            dbc.CardHeader([
                dbc.Row([
                    dbc.Col([
                        html.H5("Process Steps", className="mb-0")
                    ], width="auto"),
                    dbc.Col([
                        dbc.Button(
                            [html.I(className="bi bi-plus-circle me-1"), "Add Step"],
                            id="sm-gen-add-step",
                            color="secondary",
                            size="sm",
                            outline=True
                        )
                    ], width="auto", className="ms-auto")
                ])
            ]),
            dbc.CardBody([
                html.Div(id="sm-gen-process-table-container")
            ])
        ], className="mb-4"),

        # Action Buttons
        dbc.Row([
            dbc.Col([
                dbc.Button(
                    [html.I(className="bi bi-save me-2"), "Save Source Material & Create DN"],
                    id="sm-gen-save-btn",
                    color="primary",
                    size="lg",
                    className="w-100"
                )
            ], md=6, className="mx-auto")
        ], className="mb-3"),
    ])


def create_bulk_entry_layout():
    """Create the layout for bulk entry mode."""
    return html.Div([
        # Save Results Modal
        dbc.Modal([
            dbc.ModalHeader(
                dbc.ModalTitle(id="sm-gen-bulk-modal-title"),
                close_button=True
            ),
            dbc.ModalBody(id="sm-gen-bulk-modal-body"),
            dbc.ModalFooter([
                dbc.Button(
                    "Close",
                    id="sm-gen-bulk-modal-close",
                    color="primary",
                    size="sm"
                )
            ])
        ], id="sm-gen-bulk-modal", is_open=False, size="lg", centered=True),

        # Instructions Card
        dbc.Alert([
            html.H5([html.I(className="bi bi-info-circle me-2"), "Bulk Entry Mode"], className="alert-heading"),
            html.P([
                "Create multiple source materials at once. ",
                "Enter vessel/sample IDs separated by commas (e.g., UPFB0001, UPFB0002, PD123)."
            ], className="mb-2"),
            html.Ul([
                html.Li("Add rows using the button below"),
                html.Li("Paste data from Excel (Ctrl+V supported)"),
                html.Li("Delete rows by clicking the × button on the left"),
                html.Li([
                    html.Strong("Process Steps: "),
                    "Enter comma-separated steps (e.g., Pooling, pH Adjustment, Concentration)"
                ]),
                html.Li("Click 'Validate All' to check for errors before saving")
            ], className="mb-0 ms-3")
        ], color="info", className="mb-4"),

        # Bulk Entry Controls
        dbc.Card([
            dbc.CardHeader([
                dbc.Row([
                    dbc.Col([
                        html.H5("Bulk Source Material Entry", className="mb-0")
                    ], width="auto"),
                    dbc.Col([
                        dbc.Button(
                            [html.I(className="bi bi-plus-circle me-1"), "Add Row"],
                            id="sm-gen-bulk-add-row",
                            color="success",
                            size="sm",
                            outline=True,
                            className="me-2"
                        ),
                        dbc.Button(
                            [html.I(className="bi bi-check-circle me-1"), "Validate All"],
                            id="sm-gen-bulk-validate",
                            color="info",
                            size="sm",
                            outline=True
                        )
                    ], width="auto", className="ms-auto")
                ])
            ]),
            dbc.CardBody([
                # Bulk Entry DataTable
                create_bulk_entry_table(),
                # Validation Results
                html.Div(id="sm-gen-bulk-validation-results", className="mt-3")
            ])
        ], className="mb-4"),

        # Bulk Save Button
        dbc.Row([
            dbc.Col([
                dbc.Button(
                    [
                        html.I(className="bi bi-save-fill me-2", id="sm-gen-bulk-save-icon"),
                        html.Span("Save All Source Materials", id="sm-gen-bulk-save-text")
                    ],
                    id="sm-gen-bulk-save-btn",
                    color="success",
                    size="lg",
                    className="w-100"
                )
            ], md=8, className="mx-auto")
        ], className="mb-3"),

        # Loading alert
        html.Div(id="sm-gen-bulk-loading-alert", className="mt-3"),
    ])


def create_clone_mode_layout():
    """Create the layout for clone mode."""
    return html.Div([
        # Instructions Card
        dbc.Alert([
            html.H5([html.I(className="bi bi-copy me-2"), "Clone Mode"], className="alert-heading"),
            html.P([
                "Create multiple copies of an existing source material with modifications. ",
                "Select a project, choose source materials to clone, and specify modifications."
            ], className="mb-0")
        ], color="secondary", className="mb-4"),

        # Project Selection
        dbc.Card([
            dbc.CardHeader([
                html.H5("Step 1: Select Project", className="mb-0")
            ]),
            dbc.CardBody([
                create_searchable_dropdown(
                    label="Project ID",
                    dropdown_id="sm-gen-clone-project-id",
                    placeholder="Select project to view source materials...",
                    help_text="Select a project to see all available source materials",
                    required=True
                )
            ])
        ], className="mb-4"),

        # Source Material Selection
        dbc.Card([
            dbc.CardHeader([
                html.H5("Step 2: Select Source Materials to Clone", className="mb-0")
            ]),
            dbc.CardBody([
                html.Div(id="sm-gen-clone-sm-table-container", children=[
                    html.P("Select a project above to view available source materials.",
                           className="text-muted text-center py-4")
                ])
            ])
        ], className="mb-4"),

        # Clone Configuration
        dbc.Card([
            dbc.CardHeader([
                html.H5("Step 3: Configure Clones", className="mb-0")
            ]),
            dbc.CardBody([
                # Number of clones
                dbc.Row([
                    dbc.Col([
                        create_labeled_input(
                            label="Clones per Source Material",
                            input_id="sm-gen-clone-count",
                            input_type="number",
                            placeholder="1",
                            required=True
                        )
                    ], md=4),
                    dbc.Col([
                        create_labeled_input(
                            label="Name Suffix Pattern",
                            input_id="sm-gen-clone-suffix",
                            placeholder="e.g., - Clone {n}",
                            required=False
                        )
                    ], md=8)
                ]),

                html.Hr(),

                # Modification options
                html.H6("Modification Options", className="mb-3"),
                dbc.Checklist(
                    id="sm-gen-clone-modify-options",
                    options=[
                        {"label": " Use different vessels/samples", "value": "vessels"},
                        {"label": " Modify pH/conductivity/concentration", "value": "properties"},
                        {"label": " Use different project ID", "value": "project"}
                    ],
                    value=[],
                    className="mb-3"
                ),

                # Conditional modification inputs (shown based on checklist)
                html.Div(id="sm-gen-clone-modification-inputs")
            ])
        ], className="mb-4"),

        # Clone Preview
        dbc.Card([
            dbc.CardHeader([
                html.H5("Clone Preview", className="mb-0")
            ]),
            dbc.CardBody([
                html.Div(id="sm-gen-clone-preview-table", children=[
                    html.P("Configure clones above to see preview.",
                           className="text-muted text-center py-3")
                ])
            ])
        ], className="mb-4"),

        # Clone Action Button
        dbc.Row([
            dbc.Col([
                dbc.Button(
                    [html.I(className="bi bi-files me-2"), "Create Clones"],
                    id="sm-gen-clone-create-btn",
                    color="secondary",
                    size="lg",
                    className="w-100"
                )
            ], md=6, className="mx-auto")
        ], className="mb-3"),
    ])
