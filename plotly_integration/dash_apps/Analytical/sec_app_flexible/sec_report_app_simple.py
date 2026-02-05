"""
Simplified SEC Reporting App
Table-based configuration for generating individual SEC plots
"""

from django_plotly_dash import DjangoDash
from dash import callback, Input, Output, State, no_update, html, dcc
from dash.exceptions import PreventUpdate
from collections import defaultdict
import plotly.graph_objects as go
import pandas as pd
import io

from .layout.layout_simple import app_layout
from plotly_integration.models import SampleMetadata, TimeSeriesData

# Create the Dash app
app = DjangoDash("SecReportAppSimple")
app.layout = app_layout


# ==================== TABLE MANAGEMENT CALLBACKS ====================

def get_sample_data():
    """Get sample data for demonstration"""
    return [
        {'project_id': 'P12345', 'sample_result_id': 'FD-001-123', 'label': 'Day 0', 'plot_number': 1},
        {'project_id': 'P12345', 'sample_result_id': 'FD-001-124', 'label': 'Day 0', 'plot_number': 1},
        {'project_id': 'P12345', 'sample_result_id': 'FD-001-125', 'label': 'Day 1', 'plot_number': 2},
        {'project_id': 'P12345', 'sample_result_id': 'FD-001-126', 'label': 'Day 2', 'plot_number': 2},
        {'project_id': 'P12345', 'sample_result_id': 'FD-001-127', 'label': 'Day 3', 'plot_number': 2}
    ]


@app.callback(
    [Output('config-table', 'data'),
     Output('table-alert', 'children'),
     Output('table-alert', 'style')],
    [Input('add-row-btn', 'n_clicks'),
     Input('load-sample-btn', 'n_clicks'),
     Input('clear-table-btn', 'n_clicks')],
    [State('config-table', 'data')],
    prevent_initial_call=True
)
def manage_table_rows(add_clicks, load_clicks, clear_clicks, current_data):
    """Handle adding rows, loading sample data, and clearing the table"""
    from dash import callback_context

    if not callback_context.triggered:
        raise PreventUpdate

    button_id = callback_context.triggered[0]['prop_id'].split('.')[0]

    alert_style_hidden = {
        'padding': '12px', 'borderRadius': '8px', 'marginBottom': '16px',
        'display': 'none', 'fontSize': '14px', 'fontWeight': '500'
    }

    alert_style_success = {
        **alert_style_hidden, 'display': 'block',
        'backgroundColor': '#d1fae5', 'color': '#065f46', 'border': '1px solid #10b981'
    }

    alert_style_warning = {
        **alert_style_hidden, 'display': 'block',
        'backgroundColor': '#fef3c7', 'color': '#92400e', 'border': '1px solid #f59e0b'
    }

    if button_id == 'add-row-btn':
        new_row = {'project_id': '', 'sample_result_id': '', 'label': '', 'plot_number': 1}
        new_data = (current_data or []) + [new_row]
        return new_data, "✓ New row added successfully", alert_style_success
    elif button_id == 'load-sample-btn':
        return get_sample_data(), "✓ Sample data loaded successfully", alert_style_success
    elif button_id == 'clear-table-btn':
        return [], "⚠ Table cleared", alert_style_warning

    return no_update, no_update, no_update


@app.callback(
    Output('id-type-store', 'data'),
    Input('id-type-dropdown', 'value'),
    prevent_initial_call=False
)
def update_id_type(id_type):
    """Update the ID type store when dropdown changes"""
    return id_type


@app.callback(
    Output('table-data-store', 'data'),
    Input('config-table', 'data'),
    prevent_initial_call=False
)
def update_table_store(table_data):
    """Update table data store when table changes"""
    return table_data or []


# ==================== PLOTTING CALLBACKS ====================

@app.callback(
    Output('manual-scaling-inputs', 'style'),
    Input('manual-scaling-checkbox', 'value'),
    prevent_initial_call=False
)
def toggle_manual_scaling_inputs(checkbox_value):
    """Show/hide manual scaling inputs based on checkbox"""
    if checkbox_value and 'enable_manual_scaling' in checkbox_value:
        return {'display': 'block'}
    return {'display': 'none'}


def fetch_time_series_data(id_value, id_type, channels):
    """Fetch time series data for a given ID"""
    try:
        if id_type == 'result_id':
            sample = SampleMetadata.objects.filter(result_id=id_value).first()
        else:
            sample = SampleMetadata.objects.filter(sample_name=id_value).first()

        if not sample:
            print(f"⚠️ No sample found for {id_type}={id_value}")
            return None, None

        time_series = TimeSeriesData.objects.filter(result_id=sample.injection_id)
        df = pd.DataFrame(list(time_series.values()))

        if df.empty:
            print(f"⚠️ No time series data found for sample {sample.sample_name}")
            return None, None

        return sample, df
    except Exception as e:
        print(f"❌ Error fetching data for {id_value}: {e}")
        return None, None


def create_plot_figure(samples_data, project_id, plot_number, channels, manual_scaling_enabled=False,
                       x_min=None, x_max=None, y_min=None, y_max=None):
    """Create a single plot figure for a group of samples"""
    fig = go.Figure()

    colors = ['#2563eb', '#059669', '#dc2626', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4']

    for idx, (label, sample, df) in enumerate(samples_data):
        color = colors[idx % len(colors)]

        for channel in channels:
            if channel in df.columns:
                trace_name = f"{label}" if label else sample.sample_name

                fig.add_trace(go.Scatter(
                    x=df['time'], y=df[channel], mode='lines', name=trace_name,
                    line=dict(color=color, width=2),
                    hovertemplate=f'<b>{trace_name}</b><br>Time: %{{x:.2f}} min<br>UV280: %{{y:.2f}}<extra></extra>'
                ))

    fig.update_layout(
        title={'text': f"{project_id} - Plot {plot_number}", 'x': 0.5, 'xanchor': 'center',
               'font': {'size': 20, 'weight': 'bold', 'color': '#2563eb'}},
        xaxis_title="Time (minutes)", yaxis_title="UV280",
        template='plotly_white', height=600, showlegend=True,
        legend=dict(orientation="v", yanchor="top", y=1, xanchor="left", x=1.02,
                    bgcolor="rgba(255, 255, 255, 0.8)", bordercolor="#e5e7eb", borderwidth=1),
        hovermode='closest', plot_bgcolor='white',
        margin=dict(l=60, r=150, t=80, b=60)
    )

    if manual_scaling_enabled:
        if x_min is not None and x_max is not None:
            fig.update_xaxes(range=[x_min, x_max])
        if y_min is not None and y_max is not None:
            fig.update_yaxes(range=[y_min, y_max])

    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb', zeroline=True)
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb', zeroline=True)

    return fig


@app.callback(
    Output('plots-container', 'children'),
    Input('generate-plots-btn', 'n_clicks'),
    [State('config-table', 'data'),
     State('id-type-store', 'data'),
     State('channel-checklist', 'value'),
     State('manual-scaling-checkbox', 'value'),
     State('x-min-input', 'value'),
     State('x-max-input', 'value'),
     State('y-min-input', 'value'),
     State('y-max-input', 'value')],
    prevent_initial_call=True
)
def generate_plots(n_clicks, table_data, id_type, selected_channels, manual_scaling_checkbox,
                   x_min, x_max, y_min, y_max):
    """Generate separate plots for each Plot # group"""
    if not table_data:
        return [html.Div(
            style={'backgroundColor': 'white', 'borderRadius': '16px', 'padding': '24px',
                   'boxShadow': '0 4px 12px rgba(0,0,0,0.08)', 'textAlign': 'center'},
            children=[html.P("⚠️ No data configured. Please add rows to the configuration table.",
                           style={'color': '#dc2626', 'fontSize': '14px', 'margin': '40px 0'})]
        )]

    plot_groups = defaultdict(list)

    for row in table_data:
        project_id = row.get('project_id', '')
        id_value = row.get('sample_result_id', '')
        label = row.get('label', '')
        plot_number = row.get('plot_number', 1)

        if not id_value:
            continue

        sample, df = fetch_time_series_data(id_value, id_type, selected_channels or ['channel_1'])

        if sample and df is not None:
            plot_groups[plot_number].append({
                'project_id': project_id, 'label': label, 'sample': sample, 'df': df
            })

    if not plot_groups:
        return [html.Div(
            style={'backgroundColor': 'white', 'borderRadius': '16px', 'padding': '24px',
                   'boxShadow': '0 4px 12px rgba(0,0,0,0.08)', 'textAlign': 'center'},
            children=[html.P("❌ No valid samples found. Please check your Sample/Result IDs.",
                           style={'color': '#dc2626', 'fontSize': '14px', 'margin': '40px 0'})]
        )]

    manual_scaling_enabled = manual_scaling_checkbox and 'enable_manual_scaling' in manual_scaling_checkbox

    plot_components = []

    for plot_number in sorted(plot_groups.keys()):
        group_data = plot_groups[plot_number]
        project_id = group_data[0]['project_id'] or 'Unknown Project'
        samples_data = [(item['label'], item['sample'], item['df']) for item in group_data]

        fig = create_plot_figure(samples_data, project_id, plot_number,
                                selected_channels or ['channel_1'],
                                manual_scaling_enabled=manual_scaling_enabled,
                                x_min=x_min, x_max=x_max, y_min=y_min, y_max=y_max)

        plot_container = html.Div(
            style={'backgroundColor': 'white', 'borderRadius': '16px', 'padding': '24px',
                   'boxShadow': '0 4px 12px rgba(0,0,0,0.08)', 'marginBottom': '24px'},
            children=[
                dcc.Graph(
                    id={'type': 'plot-graph', 'index': plot_number},
                    figure=fig,
                    config={
                        'toImageButtonOptions': {
                            'filename': f'{project_id}_plot_{plot_number}',
                            'format': 'png', 'scale': 2, 'width': 1200, 'height': 600
                        },
                        'displayModeBar': True, 'displaylogo': False,
                        'modeBarButtonsToRemove': ['pan2d', 'lasso2d', 'select2d']
                    }
                )
            ]
        )

        plot_components.append(plot_container)

    return plot_components if plot_components else [html.Div(
        style={'backgroundColor': 'white', 'borderRadius': '16px', 'padding': '24px',
               'boxShadow': '0 4px 12px rgba(0,0,0,0.08)', 'textAlign': 'center'},
        children=[html.P("No plots generated. Please check your configuration.",
                       style={'color': '#6b7280', 'fontSize': '14px', 'margin': '40px 0'})]
    )]


# ==================== EXPORT CALLBACKS ====================

@app.callback(
    Output('download-table-data', 'data'),
    Input('export-table-btn', 'n_clicks'),
    State('config-table', 'data'),
    prevent_initial_call=True
)
def export_table_data(n_clicks, table_data):
    """Export configuration table data to Excel"""
    if not table_data:
        raise PreventUpdate

    df = pd.DataFrame(table_data)
    output = io.BytesIO()

    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Configuration', index=False)

    output.seek(0)

    return {
        'content': output.getvalue(),
        'filename': 'sec_plot_configuration.xlsx',
        'type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    }


print("✅ Simplified SEC Report App initialized successfully")
