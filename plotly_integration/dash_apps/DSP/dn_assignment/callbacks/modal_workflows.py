"""Callbacks for modal-based workflows (Edit and Create DN)."""
from dash import Input, Output, State, dash_table, no_update, ALL, MATCH, callback_context
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc
from dash import html
from django.contrib.auth.models import User
from plotly_integration.models import LimsDnAssignment
from ..components.tables import COLUMN_ORDER


def register_modal_callbacks(app):
    """Register callbacks for modal workflows."""

    # ===== EDIT DN MODAL (View/Edit with View Button) =====

    @app.callback(
        Output("edit-dn-modal", "is_open"),
        Output("edit-dn-modal-header", "children"),
        Output("edit-dn-number", "value"),
        Output("edit-dn-project", "value"),
        Output("edit-dn-unit-op", "value"),
        Output("edit-dn-status", "value"),
        Output("edit-dn-created-by", "value"),
        Output("edit-dn-assigned-to", "value"),
        Output("edit-dn-input-pd", "value"),
        Output("edit-dn-output-pd", "value"),
        Output("edit-dn-scouting", "value"),
        Output("edit-dn-notes", "value"),
        Output("edit-dn-input-vol", "value"),
        Output("edit-dn-input-conc", "value"),
        Output("edit-dn-output-vol", "value"),
        Output("edit-dn-output-conc", "value"),
        Output("dn-selected-id", "data"),
        Output("edit-dn-created-by", "options"),
        Output("edit-dn-assigned-to", "options"),
        Output("edit-dn-input-pd", "options"),
        Output("edit-dn-output-pd", "options"),
        Input({'type': 'view-dn-btn', 'index': ALL}, "n_clicks"),
        Input("edit-dn-cancel", "n_clicks"),
        State({'type': 'view-dn-btn', 'index': ALL}, "id"),
        prevent_initial_call=True
    )
    def toggle_edit_modal(view_clicks, cancel_click, button_ids):
        """Open edit/view modal when View button is clicked."""
        from dash import callback_context as ctx
        from django.contrib.auth.models import User
        from ..utils.data_helpers import get_all_pd_samples_for_dropdown
        import json

        if not ctx.triggered:
            raise PreventUpdate

        trigger_id = ctx.triggered[0]["prop_id"]

        # CRITICAL: Check if any button was actually clicked (not just rendered)
        # When table loads, all buttons trigger with None values
        if view_clicks and all(click is None for click in view_clicks):
            # All buttons are None = table just loaded, no actual click
            raise PreventUpdate

        # Cancel button clicked - close modal
        if 'edit-dn-cancel' in trigger_id:
            return False, "", None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, [], [], [], []

        # View button clicked - parse the triggered ID to get the DN number
        if 'view-dn-btn' in trigger_id:
            # Extract the DN number from the triggered prop_id
            # Format is like: '{"index":123,"type":"view-dn-btn"}.n_clicks'
            try:
                # Extract the JSON part before '.n_clicks'
                json_str = trigger_id.split('.')[0]
                button_info = json.loads(json_str)
                dn_number = button_info['index']

                # Load DN from database with PD samples
                dn_obj = LimsDnAssignment.objects.select_related(
                    'input_pd_sample', 'output_pd_sample'
                ).filter(dn=dn_number).first()
                if not dn_obj:
                    return False, "", None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, [], [], [], []

                # Load dropdown options ONLY when opening modal
                users = User.objects.all().values_list("username", flat=True)
                user_options = [{"label": u, "value": u} for u in users]
                pd_options = get_all_pd_samples_for_dropdown()

                return (
                    True,  # Open modal
                    f"View/Edit DN Experiment: DN{dn_number}",
                    str(dn_obj.dn),
                    dn_obj.project_id or "",
                    dn_obj.unit_operation or "",
                    dn_obj.status or "Pending",
                    dn_obj.created_by.username if dn_obj.created_by else "",
                    dn_obj.assigned_to.username if dn_obj.assigned_to else "",
                    dn_obj.input_pd_sample.sample_id if dn_obj.input_pd_sample else "",
                    dn_obj.output_pd_sample.sample_id if dn_obj.output_pd_sample else "",
                    dn_obj.scouting_details or "",
                    dn_obj.notes or "",
                    dn_obj.input_volume if dn_obj.input_volume else "",
                    dn_obj.input_concentration if dn_obj.input_concentration else "",
                    dn_obj.output_volume if dn_obj.output_volume else "",
                    dn_obj.output_concentration if dn_obj.output_concentration else "",
                    dn_number,  # Store DN ID
                    user_options,  # Created by options
                    user_options,  # Assigned to options
                    pd_options,    # Input PD options
                    pd_options     # Output PD options
                )
            except (json.JSONDecodeError, KeyError, IndexError) as e:
                print(f"Error parsing button ID: {e}")
                raise PreventUpdate

        raise PreventUpdate

    @app.callback(
        Output("edit-dn-alert", "children"),
        Output("dn-table-container", "children", allow_duplicate=True),
        Output("mass-balance-summary-container", "children", allow_duplicate=True),
        Output("edit-dn-modal", "is_open", allow_duplicate=True),
        Input("edit-dn-save", "n_clicks"),
        State("dn-selected-id", "data"),
        State("edit-dn-project", "value"),
        State("edit-dn-unit-op", "value"),
        State("edit-dn-status", "value"),
        State("edit-dn-created-by", "value"),
        State("edit-dn-assigned-to", "value"),
        State("edit-dn-input-pd", "value"),
        State("edit-dn-output-pd", "value"),
        State("edit-dn-scouting", "value"),
        State("edit-dn-notes", "value"),
        State("edit-dn-input-vol", "value"),
        State("edit-dn-input-conc", "value"),
        State("edit-dn-output-vol", "value"),
        State("edit-dn-output-conc", "value"),
        prevent_initial_call=True
    )
    def save_edit_dn(n_clicks, dn_id, project, unit_op, status, created_by, assigned_to, input_pd, output_pd,
                     scouting, notes, input_vol, input_conc, output_vol, output_conc):
        """Save changes to DN."""
        from plotly_integration.models import LimsSampleAnalysis

        if not dn_id:
            raise PreventUpdate

        try:
            dn_obj = LimsDnAssignment.objects.get(dn=dn_id)

            # Update fields
            dn_obj.project_id = project or ""
            dn_obj.unit_operation = unit_op or ""
            dn_obj.status = status or "Pending"
            dn_obj.scouting_details = scouting or ""
            dn_obj.notes = notes or ""

            # Update PD sample links
            if input_pd:
                input_sample = LimsSampleAnalysis.objects.filter(sample_id=input_pd, sample_type=3).first()
                dn_obj.input_pd_sample = input_sample
            else:
                dn_obj.input_pd_sample = None

            if output_pd:
                output_sample = LimsSampleAnalysis.objects.filter(sample_id=output_pd, sample_type=3).first()
                dn_obj.output_pd_sample = output_sample
            else:
                dn_obj.output_pd_sample = None

            # Update mass balance fields
            dn_obj.input_volume = float(input_vol) if input_vol else None
            dn_obj.input_concentration = float(input_conc) if input_conc else None
            dn_obj.output_volume = float(output_vol) if output_vol else None
            dn_obj.output_concentration = float(output_conc) if output_conc else None

            # Update user assignments
            if created_by:
                user = User.objects.filter(username=created_by).first()
                dn_obj.created_by = user

            if assigned_to:
                user = User.objects.filter(username=assigned_to).first()
                dn_obj.assigned_to = user

            dn_obj.save()

            # Success alert
            alert = dbc.Alert(
                [html.I(className="bi bi-check-circle me-2"), f"DN{dn_id} updated successfully!"],
                color="success",
                dismissable=True,
                duration=3000
            )

            # Refresh table and mass balance
            from ..utils.data_helpers import get_all_dn_assignments
            from ..components.tables import create_dn_table_with_buttons, create_mass_balance_summary
            updated_data = get_all_dn_assignments()
            updated_table = create_dn_table_with_buttons(updated_data)
            updated_mass_balance = create_mass_balance_summary(updated_data)

            return alert, updated_table, updated_mass_balance, False  # Close modal

        except Exception as e:
            alert = dbc.Alert(
                [html.I(className="bi bi-exclamation-triangle me-2"), f"Error: {str(e)}"],
                color="danger",
                dismissable=True
            )
            return alert, no_update, no_update, no_update

    # Note: Cancel functionality is now handled in the toggle_edit_modal callback above

    # ===== AUTO-POPULATE VOLUME/CONCENTRATION FROM PD SAMPLES =====

    @app.callback(
        Output("edit-dn-input-vol", "value", allow_duplicate=True),
        Output("edit-dn-input-conc", "value", allow_duplicate=True),
        Input("edit-dn-input-pd", "value"),
        State("edit-dn-input-vol", "value"),
        State("edit-dn-input-conc", "value"),
        prevent_initial_call=True
    )
    def auto_populate_input_from_pd(input_pd, current_vol, current_conc):
        """Auto-populate input volume and concentration when PD# selected."""
        from ..utils.data_helpers import get_pd_sample_data

        if not input_pd:
            return no_update, no_update

        # Get PD sample data
        pd_data = get_pd_sample_data(input_pd)
        if not pd_data:
            return no_update, no_update

        # Auto-populate concentration from a280, leave volume for manual entry
        # Only populate if fields are empty (allow override)
        new_vol = current_vol if current_vol else ""
        new_conc = current_conc if current_conc else (pd_data["a280"] if pd_data["a280"] else "")

        return new_vol, new_conc

    @app.callback(
        Output("edit-dn-output-vol", "value", allow_duplicate=True),
        Output("edit-dn-output-conc", "value", allow_duplicate=True),
        Input("edit-dn-output-pd", "value"),
        State("edit-dn-output-vol", "value"),
        State("edit-dn-output-conc", "value"),
        prevent_initial_call=True
    )
    def auto_populate_output_from_pd(output_pd, current_vol, current_conc):
        """Auto-populate output volume and concentration when PD# selected."""
        from ..utils.data_helpers import get_pd_sample_data

        if not output_pd:
            return no_update, no_update

        # Get PD sample data
        pd_data = get_pd_sample_data(output_pd)
        if not pd_data:
            return no_update, no_update

        # Auto-populate concentration from a280, leave volume for manual entry
        # Only populate if fields are empty (allow override)
        new_vol = current_vol if current_vol else ""
        new_conc = current_conc if current_conc else (pd_data["a280"] if pd_data["a280"] else "")

        return new_vol, new_conc

    # ===== CREATE DN MODAL =====

    @app.callback(
        Output("create-dn-modal", "is_open"),
        Output("create-dn-table-container", "children"),
        Input("open-create-dn-modal", "n_clicks"),
        prevent_initial_call=True
    )
    def open_create_modal(n_clicks):
        """Open create DN modal with empty table."""
        from ..components.tables import UNIT_OPS

        table = dash_table.DataTable(
            id="create-dn-table",
            columns=[
                {"name": label, "id": key, "editable": True, "presentation": "dropdown"}
                if key in ("created_by", "assigned_to", "unit_operation", "status")
                else {"name": label, "id": key, "editable": True}
                for key, label in COLUMN_ORDER
                if key not in ("dn", "date_created", "date_updated", "sm_id", "resulting_pd", "link")
            ],
            data=[{
                "project_id": "",
                "unit_operation": "",
                "scouting_details": "",
                "notes": "",
                "created_by": "",
                "assigned_to": "",
                "status": "Pending"
            }],
            editable=True,
            row_deletable=True,
            style_cell={
                "textAlign": "left",
                "padding": "12px",
                "fontSize": "13px",
                "fontFamily": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
                "border": "1px solid #dee2e6",
            },
            style_header={
                "backgroundColor": "#0d6efd",
                "fontWeight": "600",
                "color": "#ffffff",
                "textAlign": "left",
                "fontSize": "12px",
                "textTransform": "uppercase",
                "padding": "12px",
                "border": "1px solid #0a58ca",
            },
            style_data={
                "backgroundColor": "#ffffff",
                "border": "1px solid #dee2e6",
            },
            dropdown={
                "created_by": {"options": []},
                "assigned_to": {"options": []},
                "unit_operation": {
                    "options": [{"label": op, "value": op} for op in UNIT_OPS]
                },
                "status": {
                    "options": [
                        {"label": "Pending", "value": "Pending"},
                        {"label": "In Progress", "value": "In Progress"},
                        {"label": "Completed", "value": "Completed"},
                    ]
                }
            },
            dropdown_conditional=[
                {
                    "if": {"column_id": "unit_operation"},
                    "options": [{"label": op, "value": op} for op in UNIT_OPS]
                }
            ]
        )
        return True, table

    @app.callback(
        Output("create-dn-table", "data"),
        Input("add-dn-row-btn", "n_clicks"),
        Input("clear-dn-rows-btn", "n_clicks"),
        State("create-dn-table", "data"),
        prevent_initial_call=True
    )
    def modify_create_table(add_clicks, clear_clicks, current_data):
        """Add or clear rows in create table."""
        from dash import callback_context
        triggered = callback_context.triggered[0]["prop_id"].split(".")[0]

        if triggered == "clear-dn-rows-btn":
            return [{
                "project_id": "",
                "unit_operation": "",
                "scouting_details": "",
                "notes": "",
                "created_by": "",
                "assigned_to": "",
                "status": "Pending"
            }]

        if triggered == "add-dn-row-btn":
            current_data.append({
                "project_id": "",
                "unit_operation": "",
                "scouting_details": "",
                "notes": "",
                "created_by": "",
                "assigned_to": "",
                "status": "Pending"
            })
            return current_data

        raise PreventUpdate

    @app.callback(
        Output("create-dn-alert", "children"),
        Output("dn-table-container", "children", allow_duplicate=True),
        Output("mass-balance-summary-container", "children", allow_duplicate=True),
        Output("create-dn-modal", "is_open", allow_duplicate=True),
        Output("create-dn-table", "data", allow_duplicate=True),
        Input("create-dn-save", "n_clicks"),
        State("create-dn-table", "data"),
        prevent_initial_call=True
    )
    def save_create_dn(n_clicks, table_data):
        """Create new DN experiments."""
        if not table_data:
            raise PreventUpdate

        # Get next DN number
        from ..utils.data_helpers import get_next_dn_number
        next_dn = get_next_dn_number()

        created = 0
        for row in table_data:
            next_dn += 1

            try:
                assigned_user = User.objects.filter(username=row.get("assigned_to", "")).first()
                created_user = User.objects.filter(username=row.get("created_by", "")).first()

                LimsDnAssignment.objects.create(
                    dn=next_dn,
                    project_id=row.get("project_id", ""),
                    unit_operation=row.get("unit_operation", ""),
                    scouting_details=row.get("scouting_details", ""),
                    notes=row.get("notes", ""),
                    assigned_to=assigned_user,
                    created_by=created_user,
                    status=row.get("status", "Pending")
                )
                created += 1
            except Exception as e:
                print(f"Error creating DN: {e}")

        # Success alert
        alert = dbc.Alert(
            [html.I(className="bi bi-check-circle me-2"), f"Created {created} DN experiment(s)!"],
            color="success",
            dismissable=True,
            duration=3000
        )

        # Refresh table and mass balance
        from ..utils.data_helpers import get_all_dn_assignments
        from ..components.tables import create_dn_table_with_buttons, create_mass_balance_summary
        updated_data = get_all_dn_assignments()
        updated_table = create_dn_table_with_buttons(updated_data)
        updated_mass_balance = create_mass_balance_summary(updated_data)

        # Reset create table
        empty_row = [{
            "project_id": "",
            "unit_operation": "",
            "scouting_details": "",
            "notes": "",
            "created_by": "",
            "assigned_to": "",
            "status": "Pending"
        }]

        return alert, updated_table, updated_mass_balance, False, empty_row  # Close modal

    @app.callback(
        Output("create-dn-modal", "is_open", allow_duplicate=True),
        Input("create-dn-cancel", "n_clicks"),
        prevent_initial_call=True
    )
    def cancel_create_dn(n_clicks):
        """Cancel create and close modal."""
        return False

    @app.callback(
        Output("create-dn-table", "dropdown"),
        Input("create-dn-table", "data"),
        State("user-options", "data"),
        prevent_initial_call=True
    )
    def update_create_table_dropdowns(table_data, user_options):
        """Update user dropdowns in create table."""
        from ..components.tables import UNIT_OPS

        return {
            "created_by": {"options": user_options or []},
            "assigned_to": {"options": user_options or []},
            "unit_operation": {
                "options": [{"label": op, "value": op} for op in UNIT_OPS]
            },
            "status": {
                "options": [
                    {"label": "Pending", "value": "Pending"},
                    {"label": "In Progress", "value": "In Progress"},
                    {"label": "Completed", "value": "Completed"},
                ]
            }
        }

    # ===== SAMPLES & RESULTS TAB =====

    @app.callback(
        Output("dn-samples-results-container", "children"),
        Input("edit-dn-modal-tabs", "active_tab"),
        State("dn-selected-id", "data"),
        prevent_initial_call=True
    )
    def load_dn_samples_results(active_tab, dn_number):
        """Load DN samples and analytical results when tab is clicked."""
        if active_tab != "samples-results-tab" or not dn_number:
            raise PreventUpdate

        from ..utils.data_helpers import get_dn_samples_and_results
        from ..components.samples_results import create_samples_results_view

        # Get samples and results data
        data = get_dn_samples_and_results(dn_number)

        # Create samples & results view
        view = create_samples_results_view(
            dn_number,
            data["samples"],
            data["source_materials"]
        )

        return view

    # ===== EXPERIMENT LINEAGE TAB =====

    @app.callback(
        Output("dn-lineage-container", "children"),
        Input("edit-dn-modal-tabs", "active_tab"),
        State("dn-selected-id", "data"),
        prevent_initial_call=True
    )
    def load_dn_lineage(active_tab, dn_number):
        """Load DN experiment lineage flowchart when tab is clicked."""
        if active_tab != "dn-lineage-tab" or not dn_number:
            raise PreventUpdate

        from ..utils.data_helpers import get_dn_lineage
        from plotly_integration.dash_apps.DSP.pd_samples_management.components import create_genealogy_flowchart

        # Get lineage data
        lineage_data = get_dn_lineage(dn_number)

        # Create flowchart
        flowchart = create_genealogy_flowchart(lineage_data)

        return flowchart

    # ===== MASS BALANCE CALCULATIONS =====

    @app.callback(
        Output("calc-input-protein", "children"),
        Output("calc-output-protein", "children"),
        Output("calc-yield", "children"),
        Output("calc-conc-factor", "children"),
        Input("edit-dn-input-vol", "value"),
        Input("edit-dn-input-conc", "value"),
        Input("edit-dn-output-vol", "value"),
        Input("edit-dn-output-conc", "value"),
        prevent_initial_call=True
    )
    def calculate_mass_balance(input_vol, input_conc, output_vol, output_conc):
        """Calculate mass balance metrics in real-time."""
        try:
            # Convert to float, default to 0 if empty
            in_vol = float(input_vol) if input_vol else 0
            in_conc = float(input_conc) if input_conc else 0
            out_vol = float(output_vol) if output_vol else 0
            out_conc = float(output_conc) if output_conc else 0

            # Calculate input and output protein
            input_protein = in_vol * in_conc
            output_protein = out_vol * out_conc

            # Calculate yield
            if input_protein > 0:
                yield_pct = (output_protein / input_protein) * 100
            else:
                yield_pct = 0

            # Calculate concentration factor
            if in_conc > 0:
                conc_factor = out_conc / in_conc
            else:
                conc_factor = 0

            return (
                f"{input_protein:.2f} mg",
                f"{output_protein:.2f} mg",
                f"{yield_pct:.1f}%",
                f"{conc_factor:.2f}x"
            )

        except (ValueError, TypeError):
            return "0.0 mg", "0.0 mg", "0.0%", "0.0x"
