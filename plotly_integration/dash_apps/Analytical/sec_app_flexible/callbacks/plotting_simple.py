"""
Plotting Callbacks for Simplified SEC App
Generates separate plots for each Plot # grouping
"""

import plotly.graph_objects as go
import pandas as pd
from dash import callback, Input, Output, State, html, dcc
from dash.exceptions import PreventUpdate
from collections import defaultdict

from plotly_integration.models import SampleMetadata, TimeSeriesData



def normalize_chromatogram(df, channels):
    """
    Normalize chromatogram data by total area under the curve (AUC)

    Args:
        df: DataFrame containing time series data
        channels: List of channel columns to normalize

    Returns:
        DataFrame: Normalized dataframe where each channel's values are divided by the total AUC
    """
    df_normalized = df.copy()

    print(f"\n" + "="*60)
    print(f">>> NORMALIZATION FUNCTION CALLED <<<")
    print(f"="*60)
    print(f"   DataFrame shape: {df_normalized.shape}")
    print(f"   Channels to normalize: {channels}")
    print(f"   Available columns: {list(df_normalized.columns)}")

    for channel in channels:
        if channel in df_normalized.columns:
            # Calculate total area under curve (sum of all values)
            total_auc = df_normalized[channel].sum()
            num_points = len(df_normalized[channel])

            # Get min/max before normalization
            before_min = df_normalized[channel].min()
            before_max = df_normalized[channel].max()
            before_mean = df_normalized[channel].mean()

            print(f"\n  >> Channel: {channel}")
            print(f"     Data points: {num_points}")
            print(f"     BEFORE normalization:")
            print(f"       - Min value:  {before_min:>15.6f}")
            print(f"       - Max value:  {before_max:>15.6f}")
            print(f"       - Mean value: {before_mean:>15.6f}")
            print(f"       - TOTAL PEAK AREA (sum): {total_auc:>15.2f} *** THIS IS THE KEY VALUE ***")

            # Normalize if total_auc is not zero
            if total_auc != 0:
                df_normalized[channel] = df_normalized[channel] / total_auc

                # Get min/max after normalization
                after_min = df_normalized[channel].min()
                after_max = df_normalized[channel].max()
                after_mean = df_normalized[channel].mean()
                after_sum = df_normalized[channel].sum()

                print(f"     AFTER normalization:")
                print(f"       - Min value:  {after_min:>15.8f}")
                print(f"       - Max value:  {after_max:>15.8f}")
                print(f"       - Mean value: {after_mean:>15.8f}")
                print(f"       - Sum (should be 1.0): {after_sum:>15.8f}")
                print(f"     >>> NORMALIZATION APPLIED SUCCESSFULLY <<<")
            else:
                print(f"     WARNING: Total AUC is zero, skipping normalization")
        else:
            print(f"\n  WARNING: Channel {channel} not found in dataframe columns!")

    print(f"="*60 + "\n")
    return df_normalized

@callback(
    Output('manual-scaling-inputs', 'style'),
    Input('manual-scaling-checkbox', 'value'),
    prevent_initial_call=False
)
def toggle_manual_scaling_inputs(checkbox_value):
    """
    Show/hide manual scaling inputs based on checkbox

    Args:
        checkbox_value: List of checked values

    Returns:
        dict: Style dict for manual scaling inputs container
    """
    if checkbox_value and 'enable_manual_scaling' in checkbox_value:
        return {'display': 'block'}
    return {'display': 'none'}


def fetch_time_series_data(id_value, id_type, channels):
    """
    Fetch time series data for a given ID

    Args:
        id_value: Sample ID or Result ID value
        id_type: 'result_id' or 'sample_id'
        channels: List of channels to fetch

    Returns:
        tuple: (sample_metadata, dataframe) or (None, None) if not found
    """
    try:
        if id_type == 'result_id':
            # Direct Result ID lookup
            sample = SampleMetadata.objects.filter(result_id=id_value).first()
        else:
            # Sample ID lookup (may return multiple, take first)
            sample = SampleMetadata.objects.filter(sample_name=id_value).first()

        if not sample:
            print(f"⚠️ No sample found for {id_type}={id_value}")
            return None, None

        # Fetch time series data using injection_id
        time_series = TimeSeriesData.objects.filter(result_id=sample.injection_id)
        df = pd.DataFrame(list(time_series.values()))

        if df.empty:
            print(f"⚠️ No time series data found for sample {sample.sample_name}")
            return None, None

        return sample, df

    except Exception as e:
        print(f"❌ Error fetching data for {id_value}: {e}")
        return None, None


def create_plot_figure(samples_data, project_id, plot_number, channels, normalize_enabled=False, manual_scaling_enabled=False,
                       x_min=None, x_max=None, y_min=None, y_max=None):
    """
    Create a single plot figure for a group of samples

    Args:
        samples_data: List of tuples (label, sample_metadata, dataframe)
        project_id: Project ID for the title
        plot_number: Plot number
        channels: List of channels to plot
        normalize_enabled: Whether to apply normalization
        manual_scaling_enabled: Whether to apply manual scaling
        x_min, x_max, y_min, y_max: Manual axis ranges

    Returns:
        plotly.graph_objects.Figure: The plot figure
    """
    print(f"\n📊 CREATE PLOT FIGURE - Plot #{plot_number}")
    print(f"  normalize_enabled: {normalize_enabled}")
    print(f"  Number of samples: {len(samples_data)}")

    fig = go.Figure()

    # Color palette for different samples
    colors = ['#2563eb', '#059669', '#dc2626', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4']

    for idx, (label, sample, df) in enumerate(samples_data):
        color = colors[idx % len(colors)]

        print(f"\n  Sample {idx+1}: {label or sample.sample_name}")

        # Apply normalization if enabled
        if normalize_enabled:
            print(f"    ✅ Applying normalization...")
            df = normalize_chromatogram(df, channels)
        else:
            print(f"    ⏭️ Skipping normalization (not enabled)")

        for channel in channels:
            if channel in df.columns:
                # Create trace with custom label
                trace_name = f"{label}" if label else sample.sample_name

                fig.add_trace(go.Scatter(
                    x=df['time'],
                    y=df[channel],
                    mode='lines',
                    name=trace_name,
                    line=dict(color=color, width=2),
                    hovertemplate=f'<b>{trace_name}</b><br>Time: %{{x:.2f}} min<br>UV280: %{{y:.2f}}<extra></extra>'
                ))

    # Determine Y-axis label based on normalization
    y_axis_label = "UV280 (Normalized)" if normalize_enabled else "UV280"

    # Apply styling
    fig.update_layout(
        title={
            'text': f"{project_id} - Plot {plot_number}",
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'weight': 'bold', 'color': '#2563eb'}
        },
        xaxis_title="Time (minutes)",
        yaxis_title=y_axis_label,
        template='plotly_white',
        height=600,
        showlegend=True,
        legend=dict(
            orientation="v",
            yanchor="top",
            y=1,
            xanchor="left",
            x=1.02,
            bgcolor="rgba(255, 255, 255, 0.8)",
            bordercolor="#e5e7eb",
            borderwidth=1
        ),
        hovermode='closest',
        plot_bgcolor='white',
        margin=dict(l=60, r=150, t=80, b=60)
    )

    # Apply manual scaling if enabled
    if manual_scaling_enabled:
        if x_min is not None and x_max is not None:
            fig.update_xaxes(range=[x_min, x_max])
        if y_min is not None and y_max is not None:
            fig.update_yaxes(range=[y_min, y_max])

    # Grid styling
    fig.update_xaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='#e5e7eb',
        zeroline=True
    )
    fig.update_yaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='#e5e7eb',
        zeroline=True
    )

    return fig


@callback(
    Output('plots-container', 'children'),
    Input('generate-plots-btn', 'n_clicks'),
    [State('config-table', 'data'),
     State('id-type-store', 'data'),
     State('channel-checklist', 'value'),
     State('normalize-checkbox', 'value'),
     State('manual-scaling-checkbox', 'value'),
     State('x-min-input', 'value'),
     State('x-max-input', 'value'),
     State('y-min-input', 'value'),
     State('y-max-input', 'value')],
    prevent_initial_call=True
)
def generate_plots(n_clicks, table_data, id_type, selected_channels, normalize_checkbox, manual_scaling_checkbox,
                   x_min, x_max, y_min, y_max):
    """
    Generate separate plots for each Plot # group

    Args:
        n_clicks: Number of times generate button was clicked
        table_data: Configuration table data
        id_type: 'result_id' or 'sample_id'
        selected_channels: List of selected channels
        normalize_checkbox: Normalization toggle
        manual_scaling_checkbox: Manual scaling toggle
        x_min, x_max, y_min, y_max: Manual axis ranges

    Returns:
        list: Dash components for plot display
    """
    print("\n" + "="*80)
    print("🚀 GENERATE_PLOTS CALLBACK TRIGGERED")
    print("="*80)
    print(f"📋 RAW PARAMETERS:")
    print(f"   n_clicks: {n_clicks}")
    print(f"   normalize_checkbox: {normalize_checkbox}")
    print(f"   normalize_checkbox TYPE: {type(normalize_checkbox)}")
    print(f"   manual_scaling_checkbox: {manual_scaling_checkbox}")
    print(f"   selected_channels: {selected_channels}")
    print(f"   Number of rows in table: {len(table_data) if table_data else 0}")
    print("="*80 + "\n")

    if not table_data:
        return [
            html.Div(
                style={
                    'backgroundColor': 'white',
                    'borderRadius': '16px',
                    'padding': '24px',
                    'boxShadow': '0 4px 12px rgba(0,0,0,0.08)',
                    'textAlign': 'center'
                },
                children=[
                    html.P("⚠️ No data configured. Please add rows to the configuration table.",
                           style={'color': '#dc2626', 'fontSize': '14px', 'margin': '40px 0'})
                ]
            )
        ]

    # Group samples by Plot #
    plot_groups = defaultdict(list)

    for row in table_data:
        project_id = row.get('project_id', '')
        id_value = row.get('sample_result_id', '')
        label = row.get('label', '')
        plot_number = row.get('plot_number', 1)

        if not id_value:
            continue

        # Fetch time series data
        sample, df = fetch_time_series_data(id_value, id_type, selected_channels or ['channel_1'])

        if sample and df is not None:
            plot_groups[plot_number].append({
                'project_id': project_id,
                'label': label,
                'sample': sample,
                'df': df
            })

    if not plot_groups:
        return [
            html.Div(
                style={
                    'backgroundColor': 'white',
                    'borderRadius': '16px',
                    'padding': '24px',
                    'boxShadow': '0 4px 12px rgba(0,0,0,0.08)',
                    'textAlign': 'center'
                },
                children=[
                    html.P("❌ No valid samples found. Please check your Sample/Result IDs.",
                           style={'color': '#dc2626', 'fontSize': '14px', 'margin': '40px 0'})
                ]
            )
        ]

    # Check if manual scaling is enabled
    manual_scaling_enabled = manual_scaling_checkbox and 'enable_manual_scaling' in manual_scaling_checkbox

    # Check if normalization is enabled
    normalize_enabled = normalize_checkbox and 'enable_normalization' in normalize_checkbox

    print(f"\n{'='*60}")
    print(f"🎯 GENERATE PLOTS DEBUG:")
    print(f"  normalize_checkbox value: {normalize_checkbox}")
    print(f"  normalize_enabled: {normalize_enabled}")
    print(f"  manual_scaling_enabled: {manual_scaling_enabled}")
    print(f"  Number of plot groups: {len(plot_groups)}")
    print(f"{'='*60}\n")

    # Create plot components
    plot_components = []

    for plot_number in sorted(plot_groups.keys()):
        group_data = plot_groups[plot_number]

        # Get project ID from first sample in group
        project_id = group_data[0]['project_id'] or 'Unknown Project'

        # Prepare samples data for this plot
        samples_data = [
            (item['label'], item['sample'], item['df'])
            for item in group_data
        ]

        # Create figure
        fig = create_plot_figure(
            samples_data,
            project_id,
            plot_number,
            selected_channels or ['channel_1'],
            normalize_enabled=normalize_enabled,
            manual_scaling_enabled=manual_scaling_enabled,
            x_min=x_min,
            x_max=x_max,
            y_min=y_min,
            y_max=y_max
        )

        # Create plot container
        plot_container = html.Div(
            style={
                'backgroundColor': 'white',
                'borderRadius': '16px',
                'padding': '24px',
                'boxShadow': '0 4px 12px rgba(0,0,0,0.08)',
                'marginBottom': '24px'
            },
            children=[
                # Export button for this plot
                html.Div(
                    style={'textAlign': 'right', 'marginBottom': '12px'},
                    children=[
                        html.Button([
                            html.Span("💾 ", style={'marginRight': '5px'}),
                            f"Export Plot {plot_number}"
                        ], id={'type': 'export-plot-btn', 'index': plot_number}, style={
                            'backgroundColor': '#059669',
                            'color': 'white',
                            'border': 'none',
                            'padding': '8px 16px',
                            'fontSize': '13px',
                            'cursor': 'pointer',
                            'borderRadius': '8px',
                            'fontWeight': '600',
                            'boxShadow': '0 2px 8px rgba(5, 150, 105, 0.2)'
                        })
                    ]
                ),

                # Plot graph
                dcc.Graph(
                    id={'type': 'plot-graph', 'index': plot_number},
                    figure=fig,
                    config={
                        'toImageButtonOptions': {
                            'filename': f'{project_id}_plot_{plot_number}',
                            'format': 'png',
                            'scale': 2,
                            'width': 1200,
                            'height': 600
                        },
                        'displayModeBar': True,
                        'displaylogo': False,
                        'modeBarButtonsToRemove': ['pan2d', 'lasso2d', 'select2d']
                    }
                )
            ]
        )

        plot_components.append(plot_container)

    if not plot_components:
        return [
            html.Div(
                style={
                    'backgroundColor': 'white',
                    'borderRadius': '16px',
                    'padding': '24px',
                    'boxShadow': '0 4px 12px rgba(0,0,0,0.08)',
                    'textAlign': 'center'
                },
                children=[
                    html.P("No plots generated. Please check your configuration.",
                           style={'color': '#6b7280', 'fontSize': '14px', 'margin': '40px 0'})
                ]
            )
        ]

    return plot_components
