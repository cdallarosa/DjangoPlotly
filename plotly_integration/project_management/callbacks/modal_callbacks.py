"""
Modal callbacks for Project Management Dashboard

Handles all modal interactions including:
- Opening/closing modals
- Loading project details
- Updating stock levels
"""
from dash import Input, Output, State, html, callback_context, no_update
import dash_bootstrap_components as dbc
from plotly_integration.project_management.utils.data_helpers import (
    get_project_by_id, get_all_projects, update_stock_levels,
    get_project_decision_history
)


def register_modal_callbacks(app):
    """
    Register all modal-related callbacks.

    Args:
        app: Dash app instance
    """

    @app.callback(
        [
            Output('project-detail-modal', 'is_open'),
            Output('project-detail-store', 'data'),
            Output('project-detail-modal-title', 'children'),
        ],
        [
            Input('projects-table', 'active_cell'),
            Input('gantt-chart', 'clickData'),
            Input('project-detail-close', 'n_clicks'),
        ],
        [
            State('projects-table', 'data'),
            State('project-detail-modal', 'is_open'),
        ],
        prevent_initial_call=True
    )
    def toggle_project_detail_modal(active_cell, click_data, close_clicks, table_data, is_open):
        """
        Open/close project detail modal when clicking on images or close button.
        """
        ctx = callback_context
        if not ctx.triggered:
            return no_update, no_update, no_update

        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]

        # Close modal
        if trigger_id == 'project-detail-close':
            return False, None, "Project Details"

        # Open from table image click
        if trigger_id == 'projects-table' and active_cell:
            # Check if clicked on image column
            col_id = active_cell['column_id']
            if col_id == 'image':
                row_index = active_cell['row']
                if row_index < len(table_data):
                    project_data = table_data[row_index]
                    molecule_id = project_data.get('molecule_id')
                    title = f"Project Details: {molecule_id}"
                    return True, project_data, title

        # Open from Gantt chart click
        if trigger_id == 'gantt-chart' and click_data:
            # Extract customdata from click
            if 'points' in click_data and len(click_data['points']) > 0:
                point = click_data['points'][0]
                if 'customdata' in point and point['customdata']:
                    custom = point['customdata'][0]
                    if isinstance(custom, dict):
                        molecule_id = custom.get('molecule_id')
                        # Get full project data
                        all_projects = get_all_projects()
                        project_data = next((p for p in all_projects if p['molecule_id'] == molecule_id), None)
                        if project_data:
                            title = f"Project Details: {molecule_id}"
                            return True, project_data, title

        return no_update, no_update, no_update


    @app.callback(
        [
            Output('project-detail-image', 'src'),
            Output('project-detail-basic-info', 'children'),
            Output('project-detail-timeline', 'children'),
            Output('project-detail-stock-info', 'children'),
            Output('project-detail-metrics', 'children'),
            Output('stock-concentration-input', 'value'),
            Output('stock-volume-input', 'value'),
            Output('stock-location-input', 'value'),
        ],
        Input('project-detail-store', 'data'),
        prevent_initial_call=True
    )
    def populate_project_detail_modal(project_data):
        """
        Populate modal with project details when opened.
        """
        if not project_data:
            return no_update, no_update, no_update, no_update, no_update, no_update, no_update, no_update

        molecule_id = project_data.get('molecule_id', '')
        image_url = project_data.get('image_url', '')

        # Basic Info Section
        basic_info = dbc.Row([
            dbc.Col([
                html.Div([
                    html.Strong("Molecule ID: "),
                    html.Span(molecule_id, className="ms-2")
                ], className="mb-2"),
                html.Div([
                    html.Strong("Priority: "),
                    dbc.Badge(
                        f"Priority {project_data.get('priority_set', 'N/A')}",
                        color="primary" if project_data.get('priority_set') == 1 else "secondary",
                        className="ms-2"
                    )
                ], className="mb-2"),
                html.Div([
                    html.Strong("Status: "),
                    dbc.Badge(
                        project_data.get('status', 'Unknown'),
                        color=get_status_color(project_data.get('status')),
                        className="ms-2"
                    )
                ], className="mb-2"),
            ], md=6),
            dbc.Col([
                html.Div([
                    html.Strong("Assigned To: "),
                    html.Span(project_data.get('assigned_to', 'Unassigned'), className="ms-2")
                ], className="mb-2"),
                html.Div([
                    html.Strong("Created By: "),
                    html.Span(project_data.get('created_by', 'Unknown'), className="ms-2")
                ], className="mb-2"),
                html.Div([
                    html.Strong("Lead Time: "),
                    html.Span(f"{project_data.get('lead_time', 'N/A')} days", className="ms-2")
                ], className="mb-2"),
            ], md=6),
        ])

        # Timeline Section
        timeline = html.Div([
            dbc.Row([
                dbc.Col([
                    html.Div([
                        html.I(className="bi bi-calendar-event me-2 text-primary"),
                        html.Strong("Creation Date:"),
                        html.Span(f" {project_data.get('creation_date', 'N/A')}", className="ms-2")
                    ], className="mb-2"),
                ], md=4),
                dbc.Col([
                    html.Div([
                        html.I(className="bi bi-calendar-check me-2 text-success"),
                        html.Strong("Cloning Finish:"),
                        html.Span(f" {project_data.get('cloning_finish_date', 'N/A')}", className="ms-2")
                    ], className="mb-2"),
                ], md=4),
                dbc.Col([
                    html.Div([
                        html.I(className="bi bi-calendar-check me-2 text-info"),
                        html.Strong("Purification Finish:"),
                        html.Span(f" {project_data.get('purification_finish_date', 'N/A')}", className="ms-2")
                    ], className="mb-2"),
                ], md=4),
            ])
        ])

        # Stock Info Section
        stock_status = project_data.get('stock_status', 'Unknown')
        stock_color = get_stock_status_color(stock_status)

        stock_info = html.Div([
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4(
                                f"{project_data.get('current_concentration', 'N/A')}",
                                className="mb-0"
                            ),
                            html.Small("mg/mL", className="text-muted")
                        ], className="text-center")
                    ], color="light")
                ], md=3),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4(
                                f"{project_data.get('current_volume', 'N/A')}",
                                className="mb-0"
                            ),
                            html.Small("mL", className="text-muted")
                        ], className="text-center")
                    ], color="light")
                ], md=3),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            dbc.Badge(
                                stock_status,
                                color=stock_color,
                                className="fs-6"
                            )
                        ], className="text-center")
                    ], color="light")
                ], md=3),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.Div([
                                html.I(className="bi bi-geo-alt me-2"),
                                html.Span(project_data.get('stock_location', 'Not specified'))
                            ])
                        ], className="text-center")
                    ], color="light")
                ], md=3),
            ], className="mb-3"),

            html.Hr(),

            html.Div([
                html.Small([
                    html.I(className="bi bi-clock-history me-2"),
                    f"Last updated: {project_data.get('last_volume_update', 'Never')}",
                    f" by {project_data.get('last_updated_by', 'Unknown')}" if project_data.get('last_updated_by') else ""
                ], className="text-muted")
            ])
        ])

        # Metrics Section
        metrics = dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("Weighted Score", className="mb-2"),
                        html.H3(
                            f"{project_data.get('weighted_score', 0):.1f}",
                            className="mb-0 text-primary"
                        )
                    ])
                ], className="shadow-sm mb-3")
            ], md=4),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("On-Time Score", className="mb-2"),
                        html.H3(
                            f"{project_data.get('on_time_score', 0):.1f}",
                            className="mb-0 text-success"
                        )
                    ])
                ], className="shadow-sm mb-3")
            ], md=4),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("Completion Score", className="mb-2"),
                        html.H3(
                            f"{project_data.get('completion_score', 0):.1f}",
                            className="mb-0 text-info"
                        )
                    ])
                ], className="shadow-sm mb-3")
            ], md=4),
        ])

        # Get current stock values for inputs
        current_conc = project_data.get('current_concentration')
        current_vol = project_data.get('current_volume')
        current_loc = project_data.get('stock_location', '')

        return (
            image_url,
            basic_info,
            timeline,
            stock_info,
            metrics,
            current_conc,
            current_vol,
            current_loc
        )


    @app.callback(
        [
            Output('project-detail-alert', 'children'),
            Output('projects-data-store', 'data', allow_duplicate=True),
        ],
        Input('update-stock-btn', 'n_clicks'),
        [
            State('project-detail-store', 'data'),
            State('stock-concentration-input', 'value'),
            State('stock-volume-input', 'value'),
            State('stock-location-input', 'value'),
            State('projects-data-store', 'data'),
        ],
        prevent_initial_call=True
    )
    def update_project_stock(n_clicks, project_data, concentration, volume, location, projects_data):
        """
        Update stock levels for a project.
        """
        if not n_clicks or not project_data:
            return no_update, no_update

        project_id = project_data.get('id')

        # Update stock levels in database
        success = update_stock_levels(
            project_id=project_id,
            concentration=concentration,
            volume=volume,
            location=location,
            updated_by_id=1  # TODO: Get actual user ID from session
        )

        if success:
            # Refresh projects data
            updated_projects = get_all_projects()

            alert = dbc.Alert(
                [
                    html.I(className="bi bi-check-circle me-2"),
                    f"Stock levels updated successfully for {project_data.get('molecule_id')}"
                ],
                color="success",
                dismissable=True,
                duration=4000
            )
            return alert, updated_projects
        else:
            alert = dbc.Alert(
                [
                    html.I(className="bi bi-exclamation-triangle me-2"),
                    "Failed to update stock levels. Please try again."
                ],
                color="danger",
                dismissable=True,
                duration=4000
            )
            return alert, no_update


def get_status_color(status):
    """Get Bootstrap color for status badge."""
    colors = {
        'Active': 'success',
        'On Hold': 'warning',
        'Cancelled': 'danger',
        'Completed': 'info',
    }
    return colors.get(status, 'secondary')


def get_stock_status_color(status):
    """Get Bootstrap color for stock status badge."""
    colors = {
        'Available': 'success',
        'Low Stock': 'warning',
        'Critical': 'danger',
        'Depleted': 'dark',
        'Unknown': 'secondary',
    }
    return colors.get(status, 'secondary')
