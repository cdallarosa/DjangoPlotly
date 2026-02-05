"""
Comparison-related callbacks for the Molecule Stability Dashboard
"""
from typing import Tuple, Any
import dash
from dash import html, Output, Input, State
import dash_bootstrap_components as dbc

from ..data_generator import generate_analytical_data


def register_comparison_callbacks(app):
    """Register all comparison-related callbacks."""

    @app.callback(
        Output('comparison-store', 'data'),
        [Input('add-to-compare', 'n_clicks'),
         Input('clear-compare', 'n_clicks')],
        [State('current-molecule-store', 'data'),
         State('comparison-store', 'data')],
        prevent_initial_call=True
    )
    def update_comparison_store(add_clicks, clear_clicks, current_molecule, comparison_data):
        """Update the comparison store with selected molecules."""
        ctx = dash.callback_context
        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]

        if trigger_id == 'clear-compare':
            return []
        elif trigger_id == 'add-to-compare' and current_molecule:
            molecule_id = current_molecule.get('id')
            if molecule_id and molecule_id not in [m.get('id') for m in comparison_data]:
                comparison_data.append(current_molecule.copy())
                return comparison_data

        return dash.no_update

    @app.callback(
        [Output('selected-molecules-display', 'children'),
         Output('view-compare', 'disabled')],
        [Input('comparison-store', 'data')]
    )
    def update_comparison_display(comparison_data):
        """Update the display of selected molecules for comparison."""
        if comparison_data and len(comparison_data) > 0:
            display = html.Div([
                html.Small("Selected for comparison: "),
                html.Div([
                    dbc.Badge(f"{m.get('id', 'Unknown')}", color="info", className="me-1")
                    for m in comparison_data
                ])
            ])
            return display, len(comparison_data) < 2
        else:
            return html.Div(), True

    @app.callback(
        [Output('comparison-modal', 'is_open'),
         Output('comparison-content', 'children')],
        [Input('view-compare', 'n_clicks'),
         Input('close-comparison', 'n_clicks')],
        [State('comparison-modal', 'is_open'),
         State('comparison-store', 'data')],
        prevent_initial_call=True
    )
    def handle_comparison_modal(view_clicks, close_clicks, is_open, comparison_data):
        """Handle the comparison modal."""
        ctx = dash.callback_context
        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]

        if trigger_id == 'close-comparison':
            return False, dash.no_update

        if trigger_id == 'view-compare' and comparison_data and len(comparison_data) >= 2:
            # Generate comparison content
            comparison_content = _generate_comparison_content(comparison_data)
            return True, comparison_content

        return is_open, dash.no_update


def _generate_comparison_content(comparison_molecules):
    """Generate content for molecule comparison."""
    comparison_content = []

    # Comparison table for basic info
    basic_rows = []
    for molecule in comparison_molecules:
        basic_rows.append(
            html.Tr([
                html.Td(molecule.get('id', 'N/A')),
                html.Td(molecule.get('description', 'N/A')),
                html.Td(molecule.get('phase', 'N/A')),
                html.Td(molecule.get('priority', 'N/A')),
                html.Td(molecule.get('stability', 'N/A')),
                html.Td(f"{molecule.get('stock', 'N/A')} units")
            ])
        )

    comparison_content.append(
        dbc.Card([
            dbc.CardHeader("Basic Comparison"),
            dbc.CardBody([
                dbc.Table([
                    html.Thead([
                        html.Tr([
                            html.Th("Molecule ID"),
                            html.Th("Description"),
                            html.Th("Phase"),
                            html.Th("Priority"),
                            html.Th("Stability"),
                            html.Th("Stock")
                        ])
                    ]),
                    html.Tbody(basic_rows)
                ], striped=True, hover=True)
            ])
        ], className="mb-3")
    )

    # CQA Comparison
    cqa_comparison = []
    for molecule in comparison_molecules:
        data = generate_analytical_data(molecule.get('id', ''), molecule.get('stability', 'Not Tested'))
        cqa_row = [html.Td(molecule.get('id', 'N/A'))]
        for attr in ['Purity', 'Potency', 'Aggregation']:
            value = data['CQA'][attr]['Value']
            status = data['CQA'][attr]['Status']
            color = "success" if status == 'Pass' else "danger"
            cqa_row.append(html.Td([
                f"{value}% ",
                dbc.Badge(status, color=color, className="badge-sm")
            ]))
        cqa_comparison.append(html.Tr(cqa_row))

    comparison_content.append(
        dbc.Card([
            dbc.CardHeader("Critical Quality Attributes Comparison"),
            dbc.CardBody([
                dbc.Table([
                    html.Thead([
                        html.Tr([
                            html.Th("Molecule"),
                            html.Th("Purity"),
                            html.Th("Potency"),
                            html.Th("Aggregation")
                        ])
                    ]),
                    html.Tbody(cqa_comparison)
                ], striped=True, hover=True)
            ])
        ])
    )

    return comparison_content
