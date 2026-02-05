"""Callbacks for PD Samples table operations."""
from dash import Input, Output, State, no_update
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc
from ..utils.data_helpers import get_all_pd_samples, get_unique_project_ids, get_unique_dn_numbers, get_pd_sample_by_id
from ..components.tables import create_pd_samples_table_with_buttons


def register_samples_table_callbacks(app):
    """Register callbacks for PD samples table loading and filtering."""

    @app.callback(
        Output("pd-samples-table-container", "children"),
        Output("pd-filter-project", "options"),
        Output("pd-filter-dn", "options"),
        Input("pd-refresh-btn", "n_clicks"),
        Input("pd-filter-project", "value"),
        Input("pd-filter-dn", "value"),
        Input("pd-filter-status", "value"),
        Input("pd-filter-search", "value"),
        # Triggers from modal save operations
        Input("edit-pd-save", "n_clicks"),
        Input("add-pd-save", "n_clicks"),
        prevent_initial_call=False
    )
    def load_and_filter_pd_table(
        refresh, project_filter, dn_filter, status_filter, search_filter,
        edit_save, add_save
    ):
        """Load PD samples data and apply filters."""
        # Get all PD samples
        data = get_all_pd_samples()

        # Get unique values for filter dropdowns
        project_options = [{"label": p, "value": p} for p in get_unique_project_ids()]
        dn_options = get_unique_dn_numbers()

        if not data:
            return create_pd_samples_table_with_buttons([]), project_options, dn_options

        # Apply filters
        filtered_data = data.copy()

        # Project filter
        if project_filter:
            filtered_data = [row for row in filtered_data if row.get("project_id") == project_filter]

        # DN filter
        if dn_filter:
            filtered_data = [row for row in filtered_data if row.get("dn") == dn_filter]

        # Status filter
        if status_filter and status_filter != "all":
            filtered_data = [row for row in filtered_data if row.get("status") == status_filter]

        # Search filter (search in PD#, Description, Notes)
        if search_filter:
            search_lower = search_filter.lower()
            filtered_data = [
                row for row in filtered_data
                if search_lower in row.get("sample_id", "").lower()
                or search_lower in row.get("description", "").lower()
                or search_lower in row.get("notes", "").lower()
            ]

        # Create table with View buttons
        table = create_pd_samples_table_with_buttons(filtered_data)

        return table, project_options, dn_options

