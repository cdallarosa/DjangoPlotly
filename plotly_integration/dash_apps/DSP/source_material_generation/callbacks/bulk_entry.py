"""Callbacks for bulk entry mode operations."""
from datetime import datetime
from dash import Input, Output, State, html, no_update
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc
from django.db import transaction

from plotly_integration.models import (
    LimsSourceMaterial,
    LimsSampleAnalysis,
    LimsSourceMaterialStep,
    LimsDnAssignment
)
from ..utils.data_helpers import get_next_pd_number, get_next_dn_number


def register_bulk_entry_callbacks(app):
    """Register callbacks for bulk entry operations."""

    @app.callback(
        Output("sm-gen-bulk-loading-alert", "children"),
        Input("sm-gen-bulk-save-btn", "n_clicks"),
        prevent_initial_call=True,
        running=[
            (Output("sm-gen-bulk-save-btn", "disabled"), True, False),
            (Output("sm-gen-bulk-save-text", "children"), "Saving...", "Save All Source Materials"),
        ]
    )
    def show_loading_state(n_clicks):
        """Show loading state immediately when save button is clicked."""
        if not n_clicks:
            raise PreventUpdate

        return dbc.Alert([
            dbc.Spinner(size="sm", spinnerClassName="me-2"),
            "Processing your request... This may take a moment."
        ], color="info", className="d-flex align-items-center", duration=3000)

    @app.callback(
        Output("sm-gen-bulk-table", "data", allow_duplicate=True),
        Input("sm-gen-bulk-add-row", "n_clicks"),
        State("sm-gen-bulk-table", "data"),
        prevent_initial_call=True
    )
    def add_bulk_row(n_clicks, current_data):
        """Add a new row to the bulk entry table."""
        if not n_clicks:
            raise PreventUpdate

        new_row = {
            "dn": "Auto-generated",
            "project_id": "",
            "sm_name": "",
            "pooled_items": "",
            "process_steps": "",
            "final_ph": "",
            "final_conductivity": "",
            "final_concentration": "",
            "final_volume": "",
            "notes": ""
        }

        return current_data + [new_row]

    @app.callback(
        Output("sm-gen-bulk-validation-results", "children"),
        Input("sm-gen-bulk-validate", "n_clicks"),
        State("sm-gen-bulk-table", "data"),
        prevent_initial_call=True
    )
    def validate_bulk_entries(n_clicks, table_data):
        """Validate all bulk entries and show any errors."""
        if not n_clicks or not table_data:
            raise PreventUpdate

        errors = []
        warnings = []

        for idx, row in enumerate(table_data, start=1):
            row_errors = []

            # Required field validation
            if not row.get("project_id", "").strip():
                row_errors.append("Project ID is required")

            if not row.get("sm_name", "").strip():
                row_errors.append("SM Name is required")

            # Optional warnings
            if not row.get("pooled_items", "").strip():
                warnings.append(f"Row {idx}: No vessels/samples specified")

            if row_errors:
                errors.append(f"Row {idx}: {', '.join(row_errors)}")

        if errors:
            return dbc.Alert([
                html.H6([html.I(className="bi bi-exclamation-triangle me-2"), "Validation Errors"],
                       className="alert-heading mb-2"),
                html.Ul([html.Li(error) for error in errors], className="mb-0")
            ], color="danger")
        elif warnings:
            return dbc.Alert([
                html.H6([html.I(className="bi bi-info-circle me-2"), "Validation Warnings"],
                       className="alert-heading mb-2"),
                html.Ul([html.Li(warning) for warning in warnings], className="mb-2"),
                html.P("You can still save, but review these items.", className="mb-0")
            ], color="warning")
        else:
            return dbc.Alert([
                html.I(className="bi bi-check-circle me-2"),
                f"All {len(table_data)} entries validated successfully!"
            ], color="success", duration=4000)

    @app.callback(
        Output("sm-gen-bulk-modal", "is_open"),
        Output("sm-gen-bulk-modal-title", "children"),
        Output("sm-gen-bulk-modal-body", "children"),
        Output("sm-gen-alert-container", "children", allow_duplicate=True),
        Output("sm-gen-bulk-table", "data", allow_duplicate=True),
        Output("sm-gen-bulk-save-btn", "disabled", allow_duplicate=True),
        Output("sm-gen-bulk-loading-alert", "children", allow_duplicate=True),
        Input("sm-gen-bulk-save-btn", "n_clicks"),
        Input("sm-gen-bulk-modal-close", "n_clicks"),
        State("sm-gen-bulk-table", "data"),
        State("sm-gen-bulk-modal", "is_open"),
        prevent_initial_call=True
    )
    def save_bulk_entries(save_clicks, close_clicks, table_data, modal_open):
        """
        Save all bulk entries to the database.

        Creates source materials, DNs, and PD samples for each row.
        Provides detailed feedback on success/failure.
        """
        from dash import callback_context

        ctx = callback_context
        if not ctx.triggered:
            raise PreventUpdate

        triggered_id = ctx.triggered[0]["prop_id"].split(".")[0]

        # Handle modal close
        if triggered_id == "sm-gen-bulk-modal-close":
            return False, no_update, no_update, no_update, no_update, False, None

        # Handle save button
        if not save_clicks or not table_data:
            raise PreventUpdate

        # Validate entries first
        errors = []
        for idx, row in enumerate(table_data, start=1):
            if not row.get("project_id", "").strip():
                errors.append(f"Row {idx}: Project ID is required")
            if not row.get("sm_name", "").strip():
                errors.append(f"Row {idx}: SM Name is required")

        if errors:
            error_modal_body = html.Div([
                html.P("Please fix the following validation errors before saving:",
                       className="text-danger fw-bold mb-3"),
                html.Ul([html.Li(error, className="text-danger") for error in errors])
            ])
            return (
                True,  # Open modal
                [html.I(className="bi bi-exclamation-triangle-fill me-2"), "Validation Errors"],
                error_modal_body,
                create_error_alert("Cannot save - please fix validation errors", errors),
                no_update,
                False,  # Re-enable button
                None  # Clear loading alert
            )

        # Process each row
        saved_items = []
        failed_items = []
        updated_data = []

        for idx, row in enumerate(table_data, start=1):
            try:
                with transaction.atomic():
                    # Get values from row
                    project_id = row.get("project_id", "").strip()
                    sm_name = row.get("sm_name", "").strip()
                    pooled_items = row.get("pooled_items", "").strip()
                    process_steps_str = row.get("process_steps", "").strip()
                    final_ph = row.get("final_ph") or None
                    final_cond = row.get("final_conductivity") or None
                    final_conc = row.get("final_concentration") or None
                    final_vol = row.get("final_volume") or None
                    notes = row.get("notes", "").strip()

                    # Parse pooled items (comma-separated)
                    pooled_sample_ids = [s.strip() for s in pooled_items.split(",") if s.strip()]

                    # Parse process steps (comma-separated)
                    process_steps = [s.strip() for s in process_steps_str.split(",") if s.strip()]

                    # Generate SM ID
                    last_sm = LimsSourceMaterial.objects.order_by("-sm_id").first()
                    sm_id = (last_sm.sm_id + 1) if last_sm else 1

                    # Step 1: Create DN
                    next_dn = get_next_dn_number()
                    dn_record = LimsDnAssignment.objects.create(
                        dn=next_dn,
                        project_id=project_id,
                        unit_operation="SMG",
                        study_name=f"Source Material: {sm_name}",
                        scouting_details=f"Generated SM{sm_id}",
                        status="Completed",
                        notes=notes if notes else f"Auto-generated for source material {sm_name}"
                    )

                    # Step 2: Create PD sample
                    next_pd_num = get_next_pd_number()
                    pd_id = f"PD{next_pd_num}"
                    pd_sample = LimsSampleAnalysis.objects.create(
                        sample_id=pd_id,
                        sample_type=3,  # PD
                        sample_date=datetime.today().date(),
                        project_id=project_id,
                        description=f"SM{sm_id}-{sm_name}",
                        analyst="",
                        status="in_progress",
                        dn=dn_record
                    )

                    # Step 3: Create source material
                    sm = LimsSourceMaterial.objects.create(
                        sm_id=sm_id,
                        name=sm_name,
                        final_pH=final_ph,
                        final_conductivity=final_cond,
                        final_concentration=final_conc,
                        final_total_volume=final_vol,
                        project_id=project_id,
                        resulting_sample=pd_sample
                    )

                    # Step 4: Link SM to DN
                    dn_record.source_material = sm
                    dn_record.save()

                    # Link pooled samples if specified
                    if pooled_sample_ids:
                        linked_samples = LimsSampleAnalysis.objects.filter(
                            sample_id__in=pooled_sample_ids
                        )
                        if linked_samples.exists():
                            sm.samples.set(linked_samples)

                    # Save process steps
                    for step_num, step_name in enumerate(process_steps, start=1):
                        LimsSourceMaterialStep.objects.create(
                            source_material=sm,
                            step_number=step_num,
                            process=step_name,
                            notes=""
                        )

                    saved_items.append(f"Row {idx}: SM{sm_id} (DN{next_dn}, {pd_id})")

                    # Update the row with the generated DN
                    updated_row = row.copy()
                    updated_row["dn"] = f"DN{next_dn}"
                    updated_data.append(updated_row)

            except Exception as e:
                failed_items.append(f"Row {idx}: {str(e)}")
                updated_data.append(row)  # Keep original row if failed

        # Create feedback message and modal content
        if saved_items and not failed_items:
            modal_title = [html.I(className="bi bi-check-circle-fill me-2 text-success"),
                          f"Success! Saved {len(saved_items)} Source Materials"]
            modal_body = html.Div([
                html.H5("✅ All source materials were successfully created!", className="text-success mb-3"),
                html.P("The following items were saved to the database:", className="mb-2"),
                html.Ul([html.Li(item, className="mb-1") for item in saved_items],
                       className="mb-3", style={"maxHeight": "400px", "overflowY": "auto"}),
                dbc.Alert([
                    html.I(className="bi bi-info-circle me-2"),
                    "The DN numbers have been updated in the table above."
                ], color="info", className="mb-0")
            ])
            alert = create_success_alert(
                f"✅ Successfully saved all {len(saved_items)} source materials!",
                saved_items
            )
        elif saved_items and failed_items:
            modal_title = [html.I(className="bi bi-exclamation-triangle-fill me-2 text-warning"),
                          f"Partial Success - {len(saved_items)} Saved, {len(failed_items)} Failed"]
            modal_body = html.Div([
                html.H5("⚠️ Some items were saved, but others failed", className="text-warning mb-3"),
                html.Div([
                    html.H6("✓ Successfully Saved:", className="text-success mb-2"),
                    html.Ul([html.Li(item, className="mb-1") for item in saved_items], className="mb-3")
                ]),
                html.Div([
                    html.H6("✗ Failed to Save:", className="text-danger mb-2"),
                    html.Ul([html.Li(item, className="text-danger mb-1") for item in failed_items])
                ])
            ], style={"maxHeight": "500px", "overflowY": "auto"})
            alert = create_warning_alert(
                f"⚠️ Saved {len(saved_items)} items, but {len(failed_items)} failed",
                saved_items,
                failed_items
            )
        else:
            modal_title = [html.I(className="bi bi-x-circle-fill me-2 text-danger"), "Save Failed"]
            modal_body = html.Div([
                html.H5("❌ Failed to save source materials", className="text-danger mb-3"),
                html.P("The following errors occurred:", className="mb-2"),
                html.Ul([html.Li(item, className="text-danger mb-1") for item in failed_items])
            ], style={"maxHeight": "500px", "overflowY": "auto"})
            alert = create_error_alert(
                "❌ Failed to save source materials",
                failed_items
            )

        return (
            True,  # Open modal
            modal_title,
            modal_body,
            alert,
            updated_data,
            False,  # Re-enable button
            None  # Clear loading alert
        )


def create_success_alert(message: str, items: list = None):
    """Create a success alert with optional item list."""
    content = [
        html.H5([html.I(className="bi bi-check-circle-fill me-2"), message],
               className="alert-heading mb-3")
    ]

    if items:
        content.append(html.Ul([html.Li(item) for item in items], className="mb-0"))

    return dbc.Alert(content, color="success", dismissable=True, duration=8000)


def create_error_alert(message: str, items: list = None):
    """Create an error alert with optional item list."""
    content = [
        html.H5([html.I(className="bi bi-exclamation-triangle-fill me-2"), message],
               className="alert-heading mb-3")
    ]

    if items:
        content.append(html.Ul([html.Li(item) for item in items], className="mb-0"))

    return dbc.Alert(content, color="danger", dismissable=True)


def create_warning_alert(message: str, success_items: list = None, failed_items: list = None):
    """Create a warning alert with success and failure lists."""
    content = [
        html.H5([html.I(className="bi bi-exclamation-circle-fill me-2"), message],
               className="alert-heading mb-3")
    ]

    if success_items:
        content.extend([
            html.H6("✓ Saved:", className="text-success mb-2"),
            html.Ul([html.Li(item) for item in success_items], className="mb-3")
        ])

    if failed_items:
        content.extend([
            html.H6("✗ Failed:", className="text-danger mb-2"),
            html.Ul([html.Li(item) for item in failed_items], className="mb-0")
        ])

    return dbc.Alert(content, color="warning", dismissable=True)
