"""
Simplified SEC Reporting App - Version 2
Modal-based configuration with peak analysis
"""

from django_plotly_dash import DjangoDash
from dash import callback, Input, Output, State, no_update, html, dcc, dash_table
from dash.exceptions import PreventUpdate
import dash
from collections import defaultdict
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import pandas as pd
import numpy as np
import io
import base64
from datetime import datetime
import zipfile

from .layout.layout_simple_v2 import app_layout
from plotly_integration.models import SampleMetadata, TimeSeriesData, PeakResults, SystemInformation

# Create the Dash app
app = DjangoDash("SecReportAppFlexible")
app.layout = app_layout



# ==================== REFERENCE TABLE ====================

@app.callback(
    [Output('reference-table', 'data'),
     Output('sample-set-filter', 'options')],
    [Input('sample-type-filter', 'value'),
     Input('sample-set-filter', 'value')],
    prevent_initial_call=False
)
def update_reference_table(sample_type, sample_set):
    """Populate the reference table with available samples"""
    print("\n" + "="*80)
    print("🔍 REFERENCE TABLE CALLBACK TRIGGERED")
    print(f"   sample_type filter: {sample_type}")
    print(f"   sample_set filter: {sample_set}")
    
    try:
        # First, check total samples in database
        total_samples = SampleMetadata.objects.count()
        print(f"   Total samples in database: {total_samples}")
        
        # Start with all SEC samples
        print("   Querying SEC samples...")
        samples = SampleMetadata.objects.filter(
            instrument_method_name__icontains='SEC'
        ).order_by('-date_acquired')
        
        sec_count = samples.count()
        print(f"   SEC samples found: {sec_count}")
        
        # Apply sample type filter
        if sample_type and sample_type != 'all':
            print(f"   Applying sample_type filter: {sample_type}")
            samples = samples.filter(sample_name__istartswith=sample_type)
            print(f"   After sample_type filter: {samples.count()} samples")
        
        # Apply sample set filter
        if sample_set and sample_set != 'all':
            print(f"   Applying sample_set filter: {sample_set}")
            samples = samples.filter(sample_set_name=sample_set)
            print(f"   After sample_set filter: {samples.count()} samples")
        
        # Limit to recent samples for performance
        samples = samples[:500]
        print(f"   Limited to {len(samples)} samples")
        
        # Convert to list of dicts
        table_data = []
        sample_sets = set()
        
        for idx, sample in enumerate(samples):
            if idx < 3:  # Print first 3 samples for debugging
                print(f"   Sample {idx+1}: {sample.result_id} - {sample.sample_name}")
            
            table_data.append({
                'result_id': sample.result_id,
                'system_name': sample.system_name,
                'sample_name': sample.sample_name,
                'sample_set_name': sample.sample_set_name or '',
                'sample_set_id': sample.sample_set_id or '',
                'date_acquired': sample.date_acquired.strftime('%Y-%m-%d %H:%M') if sample.date_acquired else ''
            })
            if sample.sample_set_name:
                sample_sets.add(sample.sample_set_name)
        
        # Update sample set dropdown options
        sample_set_options = [{'label': 'All', 'value': 'all'}]
        sample_set_options.extend([
            {'label': ss, 'value': ss} for ss in sorted(sample_sets)
        ])
        
        print(f"✅ Loaded {len(table_data)} samples for reference table")
        print(f"   Found {len(sample_sets)} unique sample sets")
        print(f"   Returning {len(table_data)} rows and {len(sample_set_options)} set options")
        print("="*80 + "\n")
        
        return table_data, sample_set_options
        
    except Exception as e:
        print(f"❌ Error loading reference table: {e}")
        import traceback
        traceback.print_exc()
        print("="*80 + "\n")
        return [], [{'label': 'All', 'value': 'all'}]


# ==================== MODAL MANAGEMENT ====================

@app.callback(
    [Output('config-modal', 'style'),
     Output('generate-plots-btn', 'n_clicks')],
    [Input('open-config-modal-btn', 'n_clicks'),
     Input('close-config-modal-btn', 'n_clicks'),
     Input('cancel-config-btn', 'n_clicks'),
     Input('apply-config-btn', 'n_clicks')],
    [State('generate-plots-btn', 'n_clicks')],
    prevent_initial_call=True
)
def toggle_modal(open_clicks, close_clicks, cancel_clicks, apply_clicks, current_gen_clicks):
    """Toggle the configuration modal and trigger plot generation on Apply"""
    from dash import callback_context

    if not callback_context.triggered:
        raise PreventUpdate

    trigger_id = callback_context.triggered[0]['prop_id'].split('.')[0]

    # Open modal
    if trigger_id == 'open-config-modal-btn':
        return {'display': 'block'}, no_update

    # Close modal (X button or Cancel)
    if trigger_id in ['close-config-modal-btn', 'cancel-config-btn']:
        return {'display': 'none'}, no_update

    # Apply settings - close modal and trigger plot generation
    if trigger_id == 'apply-config-btn':
        new_clicks = (current_gen_clicks or 0) + 1
        return {'display': 'none'}, new_clicks

    raise PreventUpdate


# ==================== PEAK DETECTION ====================

def find_reference_peak_rt(result_ids):
    """
    Find the RT of the highest peak across all samples in a plot group.
    This is used as the reference for 'aligned' mode.

    Args:
        result_ids: List of result IDs in the plot group

    Returns:
        float: RT of the highest peak, or None if no peaks found
    """
    try:
        max_height = 0
        reference_rt = None

        for result_id in result_ids:
            sample = SampleMetadata.objects.filter(result_id=result_id).first()
            if not sample:
                continue

            system = SystemInformation.objects.filter(system_name=sample.system_name).first()
            if not system:
                continue

            channel_name = system.channel_1

            peak_results = PeakResults.objects.filter(
                result_id=result_id,
                channel_name=channel_name,
                system_name=sample.system_name
            )

            if not peak_results.exists():
                continue

            df = pd.DataFrame.from_records(peak_results.values())
            if 'peak_retention_time' not in df.columns or 'height' not in df.columns:
                continue

            df['peak_retention_time'] = pd.to_numeric(df['peak_retention_time'], errors='coerce')
            df['height'] = pd.to_numeric(df['height'], errors='coerce')
            df = df.dropna(subset=['peak_retention_time', 'height'])

            if df.empty:
                continue

            # Find highest peak in this sample
            sample_max_height = df['height'].max()
            if sample_max_height > max_height:
                max_height = sample_max_height
                reference_rt = df.loc[df['height'].idxmax(), 'peak_retention_time']

        return reference_rt

    except Exception as e:
        print(f"❌ Error finding reference peak RT: {e}")
        import traceback
        traceback.print_exc()
        return None


def calculate_peak_percentages_from_empower(result_id, main_peak_rt=7.843, lmw_cutoff=12, peak_detection_mode='highest', reference_rt=None):
    """
    Calculate HMW, Main Peak, and LMW percentages using Empower PeakResults

    Args:
        result_id: Sample result ID
        main_peak_rt: Default RT for RT-based detection (legacy)
        lmw_cutoff: Cutoff time for LMW region
        peak_detection_mode: 'highest' (use highest peak per sample) or 'aligned' (align to reference RT)
        reference_rt: Reference RT for 'aligned' mode (from highest peak in plot group)
    """
    try:
        # Get sample metadata
        sample = SampleMetadata.objects.filter(result_id=result_id).first()
        if not sample:
            print(f"⚠️ No sample found for result_id={result_id}")
            return None

        injection_volume = sample.injection_volume
        system_name = sample.system_name

        # Get system channel info
        system = SystemInformation.objects.filter(system_name=system_name).first()
        if not system:
            print(f"⚠️ No system info for {system_name}")
            return None

        channel_name = system.channel_1

        # Get peak results from Empower
        peak_results = PeakResults.objects.filter(
            result_id=result_id,
            channel_name=channel_name,
            system_name=system_name
        )

        if not peak_results.exists():
            print(f"⚠️ No peak results for result_id={result_id}")
            return None

        df = pd.DataFrame.from_records(peak_results.values())

        if 'peak_retention_time' not in df.columns:
            return None

        df['peak_retention_time'] = pd.to_numeric(df['peak_retention_time'], errors='coerce')
        df = df.dropna(subset=['peak_retention_time'])
        df['area'] = df['area'].astype(float)
        df['peak_start_time'] = df['peak_start_time'].astype(float)
        df['peak_end_time'] = df['peak_end_time'].astype(float)
        df['height'] = df['height'].astype(float)

        # Choose peak detection method
        if peak_detection_mode == 'highest':
            # Mode 1: Use highest peak for this individual sample
            main_peak_index = df['height'].idxmax()
            main_peak_row = df.loc[main_peak_index]
            actual_peak_rt = main_peak_row['peak_retention_time']
        elif peak_detection_mode == 'aligned' and reference_rt is not None:
            # Mode 2: Find peak closest to reference RT (from plot group's highest peak)
            main_peak_index = (df['peak_retention_time'] - reference_rt).abs().idxmin()
            main_peak_row = df.loc[main_peak_index]
            actual_peak_rt = main_peak_row['peak_retention_time']
        else:
            # Legacy RT mode - find closest peak to user-defined RT
            main_peak_index = (df['peak_retention_time'] - main_peak_rt).abs().idxmin()
            main_peak_row = df.loc[main_peak_index]
            actual_peak_rt = main_peak_rt

        main_peak_area = round(main_peak_row['area'], 2)
        main_peak_start = main_peak_row['peak_start_time']
        main_peak_end = main_peak_row['peak_end_time']

        # HMW boundaries
        hmw_start = df[df['peak_retention_time'] < main_peak_start]['peak_start_time'].min()
        hmw_end = main_peak_start

        # LMW boundaries
        lmw_start = main_peak_end
        lmw_end = df[df['peak_retention_time'] > main_peak_end]['peak_end_time'].max()
        if lmw_end > lmw_cutoff:
            lmw_end = lmw_cutoff

        # Exclude main peak from calculations
        df_excluding_main_peak = df.drop(index=main_peak_index)

        # Calculate HMW and LMW areas
        hmw_area = round(
            df_excluding_main_peak[df_excluding_main_peak['peak_retention_time'] < actual_peak_rt]['area'].sum(), 2
        )
        lmw_area = round(
            df_excluding_main_peak[
                (df_excluding_main_peak['peak_retention_time'] > actual_peak_rt) &
                (df_excluding_main_peak['peak_retention_time'] <= lmw_cutoff)
            ]['area'].sum(), 2
        )

        total_area = main_peak_area + hmw_area + lmw_area

        # Calculate percentages
        hmw_percent = round((hmw_area / total_area) * 100, 2) if total_area > 0 else 0
        main_peak_percent = round((main_peak_area / total_area) * 100, 2) if total_area > 0 else 0
        lmw_percent = round((lmw_area / total_area) * 100, 2) if total_area > 0 else 0

        return {
            'hmw_pct': hmw_percent,
            'main_pct': main_peak_percent,
            'lmw_pct': lmw_percent,
            'hmw_start': hmw_start if pd.notna(hmw_start) else df['peak_start_time'].min(),
            'hmw_end': hmw_end,
            'main_start': main_peak_start,
            'main_end': main_peak_end,
            'lmw_start': lmw_start,
            'lmw_end': lmw_end if pd.notna(lmw_end) else lmw_cutoff,
            'hmw_area': hmw_area,
            'main_area': main_peak_area,
            'lmw_area': lmw_area,
            'total_area': total_area
        }

    except Exception as e:
        print(f"❌ Error calculating peaks for {result_id}: {e}")
        import traceback
        traceback.print_exc()
        return None


# ==================== PLOTTING ====================

@app.callback(
    Output('manual-scaling-inputs', 'style'),
    Input('manual-scaling-checkbox', 'value'),
    prevent_initial_call=False
)
def toggle_manual_scaling_inputs(checkbox_value):
    """Show/hide manual scaling inputs"""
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
            return None, None

        time_series = TimeSeriesData.objects.filter(result_id=sample.injection_id)
        df = pd.DataFrame(list(time_series.values()))

        if df.empty:
            return None, None

        return sample, df
    except Exception as e:
        print(f"Error fetching data: {e}")
        return None, None


def create_plot_figure(samples_data, project_id, plot_number, channels, enable_shading=True,
                       show_percentages=True, normalize_enabled=False,
                       manual_scaling_enabled=False, x_min=None, x_max=None, y_min=None, y_max=None):
    """Create a square plot figure with peak analysis"""
    fig = go.Figure()

    colors = ['#2563eb', '#059669', '#dc2626', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4']
    region_colors = {
        "HMW": "rgba(255, 87, 87, 0.3)",
        "Main": "rgba(72, 149, 239, 0.3)",
        "LMW": "rgba(122, 230, 160, 0.3)"
    }

    # Calculate max total area for scaling if normalization is enabled
    max_total_area = 0
    if normalize_enabled:
        # Find the maximum total area across all samples
        for _, _, _, peak_data in samples_data:
            if peak_data and 'total_area' in peak_data:
                max_total_area = max(max_total_area, peak_data['total_area'])
        print(f"   >> Scale to Maximum - max_total_area: {max_total_area}")

    for idx, (label, sample, df, peak_data) in enumerate(samples_data):
        color = colors[idx % len(colors)]

        # Apply scaling if normalization is enabled
        df_plot = df.copy()
        if normalize_enabled and peak_data and 'total_area' in peak_data:
            total_area = peak_data['total_area']

            # Scale to Maximum: Scale all samples to match the highest total area
            # This keeps values in AU units
            if max_total_area > 0:
                scaling_factor = max_total_area / total_area
                print(f"   >> Scaling {label or sample.sample_name}: total_area={total_area:.2f}, scaling_factor={scaling_factor:.3f}")
                for channel in channels:
                    if channel in df_plot.columns:
                        before_max = df_plot[channel].max()
                        df_plot[channel] = df_plot[channel] * scaling_factor
                        after_max = df_plot[channel].max()
                        print(f"      Channel {channel}: {before_max:.2f} AU -> {after_max:.2f} AU")

        for channel in channels:
            if channel in df_plot.columns:
                trace_name = f"{label}" if label else sample.sample_name

                # Main trace
                fig.add_trace(go.Scatter(
                    x=df_plot['time'], y=df_plot[channel], mode='lines', name=trace_name,
                    line=dict(color=color, width=2),
                    hovertemplate=f'<b>{trace_name}</b><br>Time: %{{x:.2f}} min<br>UV280: %{{y:.2f}}<extra></extra>'
                ))

                # Add shading if enabled and peak data available
                if enable_shading and peak_data:
                    # HMW shading
                    hmw_df = df_plot[(df_plot['time'] >= peak_data['hmw_start']) & (df_plot['time'] <= peak_data['hmw_end'])]
                    if not hmw_df.empty:
                        fig.add_trace(go.Scatter(
                            x=hmw_df['time'], y=hmw_df[channel],
                            fill='tozeroy', mode='none',
                            fillcolor=region_colors['HMW'],
                            showlegend=False, hoverinfo='skip'
                        ))

                    # Main Peak shading
                    main_df = df_plot[(df_plot['time'] >= peak_data['main_start']) & (df_plot['time'] <= peak_data['main_end'])]
                    if not main_df.empty:
                        fig.add_trace(go.Scatter(
                            x=main_df['time'], y=main_df[channel],
                            fill='tozeroy', mode='none',
                            fillcolor=region_colors['Main'],
                            showlegend=False, hoverinfo='skip'
                        ))

                    # LMW shading
                    lmw_df = df_plot[(df_plot['time'] >= peak_data['lmw_start']) & (df_plot['time'] <= peak_data['lmw_end'])]
                    if not lmw_df.empty:
                        fig.add_trace(go.Scatter(
                            x=lmw_df['time'], y=lmw_df[channel],
                            fill='tozeroy', mode='none',
                            fillcolor=region_colors['LMW'],
                            showlegend=False, hoverinfo='skip'
                        ))

                    # Add percentage annotations if enabled
                    if show_percentages:
                        max_y = df[channel].max()
                        y_pos = max_y * 0.9

                        annotation_text = (
                            f"HMW: {peak_data['hmw_pct']}%  |  "
                            f"Main: {peak_data['main_pct']}%  |  "
                            f"LMW: {peak_data['lmw_pct']}%"
                        )

                        fig.add_annotation(
                            x=df['time'].mean(),
                            y=y_pos,
                            text=annotation_text,
                            showarrow=False,
                            font=dict(size=11, color='white', family='system-ui'),
                            bgcolor='rgba(37, 99, 235, 0.9)',
                            borderpad=8,
                            bordercolor='rgba(255, 255, 255, 0.3)',
                            borderwidth=1
                        )

    # Square plot with proper aspect ratio
    # Determine Y-axis label based on normalization
    y_label = "UV280 (Scaled to Max)" if normalize_enabled else "UV280"

    fig.update_layout(
        title={'text': f"{project_id}", 'x': 0.5, 'xanchor': 'center',
               'font': {'size': 20, 'weight': 'bold', 'color': '#2563eb'}},
        xaxis_title="Time (minutes)", yaxis_title=y_label,
        template='plotly_white',
        width=700, height=700,  # Square
        showlegend=True,
        legend=dict(orientation="v", yanchor="middle", y=0.5, xanchor="left", x=1.02,
                    bgcolor="rgba(255, 255, 255, 0.9)", bordercolor="#e5e7eb", borderwidth=1),
        hovermode='closest', plot_bgcolor='white',
        margin=dict(l=60, r=60, t=100, b=60)
    )

    # Apply manual scaling - directly use the values the user enters
    if manual_scaling_enabled:
        # X-axis scaling
        if x_min is not None or x_max is not None:
            # Use provided values, or None to let Plotly auto-scale that end
            x_range = [x_min, x_max]
            fig.update_xaxes(range=x_range)
            print(f"   >> Manual X-axis scaling: [{x_min}, {x_max}]")

        # Y-axis scaling
        if y_min is not None or y_max is not None:
            # For Y-axis, if only max is specified, assume min is 0 (common for chromatography)
            if y_min is None and y_max is not None:
                y_range = [0, y_max]
            elif y_min is not None and y_max is None:
                # If only min specified, we can't auto-calculate max, so just set min
                y_range = [y_min, None]
            else:
                y_range = [y_min, y_max]

            fig.update_yaxes(range=y_range)
            print(f"   >> Manual Y-axis scaling: {y_range}")

    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb', zeroline=True)
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb', zeroline=True)

    return fig


@app.callback(
    [Output('plots-container', 'children'),
     Output('plot-selector', 'options'),
     Output('hmw-table-store', 'data'),
     Output('results-container', 'children')],
    Input('generate-plots-btn', 'n_clicks'),
    [State('table-data-store', 'data'),
     State('id-type-store', 'data'),
     State('channel-checklist', 'value'),
     State('normalize-checkbox', 'value'),
     State('peak-analysis-checklist', 'value'),
     State('plot-selector', 'value'),
     State('manual-scaling-checkbox', 'value'),
     State('x-min-input', 'value'),
     State('x-max-input', 'value'),
     State('y-min-input', 'value'),
     State('y-max-input', 'value')],
    prevent_initial_call=True
)
def generate_plots(n_clicks, table_data, id_type, selected_channels, normalize_checkbox,
                   peak_analysis_options, plot_selector, manual_scaling_checkbox, x_min, x_max, y_min, y_max):
    """Generate plots with peak analysis"""
    print(f"\n🎨 generate_plots callback triggered!")
    print(f"   n_clicks: {n_clicks}")
    print(f"   table_data: {len(table_data) if table_data else 0} rows")
    print(f"   id_type: {id_type}")
    if table_data and len(table_data) > 0:
        print(f"   First row: {table_data[0]}")
    else:
        print(f"   WARNING: table_data is empty or None!")

    if not table_data:
        return [html.Div(
            style={'backgroundColor': 'white', 'borderRadius': '16px', 'padding': '40px',
                   'boxShadow': '0 4px 12px rgba(0,0,0,0.08)', 'textAlign': 'center'},
            children=[html.P("⚠️ No data configured", style={'color': '#dc2626', 'fontSize': '16px'})]
        )], [{'label': 'All Plots', 'value': 'all'}], [], []

    plot_groups = defaultdict(list)
    plot_metadata = defaultdict(dict)  # Store plot-level metadata
    hmw_table_data = []

    enable_shading = peak_analysis_options and 'enable_shading' in peak_analysis_options
    show_percentages = peak_analysis_options and 'show_percentages' in peak_analysis_options
    normalize_enabled = normalize_checkbox and 'enable_normalization' in normalize_checkbox

    print(f"   >> Peak Analysis - enable_shading: {enable_shading}, show_percentages: {show_percentages}")
    print(f"   >> Normalization - normalize_enabled: {normalize_enabled}")

    # First pass: Group samples and collect result IDs for reference RT calculation
    for row in table_data:
        plot_number = row.get('plot_number', 1)
        id_value = row.get('sample_result_id', '')
        peak_mode_num = row.get('peak_mode', 1)

        # Convert numeric mode to string mode
        peak_mode = 'highest' if peak_mode_num == 1 else 'aligned' if peak_mode_num == 2 else 'highest'

        if not id_value:
            continue

        # Fetch sample to get actual result_id
        if id_type == 'result_id':
            sample = SampleMetadata.objects.filter(result_id=id_value).first()
        else:
            sample = SampleMetadata.objects.filter(sample_name=id_value).first()

        if sample:
            actual_result_id = sample.result_id
            if plot_number not in plot_metadata:
                plot_metadata[plot_number] = {'result_ids': [], 'peak_mode': peak_mode}
            plot_metadata[plot_number]['result_ids'].append(actual_result_id)
            plot_metadata[plot_number]['peak_mode'] = peak_mode  # Use the mode from any row (should be consistent per plot)

    # Calculate reference RTs for 'aligned' mode plots
    reference_rts = {}
    for plot_number, metadata in plot_metadata.items():
        if metadata['peak_mode'] == 'aligned':
            ref_rt = find_reference_peak_rt(metadata['result_ids'])
            reference_rts[plot_number] = ref_rt
            print(f"📍 Plot {plot_number} - Reference RT: {ref_rt}")

    # Second pass: Process samples with peak analysis
    for row in table_data:
        project_id = row.get('project_id', '')
        id_value = row.get('sample_result_id', '')
        label = row.get('label', '')
        plot_number = row.get('plot_number', 1)
        peak_mode_num = row.get('peak_mode', 1)

        # Convert numeric mode to string mode
        peak_mode = 'highest' if peak_mode_num == 1 else 'aligned' if peak_mode_num == 2 else 'highest'

        if not id_value:
            continue

        # Fetch time series data for plotting
        sample, df = fetch_time_series_data(id_value, id_type, selected_channels or ['channel_1'])

        if sample and df is not None:
            # Use result_id directly
            actual_result_id = sample.result_id if id_type == 'sample_id' else id_value

            # Get reference RT if in aligned mode
            reference_rt = reference_rts.get(plot_number) if peak_mode == 'aligned' else None

            # Calculate peak percentages using Empower PeakResults
            peak_data = calculate_peak_percentages_from_empower(
                actual_result_id,
                peak_detection_mode=peak_mode,
                reference_rt=reference_rt
            )

            if peak_data:
                hmw_table_data.append({
                    'result_id': actual_result_id,
                    'sample_name': label or sample.sample_name,
                    'plot_number': plot_number,
                    'hmw_pct': peak_data['hmw_pct'],
                    'main_pct': peak_data['main_pct'],
                    'lmw_pct': peak_data['lmw_pct']
                })

            plot_groups[plot_number].append({
                'project_id': project_id, 'label': label, 'sample': sample, 'df': df, 'peak_data': peak_data
            })

    if not plot_groups:
        return [html.Div(
            style={'backgroundColor': 'white', 'borderRadius': '16px', 'padding': '40px',
                   'boxShadow': '0 4px 12px rgba(0,0,0,0.08)', 'textAlign': 'center'},
            children=[html.P("❌ No valid samples found", style={'color': '#dc2626', 'fontSize': '16px'})]
        )], [{'label': 'All Plots', 'value': 'all'}], hmw_table_data, []

    manual_scaling_enabled = manual_scaling_checkbox and 'enable_manual_scaling' in manual_scaling_checkbox

    # Update plot selector options
    plot_numbers = sorted(plot_groups.keys())
    selector_options = [{'label': 'All Plots', 'value': 'all'}] + [
        {'label': f'Plot {num}', 'value': num} for num in plot_numbers
    ]

    # Filter plots based on selector
    if plot_selector != 'all':
        plot_numbers = [int(plot_selector)] if int(plot_selector) in plot_numbers else []

    # Group results by plot number for easy lookup
    plot_results_dict = defaultdict(list)
    if hmw_table_data:
        for item in hmw_table_data:
            plot_results_dict[item['plot_number']].append(item)

    # Create interleaved components: Plot 1, Table 1, Plot 2, Table 2, etc.
    all_components = []

    for plot_number in plot_numbers:
        # Create plot
        group_data = plot_groups[plot_number]
        project_id = group_data[0]['project_id'] or 'Unknown Project'
        samples_data = [(item['label'], item['sample'], item['df'], item['peak_data']) for item in group_data]

        fig = create_plot_figure(samples_data, project_id, plot_number,
                                selected_channels or ['channel_1'],
                                enable_shading=enable_shading,
                                show_percentages=show_percentages,
                                normalize_enabled=normalize_enabled,
                                manual_scaling_enabled=manual_scaling_enabled,
                                x_min=x_min, x_max=x_max, y_min=y_min, y_max=y_max)

        # Build card content - always include plot
        card_content = [
            dbc.CardBody([
                dcc.Graph(
                    id={'type': 'plot-graph', 'index': plot_number},
                    figure=fig,
                    config={
                        'toImageButtonOptions': {
                            'filename': f'{project_id}_plot_{plot_number}',
                            'format': 'png', 'scale': 2
                        },
                        'displayModeBar': True, 'displaylogo': False
                    }
                )
            ], style={'padding': '24px', 'display': 'flex', 'justifyContent': 'center'})
        ]

        # Add results table to the same card if data exists
        if plot_number in plot_results_dict:
            plot_results = plot_results_dict[plot_number]

            results_section = dbc.CardBody([
                html.H5(
                    f"Plot {plot_number} - Peak Analysis Results",
                    style={
                        'color': '#2563eb',
                        'marginBottom': '16px',
                        'fontSize': '18px',
                        'fontWeight': '600'
                    }
                ),
                dash_table.DataTable(
                    data=plot_results,
                    columns=[
                        {'name': 'Sample Name', 'id': 'sample_name'},
                        {'name': 'HMW %', 'id': 'hmw_pct', 'type': 'numeric', 'format': {'specifier': '.2f'}},
                        {'name': 'Monomer %', 'id': 'main_pct', 'type': 'numeric', 'format': {'specifier': '.2f'}},
                        {'name': 'LMW %', 'id': 'lmw_pct', 'type': 'numeric', 'format': {'specifier': '.2f'}}
                    ],
                    style_table={'overflowX': 'auto'},
                    style_cell={
                        'textAlign': 'left',
                        'padding': '12px',
                        'fontFamily': 'system-ui',
                        'fontSize': '14px'
                    },
                    style_header={
                        'backgroundColor': '#f1f5f9',
                        'fontWeight': '600',
                        'color': '#1e293b',
                        'borderBottom': '2px solid #cbd5e1'
                    },
                    style_data={
                        'borderBottom': '1px solid #e2e8f0'
                    },
                    style_data_conditional=[
                        {
                            'if': {'row_index': 'odd'},
                            'backgroundColor': '#f8fafc'
                        }
                    ]
                )
            ], style={'padding': '20px', 'paddingTop': '0'})

            card_content.append(results_section)

        # Create a single card containing both plot and table
        plot_card = dbc.Card(
            card_content,
            style={
                'backgroundColor': 'white',
                'marginBottom': '32px',
                'boxShadow': '0 4px 12px rgba(0,0,0,0.08)',
                'borderRadius': '16px',
                'border': 'none'
            }
        )

        all_components.append(plot_card)

    return all_components, selector_options, hmw_table_data, []


# ==================== EXPORT ====================

@app.callback(
    Output('download-table-data', 'data'),
    Input('export-table-btn', 'n_clicks'),
    [State('table-data-store', 'data'),
     State('hmw-table-store', 'data')],
    prevent_initial_call=True
)
def export_table_data(n_clicks, table_data, hmw_data):
    """Export configuration and results to Excel"""
    if not table_data:
        raise PreventUpdate

    output = io.BytesIO()

    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        # Configuration sheet
        df_config = pd.DataFrame(table_data)
        df_config.to_excel(writer, sheet_name='Configuration', index=False)

        # Results sheet
        if hmw_data:
            df_results = pd.DataFrame(hmw_data)
            df_results.to_excel(writer, sheet_name='Peak Analysis', index=False)

    output.seek(0)

    # Base64 encode the content for Dash download component
    content_base64 = base64.b64encode(output.getvalue()).decode('utf-8')

    return {
        'content': content_base64,
        'filename': f'sec_analysis_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx',
        'type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'base64': True
    }


@app.callback(
    Output('download-results-data', 'data'),
    Input('export-results-btn', 'n_clicks'),
    State('hmw-table-store', 'data'),
    prevent_initial_call=True
)
def export_results_data(n_clicks, hmw_data):
    """Export peak analysis results to Excel"""
    if not hmw_data:
        raise PreventUpdate

    output = io.BytesIO()

    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        # Create DataFrame from results
        df_results = pd.DataFrame(hmw_data)

        # Reorder columns for better readability
        column_order = ['plot_number', 'sample_name', 'hmw_pct', 'main_pct', 'lmw_pct', 'result_id']
        df_results = df_results[[col for col in column_order if col in df_results.columns]]

        # Rename columns for Excel
        df_results = df_results.rename(columns={
            'plot_number': 'Plot Number',
            'sample_name': 'Sample Name',
            'hmw_pct': 'HMW %',
            'main_pct': 'Monomer %',
            'lmw_pct': 'LMW %',
            'result_id': 'Result ID'
        })

        # Sort by plot number
        df_results = df_results.sort_values('Plot Number')

        df_results.to_excel(writer, sheet_name='Peak Analysis Results', index=False)

    output.seek(0)

    # Base64 encode the content for Dash download component
    content_base64 = base64.b64encode(output.getvalue()).decode('utf-8')

    return {
        'content': content_base64,
        'filename': f'sec_peak_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx',
        'type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'base64': True
    }

# Register Excel template callbacks
from .callbacks.excel_template import register_excel_callbacks
register_excel_callbacks(app)
print("✅ Excel template callbacks registered")


# ==================== POWERPOINT EXPORT ====================

@app.callback(
    Output('download-ppt-data', 'data'),
    Input('export-ppt-btn', 'n_clicks'),
    [State('table-data-store', 'data'),
     State('id-type-store', 'data'),
     State('hmw-table-store', 'data'),
     State('plots-container', 'children'),
     State('manual-scaling-checkbox', 'value'),
     State('x-min-input', 'value'),
     State('x-max-input', 'value'),
     State('y-min-input', 'value'),
     State('y-max-input', 'value')],
    prevent_initial_call=True
)
def export_to_powerpoint(n_clicks, table_data, id_type, hmw_data, plots_children,
                        manual_scaling_checkbox, x_min, x_max, y_min, y_max):
    """Export plots and tables to PowerPoint presentation"""
    if not table_data or not hmw_data:
        raise PreventUpdate

    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
        from pptx.enum.text import PP_ALIGN
        from pptx.dml.color import RGBColor
        import plotly.graph_objects as go
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt

        print("\n" + "="*80)
        print("CREATING POWERPOINT PRESENTATION")
        print("="*80)

        # Create presentation
        prs = Presentation()
        prs.slide_width = Inches(10)
        prs.slide_height = Inches(7.5)

        # Group data by plot number
        plot_groups = defaultdict(list)
        plot_results = defaultdict(list)

        # Group table data by plot number
        for row in table_data:
            plot_number = row.get('plot_number', 1)
            plot_groups[plot_number].append(row)

        # Group results by plot number
        for item in hmw_data:
            plot_number = item.get('plot_number', 1)
            plot_results[plot_number].append(item)

        # Check if manual scaling is enabled
        manual_scaling_enabled = manual_scaling_checkbox and 'enable_manual_scaling' in manual_scaling_checkbox

        # Create a slide for each plot
        for plot_number in sorted(plot_groups.keys()):
            print(f"\n  → Creating slide for Plot {plot_number}")

            # Add blank slide
            slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout

            # Get project ID from first row
            project_id = plot_groups[plot_number][0].get('project_id', 'Unknown Project')

            # Title
            title_box = slide.shapes.add_textbox(
                Inches(0.5), Inches(0.2),
                Inches(9), Inches(0.5)
            )
            title_frame = title_box.text_frame
            title_frame.text = f"{project_id} - Plot {plot_number}"
            title_para = title_frame.paragraphs[0]
            title_para.font.size = Pt(28)
            title_para.font.bold = True
            title_para.font.color.rgb = RGBColor(37, 99, 235)  # #2563eb
            title_para.alignment = PP_ALIGN.CENTER

            # Create plot using matplotlib
            samples_data = []
            channels = ['channel_1']  # Default channel

            for row in plot_groups[plot_number]:
                id_value = row.get('sample_result_id', '')
                label = row.get('label', '')

                # Fetch data
                sample, df = fetch_time_series_data(id_value, id_type, channels)

                if sample and df is not None:
                    samples_data.append({
                        'label': label or sample.sample_name,
                        'df': df
                    })

            if samples_data:
                # Create matplotlib figure - wider for full width
                fig_plot, ax = plt.subplots(figsize=(9, 3.5), dpi=150)

                colors = ['#2563eb', '#059669', '#dc2626', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4']

                for idx, sample_info in enumerate(samples_data):
                    label = sample_info['label']
                    df = sample_info['df']
                    color = colors[idx % len(colors)]

                    for channel in channels:
                        if channel in df.columns:
                            ax.plot(df['time'], df[channel], label=label, color=color, linewidth=2)

                # Styling
                ax.set_xlabel("Time (minutes)", fontsize=12, color='#374151')
                ax.set_ylabel("UV280", fontsize=12, color='#374151')
                ax.grid(True, alpha=0.3, color='#e5e7eb')
                ax.set_facecolor('white')
                fig_plot.patch.set_facecolor('white')

                # Legend
                ax.legend(loc='upper right', framealpha=0.9, fontsize=10)

                # Spine styling
                ax.spines['top'].set_visible(False)
                ax.spines['right'].set_visible(False)
                ax.spines['left'].set_color('#d1d5db')
                ax.spines['bottom'].set_color('#d1d5db')

                # Apply manual scaling if enabled
                if manual_scaling_enabled:
                    if x_min is not None or x_max is not None:
                        ax.set_xlim(x_min, x_max)
                        print(f"   >> Applied manual X-axis scaling to PowerPoint: [{x_min}, {x_max}]")
                    if y_min is not None or y_max is not None:
                        ax.set_ylim(y_min, y_max)
                        print(f"   >> Applied manual Y-axis scaling to PowerPoint: [{y_min}, {y_max}]")

                # Save plot to bytes
                img_stream = io.BytesIO()
                fig_plot.savefig(img_stream, format='png', dpi=150, bbox_inches='tight',
                               facecolor='white', edgecolor='none', pad_inches=0.1)
                plt.close(fig_plot)
                img_stream.seek(0)

                # Add plot to slide - full width at top
                slide.shapes.add_picture(
                    img_stream,
                    Inches(0.5), Inches(1.0),
                    width=Inches(9),
                    height=Inches(3.5)
                )

                print(f"    ✓ Added plot for Plot {plot_number}")

            # Add results table below the plot
            if plot_number in plot_results:
                results = plot_results[plot_number]

                # Add table header label
                table_header_box = slide.shapes.add_textbox(
                    Inches(0.5), Inches(4.5),
                    Inches(9), Inches(0.3)
                )
                table_header_frame = table_header_box.text_frame
                table_header_frame.text = "Peak Analysis Results"
                table_header_para = table_header_frame.paragraphs[0]
                table_header_para.font.size = Pt(14)
                table_header_para.font.bold = True
                table_header_para.font.color.rgb = RGBColor(55, 65, 81)  # #374151

                # Table position (below header)
                table_x = Inches(0.5)
                table_y = Inches(4.9)
                table_width = Inches(9.0)
                table_height = Inches(2.0)

                # Create table
                rows = len(results) + 1  # +1 for header
                cols = 4  # Sample, HMW%, Monomer%, LMW%

                table_shape = slide.shapes.add_table(
                    rows, cols,
                    table_x, table_y,
                    table_width, table_height
                )
                table = table_shape.table

                # Header row
                headers = ['Sample', 'HMW %', 'Monomer %', 'LMW %']
                for col_idx, header in enumerate(headers):
                    cell = table.cell(0, col_idx)
                    cell.text = header
                    para = cell.text_frame.paragraphs[0]
                    para.font.bold = True

                # Data rows
                for row_idx, result in enumerate(results):
                    data_values = [
                        result.get('sample_name', ''),
                        f"{result.get('hmw_pct', 0):.2f}",
                        f"{result.get('main_pct', 0):.2f}",
                        f"{result.get('lmw_pct', 0):.2f}"
                    ]

                    for col_idx, value in enumerate(data_values):
                        cell = table.cell(row_idx + 1, col_idx)
                        cell.text = str(value)

                print(f"    ✓ Added results table for Plot {plot_number}")

        # Save to bytes
        ppt_bytes = io.BytesIO()
        prs.save(ppt_bytes)
        ppt_bytes.seek(0)

        print(f"\n✓ PowerPoint created successfully with {len(plot_groups)} slides")
        print("="*80 + "\n")

        # Base64 encode for download
        content_base64 = base64.b64encode(ppt_bytes.getvalue()).decode('utf-8')

        return {
            'content': content_base64,
            'filename': f'sec_analysis_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pptx',
            'type': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            'base64': True
        }

    except Exception as e:
        print(f"❌ Error creating PowerPoint: {e}")
        import traceback
        traceback.print_exc()
        raise PreventUpdate



    # Find which button was clicked
    triggered_prop = callback_context.triggered[0]['prop_id']
    if not triggered_prop or triggered_prop == '.':
        raise PreventUpdate

    # Extract the button ID and index
    try:
        button_id_str = triggered_prop.split('.')[0]
        button_id = json.loads(button_id_str)
        plot_index = button_id.get('index')
    except:
        raise PreventUpdate

    # Find the corresponding figure by matching the index
    figure = None
    for idx, fig in enumerate(figure_list):
        # The figures are stored with their plot_number as index
        # We need to match them up correctly
        if fig is not None:
            # Try to match based on position
            # Since buttons and stores are created in order, they should align
            if idx + 1 == plot_index:
                figure = fig
                break

    if not figure:
        # Try alternative: the figure_list might be indexed directly by plot_number
        # Check if we can use plot_index directly
        try:
            if 0 <= plot_index - 1 < len(figure_list):
                figure = figure_list[plot_index - 1]
        except:
            pass

    if not figure:
        print(f'No figure found for plot index {plot_index}')
        print(f'Figure list length: {len(figure_list)}')
        print(f'n_clicks_list: {n_clicks_list}')
        raise PreventUpdate

    # Convert Plotly figure to PNG using kaleido
    try:
        import plotly.graph_objects as go
        fig_obj = go.Figure(figure)
        img_bytes = fig_obj.to_image(format='png', width=1400, height=1400, scale=2)

        # Base64 encode
        content_base64 = base64.b64encode(img_bytes).decode('utf-8')

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        return {
            'content': content_base64,
            'filename': f'plot_{plot_index}_{timestamp}.png',
            'type': 'image/png',
            'base64': True
        }
    except Exception as e:
        print(f'Error exporting PNG: {e}')
        import traceback
        traceback.print_exc()
        raise PreventUpdate



@app.callback(
    Output('download-all-plots-data', 'data'),
    Input('export-all-plots-btn', 'n_clicks'),
    [State('table-data-store', 'data'),
     State('id-type-store', 'data'),
     State('channel-checklist', 'value'),
     State('normalize-checkbox', 'value'),
     State('peak-analysis-checklist', 'value'),
     State('manual-scaling-checkbox', 'value'),
     State('x-min-input', 'value'),
     State('x-max-input', 'value'),
     State('y-min-input', 'value'),
     State('y-max-input', 'value')],
    prevent_initial_call=True
)
def export_all_plots_as_png(n_clicks, table_data, id_type, selected_channels, normalize_checkbox,
                             peak_analysis_options, manual_scaling_checkbox, x_min, x_max, y_min, y_max):
    """Export all plots as individual PNG files in a ZIP"""
    if not table_data:
        raise PreventUpdate

    print("Exporting all plots as PNG...")

    try:
        plot_groups = defaultdict(list)
        plot_metadata = defaultdict(dict)

        enable_shading = peak_analysis_options and 'enable_shading' in peak_analysis_options
        show_percentages = peak_analysis_options and 'show_percentages' in peak_analysis_options
        normalize_enabled = normalize_checkbox and 'enable_normalization' in normalize_checkbox

        # First pass: Group samples and collect result IDs
        for row in table_data:
            plot_number = row.get('plot_number', 1)
            id_value = row.get('sample_result_id', '')
            peak_mode_num = row.get('peak_mode', 1)
            peak_mode = 'highest' if peak_mode_num == 1 else 'aligned' if peak_mode_num == 2 else 'highest'

            if not id_value:
                continue

            if id_type == 'result_id':
                sample = SampleMetadata.objects.filter(result_id=id_value).first()
            else:
                sample = SampleMetadata.objects.filter(sample_name=id_value).first()

            if sample:
                actual_result_id = sample.result_id
                if plot_number not in plot_metadata:
                    plot_metadata[plot_number] = {'result_ids': [], 'peak_mode': peak_mode}
                plot_metadata[plot_number]['result_ids'].append(actual_result_id)
                plot_metadata[plot_number]['peak_mode'] = peak_mode

        # Calculate reference RTs for aligned mode
        reference_rts = {}
        for plot_number, metadata in plot_metadata.items():
            if metadata['peak_mode'] == 'aligned':
                ref_rt = find_reference_peak_rt(metadata['result_ids'])
                reference_rts[plot_number] = ref_rt

        # Second pass: Process samples with peak analysis
        for row in table_data:
            project_id = row.get('project_id', '')
            id_value = row.get('sample_result_id', '')
            label = row.get('label', '')
            plot_number = row.get('plot_number', 1)
            peak_mode_num = row.get('peak_mode', 1)
            peak_mode = 'highest' if peak_mode_num == 1 else 'aligned' if peak_mode_num == 2 else 'highest'

            if not id_value:
                continue

            sample, df = fetch_time_series_data(id_value, id_type, selected_channels or ['channel_1'])

            if sample and df is not None:
                actual_result_id = sample.result_id if id_type == 'sample_id' else id_value
                reference_rt = reference_rts.get(plot_number) if peak_mode == 'aligned' else None

                peak_data = calculate_peak_percentages_from_empower(
                    actual_result_id,
                    peak_detection_mode=peak_mode,
                    reference_rt=reference_rt
                )

                plot_groups[plot_number].append({
                    'project_id': project_id, 'label': label, 'sample': sample, 'df': df, 'peak_data': peak_data
                })

        if not plot_groups:
            print("❌ No plots to export")
            raise PreventUpdate

        manual_scaling_enabled = manual_scaling_checkbox and 'enable_manual_scaling' in manual_scaling_checkbox

        # Create ZIP file in memory
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for plot_number in sorted(plot_groups.keys()):
                group_data = plot_groups[plot_number]
                project_id = group_data[0]['project_id'] or 'Unknown_Project'
                samples_data = [(item['label'], item['sample'], item['df'], item['peak_data']) for item in group_data]

                fig = create_plot_figure(samples_data, project_id, plot_number,
                                        selected_channels or ['channel_1'],
                                        enable_shading=enable_shading,
                                        show_percentages=show_percentages,
                                        normalize_enabled=normalize_enabled,
                                        manual_scaling_enabled=manual_scaling_enabled,
                                        x_min=x_min, x_max=x_max, y_min=y_min, y_max=y_max)

                # Use matplotlib to create PNG (same as PowerPoint export)
                import matplotlib
                matplotlib.use('Agg')
                import matplotlib.pyplot as plt
                
                # Create matplotlib figure
                fig_plot, ax = plt.subplots(figsize=(10, 10), dpi=150)
                
                colors = ['#2563eb', '#059669', '#dc2626', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4']
                
                for idx, (label, sample, df, peak_data) in enumerate(samples_data):
                    color = colors[idx % len(colors)]
                    for channel in selected_channels or ['channel_1']:
                        if channel in df.columns:
                            ax.plot(df['time'], df[channel], label=label or sample.sample_name, color=color, linewidth=2)
                
                # Styling
                ax.set_xlabel("Time (minutes)", fontsize=14, color='#374151')
                ax.set_ylabel("UV280", fontsize=14, color='#374151')
                ax.set_title(project_id, fontsize=16, fontweight='bold', color='#2563eb')
                ax.grid(True, alpha=0.3, color='#e5e7eb')
                ax.set_facecolor('white')
                fig_plot.patch.set_facecolor('white')
                ax.legend(loc='upper right', framealpha=0.9, fontsize=12)
                ax.spines['top'].set_visible(False)
                ax.spines['right'].set_visible(False)
                ax.spines['left'].set_color('#d1d5db')
                ax.spines['bottom'].set_color('#d1d5db')

                # Apply manual scaling if enabled
                if manual_scaling_enabled:
                    if x_min is not None or x_max is not None:
                        ax.set_xlim(x_min, x_max)
                        print(f"   >> Applied manual X-axis scaling to PNG: [{x_min}, {x_max}]")
                    if y_min is not None or y_max is not None:
                        ax.set_ylim(y_min, y_max)
                        print(f"   >> Applied manual Y-axis scaling to PNG: [{y_min}, {y_max}]")

                # Save to bytes
                img_stream = io.BytesIO()
                fig_plot.savefig(img_stream, format='png', dpi=150, bbox_inches='tight',
                               facecolor='white', edgecolor='none', pad_inches=0.1)
                plt.close(fig_plot)
                img_stream.seek(0)
                
                # Add to ZIP
                filename = f'{project_id}_plot_{plot_number}.png'
                zip_file.writestr(filename, img_stream.getvalue())
                
                print(f"  ✓ Added {filename}")

        zip_buffer.seek(0)

        # Base64 encode for download
        content_base64 = base64.b64encode(zip_buffer.getvalue()).decode('utf-8')

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        print(f"✅ Exported {len(plot_groups)} plots to ZIP")

        return {
            'content': content_base64,
            'filename': f'sec_plots_{timestamp}.zip',
            'type': 'application/zip',
            'base64': True
        }

    except Exception as e:
        print(f"❌ Error exporting plots: {e}")
        import traceback
        traceback.print_exc()
        raise PreventUpdate


print("✅ SEC Report App V2 initialized successfully")
