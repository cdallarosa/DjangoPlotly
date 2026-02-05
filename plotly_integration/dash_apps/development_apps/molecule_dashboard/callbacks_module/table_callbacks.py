"""
Table-related callbacks for the Molecule Stability Dashboard
"""
import dash
from dash import html, Output, Input, State
import dash_bootstrap_components as dbc
import pandas as pd


def register_table_callbacks(app):
    """Register all table-related callbacks."""

    @app.callback(
        Output('molecules-table', 'data'),
        [Input('sort-priority', 'n_clicks'),
         Input('sort-stability', 'n_clicks'),
         Input('sort-stock', 'n_clicks'),
         Input('molecules-data-store', 'data')],
        prevent_initial_call=False
    )
    def update_table_sorting(priority_clicks, stability_clicks, stock_clicks, data_store):
        """Update table sorting based on button clicks."""
        ctx = dash.callback_context

        if not data_store:
            return []

        # Convert stored data back to DataFrame
        df = pd.DataFrame(data_store)

        # Determine which button was clicked
        if ctx.triggered:
            trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]

            if trigger_id == 'sort-priority':
                df = df.sort_values(['Priority', 'Weighted Score'], ascending=[True, False])
            elif trigger_id == 'sort-stability':
                # Custom sort order for stability
                stability_order = {'Unstable': 0, 'Borderline': 1, 'Not Tested': 2, 'Stable': 3}
                df['stability_rank'] = df['Plasma Stability'].map(stability_order)
                df = df.sort_values('stability_rank').drop('stability_rank', axis=1)
            elif trigger_id == 'sort-stock':
                df = df.sort_values('Stock Level', ascending=True)
        else:
            # Default sorting
            df = df.sort_values(['Priority', 'Weighted Score'], ascending=[True, False])

        # Drop columns that aren't displayed in the table
        display_df = df.drop(columns=[
            'Phase Dates', 'Image File', 'Weighted Score',
            'Unavailable Reason', 'Batch Count', 'Latest Batch',
            'Mechanism of Action', 'Start Date', 'Estimated Completion', 'Progress'
        ], errors='ignore')

        return display_df.to_dict('records')

    @app.callback(
        Output('critical-decisions', 'children'),
        [Input('molecules-data-store', 'data')]
    )
    def update_critical_decisions(data_store):
        """Update the critical decisions panel."""
        if not data_store:
            return dbc.Alert("No data available.", color="info")

        df = pd.DataFrame(data_store)

        critical_molecules = df[
            (df['Plasma Stability'] == 'Unstable') |
            (df['Decision Recommendation'] == 'CONSIDER CANCELLATION') |
            (df['Stock Level'] < 100)
        ].sort_values('Weighted Score', ascending=False)

        if len(critical_molecules) == 0:
            return dbc.Alert("No critical decisions required at this time.", color="success")

        cards = []
        for _, molecule in critical_molecules.iterrows():
            color = "danger" if molecule['Plasma Stability'] == 'Unstable' else "warning"

            card = dbc.Card([
                dbc.CardBody([
                    html.H6(f"{molecule['Molecule ID']} - {molecule['Description']}", className="card-title"),
                    html.P([
                        f"Priority: {molecule['Priority']} | ",
                        f"Stability: {molecule['Plasma Stability']} | ",
                        f"Stock: {molecule['Stock Level']} units"
                    ]),
                    dbc.Badge(molecule['Decision Recommendation'], color=color)
                ])
            ], color=color, outline=True, className="mb-2")

            cards.append(card)

        return cards
