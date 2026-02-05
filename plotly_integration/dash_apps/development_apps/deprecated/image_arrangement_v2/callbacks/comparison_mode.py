"""
Comparison Mode Callbacks
Handles switching between grid and comparison views
"""

from dash import callback, Input, Output, State, html, ALL, no_update
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc

from ..components.image_display import create_comparison_view, create_alternative_comparison_view
from ..utils.layout_helpers import filter_images_by_selection, get_image_url


def register_callbacks(app):
    """Register comparison mode callbacks"""

    @app.callback(
        [Output('standard-project-selector', 'style'),
         Output('standard-project-dropdown', 'options')],
        [Input('view-mode-radio', 'value'),
         Input('table-data-store', 'data')],
        prevent_initial_call=False
    )
    def update_project_selector(view_mode, table_data):
        """
        Show/hide project selector and populate options based on view mode

        Args:
            view_mode: Current view mode
            table_data: Current table data

        Returns:
            Tuple of (style, options)
        """
        if view_mode == 'comparison':
            # Get unique projects from table
            if table_data:
                projects = list(set(row.get('project_id') for row in table_data if row.get('project_id')))
                options = [{'label': proj, 'value': proj} for proj in sorted(projects)]
                return {'display': 'block'}, options
            return {'display': 'block'}, []
        return {'display': 'none'}, []

    @app.callback(
        Output('image-display-content', 'children', allow_duplicate=True),
        [Input('view-mode-radio', 'value'),
         Input('standard-project-dropdown', 'value'),
         Input('generate-layout-btn', 'n_clicks')],
        [State('table-data-store', 'data')],
        prevent_initial_call=True
    )
    def update_view_based_on_mode(view_mode, standard_project, gen_clicks, table_data):
        """
        Update display based on view mode

        Args:
            view_mode: Current view mode (standard or comparison)
            standard_project: Selected standard project ID
            gen_clicks: Generate button clicks
            table_data: Current table data

        Returns:
            Updated display content
        """
        from dash import callback_context

        if not callback_context.triggered:
            raise PreventUpdate

        if not table_data:
            raise PreventUpdate

        # Standard layout is handled by image_generation callback
        if view_mode == 'standard':
            raise PreventUpdate

        # Alternative comparison mode
        if view_mode == 'comparison':
            if not standard_project:
                return html.Div([
                    html.I(className="fas fa-info-circle fa-2x text-info mb-3"),
                    html.P("Please select a standard project from the dropdown above.",
                           className="text-muted")
                ], className='text-center py-5')

            # Group images by project
            standard_images = []
            alternative_projects = {}

            for row in table_data:
                project_id = row.get('project_id')
                row_with_url = row.copy()
                row_with_url['image_url'] = get_image_url(row['molecule_id'])

                if project_id == standard_project:
                    standard_images.append(row_with_url)
                else:
                    if project_id not in alternative_projects:
                        alternative_projects[project_id] = []
                    alternative_projects[project_id].append(row_with_url)

            return create_alternative_comparison_view(standard_images, alternative_projects)

        return no_update
