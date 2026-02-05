"""Callbacks for mode toggling between existing and new source materials."""
from dash import Input, Output, State
from dash.exceptions import PreventUpdate
from ..utils.data_helpers import (
    get_source_materials_by_project,
    get_source_material_by_id,
    format_sm_dropdown_label,
    get_all_project_ids
)


def register_mode_callbacks(app):
    """Register callbacks for project ID population."""

    @app.callback(
        Output("sm-gen-project-id", "options"),
        Input("sm-gen-project-id", "search_value"),
        prevent_initial_call=False
    )
    def populate_project_id_dropdown(search_value):
        """Populate project ID dropdown with existing projects (ordered by recent)."""
        project_ids = get_all_project_ids(order_by="recent")
        return [{"label": pid, "value": pid} for pid in project_ids]
