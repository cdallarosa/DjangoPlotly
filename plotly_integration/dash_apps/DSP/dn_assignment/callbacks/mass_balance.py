"""Callbacks for mass balance functionality."""
from dash import Input, Output, State, html
from dash.exceptions import PreventUpdate
from plotly_integration.models import LimsDnAssignment
from datetime import datetime
import dash_bootstrap_components as dbc


def register_mass_balance_callbacks(app):
    """Register callbacks for mass balance functionality."""

    @app.callback(
        Output("mass-balance-table", "data"),
        Input("mass-balance-table", "data"),
        State("mass-balance-table", "data_previous"),
        prevent_initial_call=True
    )
    def recalculate_mass_balance(table_data, previous_data):
        """
        Real-time calculation of mass balance fields as user edits.
        This runs BEFORE auto-save to update calculated fields immediately.
        """
        if not table_data:
            raise PreventUpdate

        # Don't recalculate on initial load
        if previous_data is None:
            raise PreventUpdate

        # Check if data actually changed
        if table_data == previous_data:
            raise PreventUpdate

        # Recalculate for all rows
        for row in table_data:
            try:
                # Get input values, default to 0 if empty
                in_vol = float(row.get("input_volume")) if row.get("input_volume") else 0
                in_conc = float(row.get("input_concentration")) if row.get("input_concentration") else 0
                out_vol = float(row.get("output_volume")) if row.get("output_volume") else 0
                out_conc = float(row.get("output_concentration")) if row.get("output_concentration") else 0

                # Calculate amounts
                input_amount = in_vol * in_conc
                output_amount = out_vol * out_conc

                # Calculate yield
                if input_amount > 0:
                    yield_pct = (output_amount / input_amount) * 100
                else:
                    yield_pct = 0

                # Update row with calculated values
                row["input_amount"] = round(input_amount, 2)
                row["output_amount"] = round(output_amount, 2)
                row["yield_pct"] = round(yield_pct, 1)

            except (ValueError, TypeError):
                # If conversion fails, set to 0
                row["input_amount"] = 0
                row["output_amount"] = 0
                row["yield_pct"] = 0

        return table_data

    @app.callback(
        Output("mass-balance-save-status", "children"),
        Output("mass-balance-summary-container", "children", allow_duplicate=True),
        Input("mass-balance-table", "data_timestamp"),
        State("mass-balance-table", "data"),
        State("mass-balance-table", "data_previous"),
        prevent_initial_call=True
    )
    def auto_save_mass_balance(data_timestamp, table_data, previous_data):
        """Auto-save mass balance data when table is edited (including copy-paste)."""
        if not table_data:
            raise PreventUpdate

        # Don't save on initial load (when previous_data is None)
        if previous_data is None:
            raise PreventUpdate

        # Check if data actually changed
        if table_data == previous_data:
            raise PreventUpdate

        updated = 0
        errors = 0
        error_details = []

        # Find which rows actually changed by comparing current and previous data
        changed_rows = []
        for i, current_row in enumerate(table_data):
            if i < len(previous_data):
                prev_row = previous_data[i]
                # Check if editable fields changed
                if (current_row.get("input_volume") != prev_row.get("input_volume") or
                    current_row.get("input_concentration") != prev_row.get("input_concentration") or
                    current_row.get("output_volume") != prev_row.get("output_volume") or
                    current_row.get("output_concentration") != prev_row.get("output_concentration")):
                    changed_rows.append(current_row)
            else:
                # New row added (shouldn't normally happen, but handle it)
                changed_rows.append(current_row)

        if not changed_rows:
            raise PreventUpdate

        # Only save the rows that changed
        for row in changed_rows:
            try:
                dn_num = row.get("dn")
                if not dn_num:
                    continue

                dn_obj = LimsDnAssignment.objects.get(dn=dn_num)

                # Update mass balance fields
                dn_obj.input_volume = float(row.get("input_volume")) if row.get("input_volume") else None
                dn_obj.input_concentration = float(row.get("input_concentration")) if row.get("input_concentration") else None
                dn_obj.output_volume = float(row.get("output_volume")) if row.get("output_volume") else None
                dn_obj.output_concentration = float(row.get("output_concentration")) if row.get("output_concentration") else None

                dn_obj.save()
                updated += 1

            except LimsDnAssignment.DoesNotExist:
                errors += 1
                error_details.append(f"DN{dn_num} not found")
                print(f"DN{dn_num} not found")
            except Exception as e:
                errors += 1
                error_details.append(f"DN{dn_num}: {str(e)}")
                print(f"Error saving DN{dn_num}: {e}")

        # Refresh the mass balance view
        from ..utils.data_helpers import get_all_dn_assignments
        from ..components.tables import create_mass_balance_summary
        updated_data = get_all_dn_assignments()
        updated_view = create_mass_balance_summary(updated_data)

        # Create prominent status alert with timestamp
        timestamp = datetime.now().strftime("%H:%M:%S")

        if errors > 0:
            # Warning alert for partial success or errors
            status_alert = dbc.Alert([
                html.Div([
                    html.I(className="bi bi-exclamation-triangle-fill me-2", style={"fontSize": "1.2rem"}),
                    html.Strong(f"Saved {updated} experiment(s) with {errors} error(s)"),
                ], className="d-flex align-items-center mb-2"),
                html.Small([
                    f"Saved at {timestamp}. ",
                    html.Span("Errors: " + "; ".join(error_details), className="text-muted")
                ])
            ], color="warning", dismissable=True, duration=6000, className="mb-0")
        else:
            # Success alert
            status_alert = dbc.Alert([
                html.Div([
                    html.I(className="bi bi-check-circle-fill me-2", style={"fontSize": "1.2rem"}),
                    html.Strong(f"Successfully saved {updated} experiment(s)"),
                ], className="d-flex align-items-center mb-1"),
                html.Small(f"Auto-saved at {timestamp}", className="text-muted")
            ], color="success", dismissable=True, duration=4000, className="mb-0")

        return status_alert, updated_view
