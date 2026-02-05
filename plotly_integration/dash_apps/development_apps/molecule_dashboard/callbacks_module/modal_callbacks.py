"""
Modal-related callbacks for the Molecule Stability Dashboard
"""
from typing import Tuple, Any
import dash
from dash import html, Output, Input, State, dcc
import dash_bootstrap_components as dbc
import plotly.graph_objects as go

from ..data_generator import generate_analytical_data
from ..utils.helpers import (
    create_info_card_content, create_badge, get_stability_badge_color_name,
    get_badge_color_name
)


def register_modal_callbacks(app):
    """Register all modal-related callbacks."""

    @app.callback(
        [Output('image-modal', 'is_open'),
         Output('modal-image', 'src'),
         Output('modal-basic-info', 'children'),
         Output('modal-title', 'children')],
        [Input('molecules-table', 'active_cell'),
         Input('gantt-chart', 'clickData'),
         Input('close-modal', 'n_clicks')],
        [State('molecules-table', 'data'),
         State('image-modal', 'is_open'),
         State('current-molecule-store', 'data')]
    )
    def handle_modal(active_cell, click_data, close_clicks, table_data, is_open, current_molecule):
        """Handle opening and closing of the detail modal."""
        ctx = dash.callback_context

        if not ctx.triggered:
            return is_open, dash.no_update, dash.no_update, dash.no_update

        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]

        # Close modal
        if trigger_id == 'close-modal':
            return False, dash.no_update, dash.no_update, dash.no_update

        # Handle timeline click
        if trigger_id == 'gantt-chart' and click_data:
            result = _handle_gantt_click(click_data)
            if result:
                return result

        # Handle table click
        if trigger_id == 'molecules-table' and active_cell:
            result = _handle_table_click(active_cell, table_data)
            if result:
                return result

        return is_open, dash.no_update, dash.no_update, dash.no_update

    @app.callback(
        Output('current-molecule-store', 'data'),
        [Input('molecules-table', 'active_cell'),
         Input('gantt-chart', 'clickData')],
        [State('molecules-table', 'data')]
    )
    def update_current_molecule(active_cell, click_data, table_data):
        """Update the current molecule in the store."""
        ctx = dash.callback_context

        if not ctx.triggered:
            return dash.no_update

        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]

        # Handle timeline click
        if trigger_id == 'gantt-chart' and click_data:
            if 'points' in click_data and len(click_data['points']) > 0:
                point = click_data['points'][0]
                if 'customdata' in point and point['customdata']:
                    custom = point['customdata']
                    if isinstance(custom, dict):
                        return {
                            'id': custom.get('molecule_id', ''),
                            'description': custom.get('description', ''),
                            'phase': custom.get('phase', ''),
                            'priority': custom.get('priority', ''),
                            'stability': custom.get('stability', ''),
                            'stock': custom.get('stock', '')
                        }

        # Handle table click
        if trigger_id == 'molecules-table' and active_cell:
            if active_cell['column_id'] == 'Image':
                row_data = table_data[active_cell['row']]
                return {
                    'id': row_data['Molecule ID'],
                    'description': row_data['Description'],
                    'phase': row_data['Current Phase'],
                    'priority': row_data['Priority'],
                    'stability': row_data['Plasma Stability'],
                    'stock': row_data['Stock Level'],
                    'availability': row_data['Availability Status'],
                    'next_available': row_data['Next Available'],
                    'recommendation': row_data['Decision Recommendation']
                }

        return dash.no_update

    @app.callback(
        Output('modal-tab-content', 'children'),
        [Input('modal-tabs', 'active_tab'),
         Input('current-molecule-store', 'data')],
        prevent_initial_call=False  # Changed to False so data loads immediately
    )
    def update_tab_content(active_tab, molecule):
        """Update modal tab content based on selected tab."""
        if not molecule or not molecule.get('id'):
            return html.Div("No molecule selected")

        analytical_data = generate_analytical_data(molecule['id'], molecule['stability'])

        if active_tab == "cqa-tab":
            return _create_cqa_tab(analytical_data)
        elif active_tab == "plasma-tab":
            return _create_plasma_tab(analytical_data)
        elif active_tab == "methods-tab":
            return _create_methods_tab(analytical_data)
        elif active_tab == "batch-tab":
            return _create_batch_tab(analytical_data)
        elif active_tab == "formulation-tab":
            return _create_formulation_tab(analytical_data)

        return html.Div("Select a tab to view content")

    @app.callback(
        [Output("critical-decisions-collapse", "is_open"),
         Output("critical-decisions-icon", "className")],
        [Input("critical-decisions-toggle", "n_clicks")],
        [State("critical-decisions-collapse", "is_open")]
    )
    def toggle_critical_decisions(n_clicks, is_open):
        """Toggle the critical decisions panel."""
        if n_clicks:
            new_state = not is_open
            icon_class = "fas fa-chevron-down me-2" if new_state else "fas fa-chevron-right me-2"
            return new_state, icon_class
        return is_open, "fas fa-chevron-right me-2"


def _handle_gantt_click(click_data) -> Tuple[bool, str, Any, str]:
    """Handle click on Gantt chart."""
    if 'points' in click_data and len(click_data['points']) > 0:
        point = click_data['points'][0]

        if 'customdata' in point and point['customdata']:
            custom = point['customdata']
            if isinstance(custom, dict):
                image_url = custom.get('image_url', '')
                molecule_id = custom.get('molecule_id', '')
                description = custom.get('description', '')
                phase = custom.get('phase', '')
                priority = custom.get('priority', '')
                stability = custom.get('stability', '')
                stock = custom.get('stock', '')

                if image_url:
                    # Basic info display
                    basic_info = create_info_card_content({
                        'description': description,
                        'phase': phase,
                        'stock': stock,
                        'priority': priority,
                        'stability': stability,
                        'next_available': 'N/A'
                    })

                    return True, image_url, basic_info, f"Molecule Analysis: {molecule_id}"

    return None


def _handle_table_click(active_cell, table_data) -> Tuple[bool, str, Any, str]:
    """Handle click on table."""
    if active_cell['column_id'] == 'Image':
        row_data = table_data[active_cell['row']]
        image_text = row_data['Image']

        # Extract URL from markdown format: ![id](url)
        if 'http://fs2.systimmune.net/imgs/' in image_text:
            start = image_text.find('http://fs2.systimmune.net/imgs/')
            end = image_text.find(')', start)
            image_url = image_text[start:end]

            # Basic info display
            basic_info = create_info_card_content({
                'description': row_data['Description'],
                'phase': row_data['Current Phase'],
                'stock': row_data['Stock Level'],
                'priority': row_data['Priority'],
                'stability': row_data['Plasma Stability'],
                'next_available': row_data['Next Available'],
                'recommendation': row_data['Decision Recommendation']
            })

            return True, image_url, basic_info, f"Molecule Analysis: {row_data['Molecule ID']}"

    return None


def _create_cqa_tab(analytical_data) -> dbc.Card:
    """Create Critical Quality Attributes tab content."""
    cqa_rows = []
    for attr, data in analytical_data['CQA'].items():
        status_color = "success" if data['Status'] == 'Pass' else "danger"
        cqa_rows.append(
            html.Tr([
                html.Td(attr, className="fw-bold"),
                html.Td(f"{data['Value']}%"),
                html.Td(data['Specification']),
                html.Td([
                    dbc.Badge(data['Status'], color=status_color)
                ])
            ])
        )

    return dbc.Card([
        dbc.CardHeader("Critical Quality Attributes"),
        dbc.CardBody([
            dbc.Table([
                html.Thead([
                    html.Tr([
                        html.Th("Attribute"),
                        html.Th("Value"),
                        html.Th("Specification"),
                        html.Th("Status")
                    ])
                ]),
                html.Tbody(cqa_rows)
            ], striped=True, hover=True)
        ])
    ])


def _create_plasma_tab(analytical_data) -> dbc.Card:
    """Create Plasma Stability tab content."""
    plasma_data = analytical_data['Plasma']

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=plasma_data['Timepoints'],
        y=plasma_data['Remaining_Activity'],
        mode='lines+markers',
        name='Remaining Activity',
        line=dict(color='#1f77b4', width=3),
        marker=dict(size=8)
    ))

    fig.update_layout(
        title=f"Plasma Stability Profile (Half-life: {plasma_data['Half_Life']})",
        xaxis_title="Time",
        yaxis_title="Remaining Activity (%)",
        height=400,
        showlegend=False
    )

    return dbc.Card([
        dbc.CardHeader("Plasma Stability Results"),
        dbc.CardBody([
            dcc.Graph(figure=fig),
            html.Hr(),
            html.H6("Degradation Products Detected:"),
            html.Ul([
                html.Li(product) for product in plasma_data['Degradation_Products']
            ])
        ])
    ])


def _create_methods_tab(analytical_data) -> dbc.Card:
    """Create Analytical Methods tab content."""
    method_cards = []
    for method, params in analytical_data['Methods'].items():
        param_items = []
        for param, value in params.items():
            param_items.append(html.Li(f"{param.replace('_', ' ')}: {value}"))

        method_cards.append(
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader(method),
                    dbc.CardBody([
                        html.Ul(param_items)
                    ])
                ])
            ], width=4)
        )

    return dbc.Card([
        dbc.CardHeader("Analytical Methods"),
        dbc.CardBody([
            dbc.Row(method_cards)
        ])
    ])


def _create_batch_tab(analytical_data) -> dbc.Card:
    """Create Batch Analysis tab content."""
    batch_rows = []
    for batch in analytical_data['Batches']['Recent_Batches']:
        quality_color = "success" if batch['Quality'] == 'Pass' else "warning" if batch['Quality'] == 'Conditional' else "danger"
        batch_rows.append(
            html.Tr([
                html.Td(batch['Batch']),
                html.Td(batch['Date']),
                html.Td(batch['Yield']),
                html.Td([
                    dbc.Badge(batch['Quality'], color=quality_color)
                ])
            ])
        )

    return dbc.Card([
        dbc.CardHeader("Batch Analysis History"),
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    html.H6("Summary Statistics"),
                    html.P(f"Average Yield: {analytical_data['Batches']['Average_Yield']}"),
                    html.P(f"Trend: {analytical_data['Batches']['Trend']}")
                ], width=4),
                dbc.Col([
                    dbc.Table([
                        html.Thead([
                            html.Tr([
                                html.Th("Batch ID"),
                                html.Th("Date"),
                                html.Th("Yield"),
                                html.Th("Quality")
                            ])
                        ]),
                        html.Tbody(batch_rows)
                    ], striped=True, hover=True)
                ], width=8)
            ])
        ])
    ])


def _create_formulation_tab(analytical_data) -> dbc.Card:
    """Create Formulation tab content."""
    formulation = analytical_data['Formulation']

    return dbc.Card([
        dbc.CardHeader("Formulation Details"),
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    html.H6("Buffer System"),
                    html.P(formulation['Buffer_System']),
                    html.H6("Concentration"),
                    html.P(formulation['Concentration']),
                    html.H6("pH Target"),
                    html.P(str(formulation['pH_Target']))
                ], width=6),
                dbc.Col([
                    html.H6("Excipients"),
                    html.Ul([
                        html.Li(exc) for exc in formulation['Excipients']
                    ]),
                    html.H6("Osmolality"),
                    html.P(formulation['Osmolality'])
                ], width=6)
            ])
        ])
    ])
