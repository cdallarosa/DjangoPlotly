"""
Simplified SEC App Layout - Version 2
Modal-based configuration with side-by-side reference table
Supports both DataTable and Excel template modes
"""

from dash import html, dcc, dash_table
import plotly.graph_objects as go

# Layout for the simplified SEC app
app_layout = html.Div([
    # Data stores
    dcc.Store(id='table-data-store', data=[]),
    dcc.Store(id='id-type-store', data='result_id'),
    dcc.Store(id='plot-figures-store', data={}),
    dcc.Store(id='hmw-table-store', data=[]),
    dcc.Store(id='input-mode-store', data='datatable'),  # 'datatable' or 'excel'

    # Header section
    html.Div(
        style={
            'padding': '20px',
            'backgroundColor': '#ffffff',
            'borderBottom': '2px solid #e3e6ea',
            'boxShadow': '0 2px 8px rgba(0,0,0,0.08)',
            'display': 'flex',
            'justifyContent': 'space-between',
            'alignItems': 'center'
        },
        children=[
            html.Div([
                html.H2("SEC Plotting Tool", style={
                    'margin': '0 0 5px 0',
                    'color': '#2563eb',
                    'fontSize': '28px',
                    'fontWeight': '700'
                }),
                html.P("Configure and generate individual SEC plots", style={
                    'margin': '0',
                    'color': '#6b7280',
                    'fontSize': '14px'
                })
            ]),
            html.Button([
                html.Span("⚙️ ", style={'marginRight': '8px'}),
                "Configure Samples"
            ], id='open-config-modal-btn', style={
                'backgroundColor': '#2563eb',
                'color': 'white',
                'border': 'none',
                'padding': '14px 28px',
                'fontSize': '16px',
                'cursor': 'pointer',
                'borderRadius': '12px',
                'fontWeight': '700',
                'boxShadow': '0 4px 12px rgba(37, 99, 235, 0.3)'
            })
        ]
    ),
