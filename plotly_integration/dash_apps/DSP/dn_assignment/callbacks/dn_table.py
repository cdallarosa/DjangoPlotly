"""Callbacks for DN table view, filtering, and loading."""
from dash import Input, Output, State, html, no_update
from dash.exceptions import PreventUpdate
from ..utils.data_helpers import get_all_dn_assignments
from ..components.tables import create_dn_table_with_buttons


def register_dn_table_callbacks(app):
    """Register callbacks for DN table functionality."""

    @app.callback(
        Output("dn-table-container", "children"),
        Output("dn-filter-project", "options"),
        Input("dn-main-tabs", "active_tab"),
        Input("dn-refresh-btn", "n_clicks"),
        Input("dn-filter-project", "value"),
        Input("dn-filter-status", "value"),
        Input("dn-filter-search", "value"),
        Input("edit-dn-save", "n_clicks"),
        Input("create-dn-save", "n_clicks"),
        prevent_initial_call=False
    )
    def load_and_filter_dn_table(active_tab, refresh, project_filter, status_filter, search_filter, edit_save, create_save):
        """Load and filter DN table data ONLY when DN Experiments tab is active."""
        from ..utils.data_helpers import normalize_project_id
        from datetime import datetime

        # Only load when DN Experiments tab is active
        if active_tab != "dn-experiments-tab":
            raise PreventUpdate

        # Get all data
        data = get_all_dn_assignments()

        if not data:
            return create_dn_table_with_buttons([]), []

        # Apply filters
        filtered_data = data

        # Project filter with normalization
        if project_filter:
            normalized_filter = normalize_project_id(project_filter)
            filtered_data = [
                row for row in filtered_data
                if normalize_project_id(row.get("project_id", "")) == normalized_filter
            ]

        # Status filter
        if status_filter and status_filter != "all":
            filtered_data = [row for row in filtered_data if row.get("status") == status_filter]

        # Search filter
        if search_filter:
            search_lower = search_filter.lower()
            filtered_data = [
                row for row in filtered_data
                if search_lower in str(row.get("dn", "")).lower()
                or search_lower in str(row.get("project_id", "")).lower()
                or search_lower in str(row.get("notes", "")).lower()
                or search_lower in str(row.get("scouting_details", "")).lower()
            ]

        # Get unique projects for filter dropdown, sorted by most recent
        project_dates = {}
        for row in data:
            proj = row.get("project_id", "")
            if proj:
                norm_proj = normalize_project_id(proj)
                date_str = row.get("date_created", "")
                try:
                    date = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
                    if norm_proj not in project_dates or date > project_dates[norm_proj]["date"]:
                        project_dates[norm_proj] = {"date": date, "display": proj}
                except:
                    if norm_proj not in project_dates:
                        project_dates[norm_proj] = {"date": datetime.min, "display": proj}

        # Sort by most recent first
        sorted_projects = sorted(
            project_dates.items(),
            key=lambda x: x[1]["date"],
            reverse=True
        )
        project_options = [{"label": item[1]["display"], "value": item[1]["display"]} for item in sorted_projects]

        # Create table with View buttons
        table = create_dn_table_with_buttons(filtered_data)

        return table, project_options

    @app.callback(
        Output("mass-balance-summary-container", "children"),
        Input("dn-main-tabs", "active_tab"),
        Input("edit-dn-save", "n_clicks"),
        Input("create-dn-save", "n_clicks"),
        prevent_initial_call=True
    )
    def load_mass_balance_tab(active_tab, edit_save, create_save):
        """Load mass balance data ONLY when Mass Balance tab is clicked."""
        from ..components.tables import create_mass_balance_summary

        # Only load when Mass Balance tab is active
        if active_tab != "mass-balance-tab":
            raise PreventUpdate

        # Get all data
        data = get_all_dn_assignments()

        # Create mass balance summary
        mass_balance = create_mass_balance_summary(data)

        return mass_balance
