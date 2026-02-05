"""
Chart-related callbacks for the Molecule Stability Dashboard
"""
import dash
from dash import Output, Input, State
import pandas as pd

from ..charts import create_enhanced_gantt_chart


def register_chart_callbacks(app):
    """Register all chart-related callbacks."""

    @app.callback(
        Output('gantt-chart', 'figure'),
        [Input('molecules-data-store', 'data'),
         Input('gantt-sort-order', 'data')]
    )
    def update_gantt_chart(data_store, sort_order):
        """Update the Gantt chart when data or sort order changes."""
        if not data_store:
            # Return empty figure if no data
            return {}

        # Convert stored data back to DataFrame
        df = pd.DataFrame(data_store)

        # Create the Gantt chart with current sort order
        sort_by = sort_order if sort_order else 'date'
        return create_enhanced_gantt_chart(df, sort_by=sort_by)

    @app.callback(
        [Output('gantt-sort-order', 'data'),
         Output('sort-date', 'active'),
         Output('sort-project-id', 'active')],
        [Input('sort-date', 'n_clicks'),
         Input('sort-project-id', 'n_clicks')],
        [State('gantt-sort-order', 'data')]
    )
    def update_sort_order(date_clicks, project_clicks, current_sort):
        """Update the sort order based on button clicks."""
        ctx = dash.callback_context

        if not ctx.triggered:
            return current_sort or 'date', True, False

        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]

        if trigger_id == 'sort-date':
            return 'date', True, False
        elif trigger_id == 'sort-project-id':
            return 'project_id', False, True

        # Default to date sorting
        return current_sort or 'date', current_sort == 'date', current_sort == 'project_id'
