"""
Plot Components
Create SEC chromatogram visualizations
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dash import dcc, html
from typing import List, Dict
import pandas as pd


def get_y_value_at_time(ts_data: pd.DataFrame, channel: str, target_time: float) -> float:
    """
    Get the y-value at a specific time point from timeseries data.
    Uses linear interpolation if exact time doesn't exist.

    Args:
        ts_data: DataFrame with 'time' and channel columns
        channel: Channel name (e.g., 'channel_1')
        target_time: Target time in minutes

    Returns:
        Y-value at the target time
    """
    if channel not in ts_data.columns:
        return 0

    # Find closest time points
    time_col = ts_data['time']

    # Check if exact time exists
    exact_match = ts_data[time_col == target_time]
    if not exact_match.empty:
        return exact_match[channel].iloc[0]

    # Linear interpolation
    before = ts_data[time_col <= target_time]
    after = ts_data[time_col >= target_time]

    if before.empty or after.empty:
        # Outside range, use closest point
        closest_idx = (time_col - target_time).abs().idxmin()
        return ts_data.loc[closest_idx, channel]

    t1, y1 = before.iloc[-1]['time'], before.iloc[-1][channel]
    t2, y2 = after.iloc[0]['time'], after.iloc[0][channel]

    if t2 == t1:
        return y1

    # Linear interpolation formula
    y_interpolated = y1 + (y2 - y1) * (target_time - t1) / (t2 - t1)
    return y_interpolated


def create_chromatogram_plot(
    condition_name: str,
    sample_data: List[Dict],
    channels: List[str],
    shading_options: List[str] = None,
    dropline_options: List[str] = None,
    x_axis_range: List[float] = None,
    plot_height: int = 750
) -> dcc.Graph:
    """
    Create an SEC chromatogram plot for one condition

    Args:
        condition_name: Name of the condition (e.g., "Plasma", "Buffer")
        sample_data: List of dicts with {day, timeseries_df, peak_areas}
        channels: List of channel names to plot (e.g., ['channel_1'])
        shading_options: List of regions to shade ('hmw', 'monomer', 'lmw')
        dropline_options: List of regions to show droplines ('hmw', 'monomer', 'lmw')
        x_axis_range: X-axis range [min, max] in minutes
        plot_height: Plot height in pixels

    Returns:
        dcc.Graph component
    """
    if x_axis_range is None:
        x_axis_range = [0, 6]
    if shading_options is None:
        shading_options = []
    if dropline_options is None:
        dropline_options = []

    # DEBUG: Function entry
    print(f"\n{'='*80}")
    print(f"CREATE_CHROMATOGRAM_PLOT - {condition_name}")
    print(f"{'='*80}")
    print(f"  Samples: {len(sample_data) if sample_data else 0}")
    print(f"  Shading options: {shading_options}")
    print(f"  Dropline options: {dropline_options}")
    print(f"  Channels: {channels}")

    if not sample_data:
        print(f"  ✗ No sample data for {condition_name}")
        return html.Div(
            f"No data for {condition_name}",
            style={
                'padding': '60px 20px',
                'textAlign': 'center',
                'color': '#9ca3af',
                'backgroundColor': '#f9fafb',
                'borderRadius': '12px',
                'border': '2px dashed #e5e7eb'
            }
        )

    # Create figure
    fig = go.Figure()

    # Color palette
    colors = ['#3b82f6', '#f97316', '#10b981', '#ec4899', '#8b5cf6', '#f59e0b']

    # Plot all chromatogram traces first
    for idx, sample in enumerate(sample_data):
        ts_data = sample['timeseries_df']
        day = sample['day']
        peak_areas = sample.get('peak_areas')

        color = colors[idx % len(colors)]
        day_label = f'D{day}'

        # Plot chromatogram for each channel
        for channel in channels:
            if channel in ts_data.columns:
                fig.add_trace(go.Scatter(
                    x=ts_data['time'],
                    y=ts_data[channel],
                    mode='lines',
                    name=day_label,
                    line=dict(color=color, width=2),
                    showlegend=True,
                    hovertemplate=f'<b>{day_label}</b><br>Time: %{{x:.2f}} min<br>{"UV280" if channel == "channel_1" else "UV214"}: %{{y:.4f}}<extra></extra>'
                ))

    # Add peak shading if requested - add once per plot using first sample's peak areas
    print(f"\n  → SHADING SECTION")
    if shading_options and sample_data:
        first_peak_areas = sample_data[0].get('peak_areas')
        print(f"     First sample peak_areas exists: {first_peak_areas is not None}")
        if first_peak_areas:
            print(f"     Peak area keys: {list(first_peak_areas.keys())}")
            print(f"     HMW: {first_peak_areas.get('hmw_start')} - {first_peak_areas.get('hmw_end')}")
            print(f"     Monomer: {first_peak_areas.get('main_start')} - {first_peak_areas.get('main_end')}")
            print(f"     LMW: {first_peak_areas.get('lmw_start')} - {first_peak_areas.get('lmw_end')}")

            # Define shading regions with distinct colors (darker shading)
            # HMW = Red (aggregates - earlier peak), Monomer = Green (main peak), LMW = Blue (fragments - later peak)
            shading_regions = {
                'hmw': ('hmw_start', 'hmw_end', 'HMW', 'rgba(220, 38, 38, 0.35)'),  # Red (darker)
                'monomer': ('main_start', 'main_end', 'Monomer', 'rgba(34, 197, 94, 0.35)'),  # Green (darker)
                'lmw': ('lmw_start', 'lmw_end', 'LMW', 'rgba(59, 130, 246, 0.35)')  # Blue (darker)
            }

            # Get first sample's timeseries data for shading curve
            first_ts_data = sample_data[0]['timeseries_df']
            primary_channel = channels[0] if channels else 'channel_1'

            # Determine baseline start and end points for diagonal baseline
            # Start: HMW start (or Monomer start if no HMW)
            # End: LMW end (or Monomer end if no LMW)
            baseline_start_time = None
            baseline_end_time = None

            if 'hmw_start' in first_peak_areas and first_peak_areas.get('hmw_start') is not None:
                baseline_start_time = first_peak_areas['hmw_start']
            elif 'main_start' in first_peak_areas and first_peak_areas.get('main_start') is not None:
                baseline_start_time = first_peak_areas['main_start']

            if 'lmw_end' in first_peak_areas and first_peak_areas.get('lmw_end') is not None:
                baseline_end_time = first_peak_areas['lmw_end']
            elif 'main_end' in first_peak_areas and first_peak_areas.get('main_end') is not None:
                baseline_end_time = first_peak_areas['main_end']

            # Get y-values at baseline start/end
            baseline_start_y = get_y_value_at_time(first_ts_data, primary_channel, baseline_start_time) if baseline_start_time else 0
            baseline_end_y = get_y_value_at_time(first_ts_data, primary_channel, baseline_end_time) if baseline_end_time else 0

            print(f"     Diagonal baseline: start=({baseline_start_time:.2f}, {baseline_start_y:.4f}), end=({baseline_end_time:.2f}, {baseline_end_y:.4f})")

            shading_count = 0
            for region_key in shading_options:
                if region_key in shading_regions:
                    start_key, end_key, label, fill_color = shading_regions[region_key]
                    if start_key in first_peak_areas and end_key in first_peak_areas:
                        start_val = first_peak_areas[start_key]
                        end_val = first_peak_areas[end_key]
                        if start_val is not None and end_val is not None and primary_channel in first_ts_data.columns:
                            # Extract curve segment between start and end times
                            mask = (first_ts_data['time'] >= start_val) & (first_ts_data['time'] <= end_val)
                            segment = first_ts_data[mask]

                            if not segment.empty:
                                # Create diagonal baseline by interpolating between baseline_start_y and baseline_end_y
                                baseline_x = segment['time'].tolist()

                                # Linear interpolation for baseline y-values
                                if baseline_start_time and baseline_end_time and baseline_end_time > baseline_start_time:
                                    baseline_y = []
                                    for x in baseline_x:
                                        # Interpolate y-value based on x position
                                        t = (x - baseline_start_time) / (baseline_end_time - baseline_start_time)
                                        t = max(0, min(1, t))  # Clamp to [0, 1]
                                        y = baseline_start_y + t * (baseline_end_y - baseline_start_y)
                                        baseline_y.append(y)
                                else:
                                    # Fallback to flat baseline
                                    baseline_y = [baseline_start_y] * len(segment)

                                # Add baseline trace (invisible, just for fill reference)
                                fig.add_trace(go.Scatter(
                                    x=baseline_x,
                                    y=baseline_y,
                                    mode='lines',
                                    line=dict(width=0),
                                    showlegend=False,
                                    hoverinfo='skip',
                                    name=f'{label} Baseline'
                                ))

                                # Add filled area from baseline to curve
                                fig.add_trace(go.Scatter(
                                    x=segment['time'].tolist(),
                                    y=segment[primary_channel].tolist(),
                                    fill='tonexty',  # Fill to previous trace (the baseline)
                                    fillcolor=fill_color,
                                    line=dict(width=0),
                                    mode='lines',
                                    showlegend=False,
                                    hoverinfo='skip',
                                    name=f'{label} Region'
                                ))
                                shading_count += 1
                                print(f"     ✓ Added {label} shading: {start_val:.2f} - {end_val:.2f} min ({len(segment)} points, baseline={y_min:.4f})")
                            else:
                                print(f"     ✗ Skipped {label}: no data points in range")
                        else:
                            print(f"     ✗ Skipped {label}: start/end is None or channel missing")
                    else:
                        print(f"     ✗ Skipped {label}: keys not in peak_areas")
            print(f"     Total shading regions added: {shading_count}")
        else:
            print(f"     ✗ No peak_areas in first sample")
    else:
        if not shading_options:
            print(f"     No shading options selected")
        if not sample_data:
            print(f"     No sample data")

    # Add droplines if requested - add for each sample showing peak boundaries
    print(f"\n  → DROPLINES SECTION")
    if dropline_options and sample_data and channels:
        print(f"     Processing droplines for {len(sample_data)} samples")
        primary_channel = channels[0]
        print(f"     Primary channel: {primary_channel}")

        # Red color for all droplines
        dropline_color = 'rgb(220, 38, 38)'  # Red

        # Define dropline regions (6 boundaries total)
        dropline_regions = {
            'hmw': ('hmw_start', 'hmw_end', 'HMW'),
            'monomer': ('main_start', 'main_end', 'Monomer'),
            'lmw': ('lmw_start', 'lmw_end', 'LMW')
        }

        dropline_count = 0
        for idx, sample in enumerate(sample_data):
            ts_data = sample['timeseries_df']
            day = sample['day']
            peak_areas = sample.get('peak_areas')
            day_label = f'D{day}'

            print(f"\n     Sample {idx} (D{day}):")
            print(f"       peak_areas exists: {peak_areas is not None}")

            if not peak_areas:
                print(f"       ✗ Skipping D{day}: missing peak_areas")
                continue

            if primary_channel not in ts_data.columns:
                print(f"       ✗ Skipping D{day}: channel {primary_channel} not found")
                continue

            # Calculate per-sample offset (2% of max)
            data_min = ts_data[primary_channel].min()
            data_max = ts_data[primary_channel].max()
            offset = data_max * 0.02
            print(f"       Data range: min={data_min:.4f}, max={data_max:.4f}, offset={offset:.4f}")
            print(f"       peak_areas keys: {list(peak_areas.keys())}")

            for region_key in dropline_options:
                if region_key not in dropline_regions:
                    continue
                start_key, end_key, peak_name = dropline_regions[region_key]

                # Check if this peak region exists in the data
                if start_key in peak_areas and end_key in peak_areas:
                    start_time = peak_areas[start_key]
                    end_time = peak_areas[end_key]

                    print(f"       {peak_name}: start={start_time}, end={end_time}")

                    # Skip if times are None or invalid
                    if start_time is None or end_time is None:
                        print(f"       ✗ Skipped {peak_name}: start or end is None")
                        continue

                    # Get y-values at dropline positions
                    y_start = get_y_value_at_time(ts_data, primary_channel, start_time)
                    y_end = get_y_value_at_time(ts_data, primary_channel, end_time)

                    # Calculate dropline extents
                    dropline_top_start = y_start + offset
                    dropline_bottom = data_min - offset

                    dropline_top_end = y_end + offset

                    print(f"       {peak_name} start dropline: y={y_start:.4f}, bottom={dropline_bottom:.4f}, top={dropline_top_start:.4f}")
                    print(f"       {peak_name} end dropline: y={y_end:.4f}, bottom={dropline_bottom:.4f}, top={dropline_top_end:.4f}")

                    # Add start drop line - from below data_min to above curve
                    fig.add_shape(
                        type='line',
                        x0=start_time,
                        x1=start_time,
                        y0=dropline_bottom,
                        y1=dropline_top_start,
                        line=dict(color=dropline_color, width=2.5, dash='solid'),
                        opacity=0.8
                    )

                    # Add invisible scatter point for hover text on start line
                    fig.add_trace(go.Scatter(
                        x=[start_time],
                        y=[(dropline_top_start + dropline_bottom) / 2],  # Middle of the line
                        mode='markers',
                        marker=dict(size=0.1, color=dropline_color, opacity=0),
                        showlegend=False,
                        hovertemplate=f'<b>{day_label} - {peak_name} Start</b><br>Time: {start_time:.2f} min<extra></extra>'
                    ))

                    # Add end drop line - from below data_min to above curve
                    fig.add_shape(
                        type='line',
                        x0=end_time,
                        x1=end_time,
                        y0=dropline_bottom,
                        y1=dropline_top_end,
                        line=dict(color=dropline_color, width=2.5, dash='solid'),
                        opacity=0.8
                    )

                    # Add invisible scatter point for hover text on end line
                    fig.add_trace(go.Scatter(
                        x=[end_time],
                        y=[(dropline_top_end + dropline_bottom) / 2],  # Middle of the line
                        mode='markers',
                        marker=dict(size=0.1, color=dropline_color, opacity=0),
                        showlegend=False,
                        hovertemplate=f'<b>{day_label} - {peak_name} End</b><br>Time: {end_time:.2f} min<extra></extra>'
                    ))

                    dropline_count += 2  # Count start and end lines
                    print(f"       ✓ Added {peak_name} droplines")
                else:
                    print(f"       ✗ Skipped {peak_name}: keys not in peak_areas")

        print(f"\n     Total droplines added: {dropline_count}")
    else:
        if not dropline_options:
            print(f"     No dropline options selected")
        if not sample_data:
            print(f"     No sample data")
        if not channels:
            print(f"     No channels")

    print(f"{'='*80}\n")

    # Update layout
    fig.update_layout(
        title={
            'text': f"<b>{condition_name} - Stability</b>",
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 16, 'color': '#374151', 'family': 'Arial'}
        },
        xaxis_title="Time (Minutes)",
        yaxis_title=f"{'UV280' if (channels and channels[0] == 'channel_1') else 'UV214'} (AU)",
        template='plotly_white',
        height=plot_height,
        showlegend=True,
        legend=dict(
            x=0.98,  # Inside plot area, right side
            y=0.98,  # Top of plot area
            xanchor='right',
            yanchor='top',
            bgcolor='rgba(255,255,255,0.9)',
            bordercolor='#e5e7eb',
            borderwidth=1
        ),
        hovermode='closest',
        margin=dict(l=10, r=10, t=60, b=10),  # Uniform 10px margins for overlay mode
        plot_bgcolor='white',
        paper_bgcolor='white'
    )

    # Style axes
    fig.update_xaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='#f3f4f6',
        zeroline=False,
        showline=True,
        linewidth=1,
        linecolor='#d1d5db',
        range=x_axis_range
    )

    fig.update_yaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='#f3f4f6',
        zeroline=False,
        showline=True,
        linewidth=1,
        linecolor='#d1d5db'
    )

    return dcc.Graph(
        figure=fig,
        style={'height': '100%', 'width': '100%'},  # Fill container div (overlay mode)
        config={
            'displayModeBar': 'hover',
            'displaylogo': False,
            'modeBarButtonsToRemove': ['lasso2d', 'select2d']
        }
    )


def create_chromatogram_subplots(
    conditions_data: Dict[str, List[Dict]],
    channels: List[str],
    shading_options: List[str] = None,
    dropline_options: List[str] = None,
    x_axis_range: List[float] = None,
    plot_height: int = 600
) -> dcc.Graph:
    """
    Create a 3×2 subplot grid: 3 rows (days) × 2 columns (Buffer, Plasma)
    with shared x-axis at the bottom

    Args:
        conditions_data: Dict mapping condition name to list of sample data
                        e.g., {'Buffer': [{day:0, ...}, {day:3, ...}], 'Plasma': [...]}
        channels: List of channel names to plot (e.g., ['channel_1'])
        shading_options: List of regions to shade ('hmw', 'monomer', 'lmw')
        dropline_options: List of regions to show droplines ('hmw', 'monomer', 'lmw')
        x_axis_range: X-axis range [min, max] in minutes
        plot_height: Total plot height in pixels

    Returns:
        dcc.Graph component with subplot grid
    """
    if x_axis_range is None:
        x_axis_range = [0, 6]
    if shading_options is None:
        shading_options = []
    if dropline_options is None:
        dropline_options = []

    # Define day order and conditions
    days_order = [0, 3, 7]
    conditions_order = ['Buffer', 'Plasma']

    # Create subplot grid: 3 rows × 2 columns
    fig = make_subplots(
        rows=3,
        cols=2,
        shared_xaxes=True,  # Share x-axis across all subplots
        shared_yaxes=False,
        vertical_spacing=0.03,  # Minimal spacing - very tight packing
        horizontal_spacing=0.10,
        subplot_titles=None,
        specs=[[{}, {}], [{}, {}], [{}, {}]]  # Uniform subplot specs
    )

    # Color for each day
    day_colors = {0: '#3b82f6', 3: '#f97316', 7: '#10b981'}

    # Populate each subplot
    for row_idx, day in enumerate(days_order, start=1):
        for col_idx, condition in enumerate(conditions_order, start=1):
            # Get data for this condition
            condition_samples = conditions_data.get(condition, [])

            # Find sample for this specific day
            day_sample = None
            for sample in condition_samples:
                if sample['day'] == day:
                    day_sample = sample
                    break

            if not day_sample:
                # No data for this day/condition - add placeholder text
                fig.add_annotation(
                    text=f"No data",
                    xref=f"x{(row_idx-1)*2 + col_idx}",
                    yref=f"y{(row_idx-1)*2 + col_idx}",
                    x=sum(x_axis_range)/2,
                    y=0.5,
                    showarrow=False,
                    font=dict(size=12, color='#9ca3af')
                )
                continue

            ts_data = day_sample['timeseries_df']
            peak_areas = day_sample.get('peak_areas')
            # Use black color for all lines in subplots
            color = '#000000'  # Black

            # Plot chromatogram for each channel
            for channel in channels:
                if channel in ts_data.columns:
                    fig.add_trace(
                        go.Scatter(
                            x=ts_data['time'],
                            y=ts_data[channel],
                            mode='lines',
                            name=f'D{day}',
                            line=dict(color=color, width=2),
                            showlegend=False,
                            hovertemplate=f'<b>D{day} - {condition}</b><br>Time: %{{x:.2f}} min<br>{"UV280" if channel == "channel_1" else "UV214"}: %{{y:.4f}}<extra></extra>'
                        ),
                        row=row_idx,
                        col=col_idx
                    )

            # Add peak shading if requested
            if shading_options and peak_areas and channels:
                primary_channel = channels[0]

                # Determine baseline start and end points for diagonal baseline
                # Start: HMW start (or Monomer start if no HMW)
                # End: LMW end (or Monomer end if no LMW)
                baseline_start_time = None
                baseline_end_time = None

                if 'hmw_start' in peak_areas and peak_areas.get('hmw_start') is not None:
                    baseline_start_time = peak_areas['hmw_start']
                elif 'main_start' in peak_areas and peak_areas.get('main_start') is not None:
                    baseline_start_time = peak_areas['main_start']

                if 'lmw_end' in peak_areas and peak_areas.get('lmw_end') is not None:
                    baseline_end_time = peak_areas['lmw_end']
                elif 'main_end' in peak_areas and peak_areas.get('main_end') is not None:
                    baseline_end_time = peak_areas['main_end']

                # Get y-values at baseline start/end
                baseline_start_y = get_y_value_at_time(ts_data, primary_channel, baseline_start_time) if baseline_start_time else 0
                baseline_end_y = get_y_value_at_time(ts_data, primary_channel, baseline_end_time) if baseline_end_time else 0

                # Define shading regions with region-specific colors (darker shading)
                # HMW = Red (aggregates - earlier peak), Monomer = Green (main peak), LMW = Blue (fragments - later peak)
                shading_regions = {
                    'hmw': ('hmw_start', 'hmw_end', 'HMW', 'rgba(220, 38, 38, 0.35)'),  # Red (darker)
                    'monomer': ('main_start', 'main_end', 'Monomer', 'rgba(34, 197, 94, 0.35)'),  # Green (darker)
                    'lmw': ('lmw_start', 'lmw_end', 'LMW', 'rgba(59, 130, 246, 0.35)')  # Blue (darker)
                }

                for region_key in shading_options:
                    if region_key in shading_regions:
                        start_key, end_key, label, fill_color = shading_regions[region_key]
                        if start_key in peak_areas and end_key in peak_areas and primary_channel in ts_data.columns:
                            start_val = peak_areas[start_key]
                            end_val = peak_areas[end_key]

                            if start_val is not None and end_val is not None:
                                # Extract curve segment between start and end times
                                mask = (ts_data['time'] >= start_val) & (ts_data['time'] <= end_val)
                                segment = ts_data[mask]

                                if not segment.empty:
                                    # Create diagonal baseline by interpolating between baseline_start_y and baseline_end_y
                                    baseline_x = segment['time'].tolist()

                                    # Linear interpolation for baseline y-values
                                    if baseline_start_time and baseline_end_time and baseline_end_time > baseline_start_time:
                                        baseline_y = []
                                        for x in baseline_x:
                                            # Interpolate y-value based on x position
                                            t = (x - baseline_start_time) / (baseline_end_time - baseline_start_time)
                                            t = max(0, min(1, t))  # Clamp to [0, 1]
                                            y = baseline_start_y + t * (baseline_end_y - baseline_start_y)
                                            baseline_y.append(y)
                                    else:
                                        # Fallback to flat baseline
                                        baseline_y = [baseline_start_y] * len(segment)

                                    # Add baseline trace (invisible, just for fill reference)
                                    fig.add_trace(
                                        go.Scatter(
                                            x=baseline_x,
                                            y=baseline_y,
                                            mode='lines',
                                            line=dict(width=0),
                                            showlegend=False,
                                            hoverinfo='skip',
                                            name=f'{label} Baseline'
                                        ),
                                        row=row_idx,
                                        col=col_idx
                                    )

                                    # Add filled area from baseline to curve
                                    fig.add_trace(
                                        go.Scatter(
                                            x=segment['time'].tolist(),
                                            y=segment[primary_channel].tolist(),
                                            fill='tonexty',  # Fill to previous trace (the baseline)
                                            fillcolor=fill_color,
                                            line=dict(width=0),
                                            mode='lines',
                                            showlegend=False,
                                            hoverinfo='skip',
                                            name=f'{label} Region'
                                        ),
                                        row=row_idx,
                                        col=col_idx
                                    )

            # Add droplines if requested
            if dropline_options and peak_areas and channels:
                primary_channel = channels[0]
                dropline_color = 'rgb(220, 38, 38)'  # Red color for all droplines

                if primary_channel not in ts_data.columns:
                    print(f"     Subplot (Row {row_idx}, Col {col_idx}): Skipping droplines - channel not found")
                else:
                    # Calculate per-sample offset (2% of max)
                    data_min = ts_data[primary_channel].min()
                    data_max = ts_data[primary_channel].max()
                    data_range = data_max - data_min
                    offset = data_max * 0.02
                    threshold_pct = 0.02  # Only extend above/below if dropline < 2% of data range
                    print(f"     Subplot (Row {row_idx}, Col {col_idx}): Data range: min={data_min:.4f}, max={data_max:.4f}, offset={offset:.4f}")

                    # Define dropline regions (6 boundaries total)
                    dropline_regions = {
                        'hmw': ('hmw_start', 'hmw_end', 'HMW'),
                        'monomer': ('main_start', 'main_end', 'Monomer'),
                        'lmw': ('lmw_start', 'lmw_end', 'LMW')
                    }

                    for region_key in dropline_options:
                        if region_key in dropline_regions:
                            start_key, end_key, peak_name = dropline_regions[region_key]

                            # Check if this peak region exists in the data
                            if start_key in peak_areas and end_key in peak_areas:
                                start_time = peak_areas[start_key]
                                end_time = peak_areas[end_key]

                                # Skip if times are None or invalid
                                if start_time is None or end_time is None:
                                    continue

                                # Get y-values at dropline positions
                                y_start = get_y_value_at_time(ts_data, primary_channel, start_time)
                                y_end = get_y_value_at_time(ts_data, primary_channel, end_time)

                                # Check if dropline is short and needs extension for visibility
                                dropline_height_start = y_start - data_min
                                dropline_height_end = y_end - data_min

                                # Only extend above/below if dropline is shorter than threshold
                                if dropline_height_start < threshold_pct * data_range:
                                    dropline_top_start = y_start + offset
                                    dropline_bottom_start = data_min - offset
                                else:
                                    dropline_top_start = y_start
                                    dropline_bottom_start = data_min

                                if dropline_height_end < threshold_pct * data_range:
                                    dropline_top_end = y_end + offset
                                    dropline_bottom_end = data_min - offset
                                else:
                                    dropline_top_end = y_end
                                    dropline_bottom_end = data_min

                                print(f"       Adding {peak_name} droplines: start={start_time:.2f} (y={y_start:.4f}, height={dropline_height_start:.4f}), end={end_time:.2f} (y={y_end:.4f}, height={dropline_height_end:.4f})")

                                # Add start drop line (50% thinner: 1.25 instead of 2.5)
                                fig.add_shape(
                                    type='line',
                                    x0=start_time,
                                    x1=start_time,
                                    y0=dropline_bottom_start,
                                    y1=dropline_top_start,
                                    line=dict(color=dropline_color, width=1.25, dash='solid'),
                                    opacity=0.8,
                                    row=row_idx,
                                    col=col_idx
                                )

                                # Add end drop line (50% thinner: 1.25 instead of 2.5)
                                fig.add_shape(
                                    type='line',
                                    x0=end_time,
                                    x1=end_time,
                                    y0=dropline_bottom_end,
                                    y1=dropline_top_end,
                                    line=dict(color=dropline_color, width=1.25, dash='solid'),
                                    opacity=0.8,
                                    row=row_idx,
                                    col=col_idx
                                )

    # Add legend for shading regions (if shading is enabled)
    if shading_options:
        # Add invisible scatter traces for legend (HMW, Monomer, LMW order)
        legend_items = [
            {'name': 'HMW', 'color': 'rgba(220, 38, 38, 0.35)'},
            {'name': 'Monomer', 'color': 'rgba(34, 197, 94, 0.35)'},
            {'name': 'LMW', 'color': 'rgba(59, 130, 246, 0.35)'}
        ]

        for item in legend_items:
            fig.add_trace(
                go.Scatter(
                    x=[None],
                    y=[None],
                    mode='markers',
                    marker=dict(size=12, color=item['color'], symbol='square'),
                    showlegend=True,
                    name=item['name'],
                    legendgroup=item['name']
                )
            )

    # Update layout
    fig.update_layout(
        height=plot_height,
        template='plotly_white',
        showlegend=True if shading_options else False,
        legend=dict(
            x=0.5,
            y=-0.18,  # Below x-axis label (further down)
            xanchor='center',
            yanchor='top',
            orientation='h',
            bgcolor='rgba(255,255,255,0.9)',
            bordercolor='#e5e7eb',
            borderwidth=1
        ) if shading_options else None,
        hovermode='closest',
        margin=dict(l=10, r=10, t=95, b=100 if shading_options else 60),  # Increased for spacing
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(family='Arial', size=12, color='#374151')
    )

    # Add column titles at top (Buffer, Plasma)
    fig.add_annotation(
        text="<b>Buffer</b>",
        xref="paper", yref="paper",
        x=0.25, y=1.04,  # Higher above plot
        showarrow=False,
        font=dict(size=16, color='#374151', family='Arial'),
        xanchor='center'
    )

    fig.add_annotation(
        text="<b>Plasma</b>",
        xref="paper", yref="paper",
        x=0.75, y=1.04,  # Higher above plot
        showarrow=False,
        font=dict(size=16, color='#374151', family='Arial'),
        xanchor='center'
    )

    # Day labels removed - now using vertical y-axis labels instead

    # Add channel label to the left of middle left subplot
    uv_label = 'UV280' if (channels and channels[0] == 'channel_1') else 'UV214'
    fig.add_annotation(
        text=f"<b>{uv_label} (AU)</b>",
        xref="paper", yref="paper",
        x=-0.09, y=0.50,  # Further left to avoid Day label overlap
        showarrow=False,
        font=dict(size=11, color='#374151', family='Arial'),
        xanchor='right',
        textangle=-90  # Vertical text (rotated)
    )

    # Style all x-axes
    for i in range(1, 7):
        row_num = (i-1)//2 + 1
        col_num = (i-1)%2 + 1

        # Add title "Time (min)" only to bottom row (row 3)
        title_text = "Time (min)" if row_num == 3 else None

        fig.update_xaxes(
            title_text=title_text,
            title_font=dict(size=12, color='#374151'),
            showgrid=True,
            gridwidth=1,
            gridcolor='#f3f4f6',
            zeroline=False,
            showline=True,
            linewidth=1,
            linecolor='#d1d5db',
            range=x_axis_range,
            row=row_num,
            col=col_num
        )

    # Style all y-axes with vertical "Day X" labels on left column only
    for i in range(1, 7):
        row_num = (i-1)//2 + 1
        col_num = (i-1)%2 + 1

        # Add vertical "Day X" title only to left column (col 1) - bold text
        title_text = None
        if col_num == 1:
            if row_num == 1:
                title_text = "<b>Day 0</b>"
            elif row_num == 2:
                title_text = "<b>Day 3</b>"
            elif row_num == 3:
                title_text = "<b>Day 7</b>"

        fig.update_yaxes(
            title_text=title_text,
            title_font=dict(size=12, color='#374151'),
            title_standoff=5,  # Tight spacing
            showgrid=True,
            gridwidth=1,
            gridcolor='#f3f4f6',
            zeroline=False,
            showline=True,
            linewidth=1,
            linecolor='#d1d5db',
            row=row_num,
            col=col_num
        )

    return dcc.Graph(
        figure=fig,
        style={'height': '100%', 'width': '100%'},  # Fill container div (subplot mode)
        config={
            'displayModeBar': 'hover',
            'displaylogo': False,
            'modeBarButtonsToRemove': ['lasso2d', 'select2d']
        }
    )


def create_trend_plot(molecule_id: str, conditions_data: Dict[str, List[Dict]]) -> dcc.Graph:
    """
    Create a trend plot showing monomer % over time for all conditions

    Args:
        molecule_id: Molecule identifier for title
        conditions_data: Dict mapping condition name to list of sample data

    Returns:
        dcc.Graph component
    """
    fig = go.Figure()

    # Color palette for different conditions
    colors = ['#ec4899', '#10b981', '#3b82f6', '#f59e0b', '#8b5cf6']

    for idx, (condition, samples) in enumerate(sorted(conditions_data.items())):
        if not samples:
            continue

        days = [s['day'] for s in samples]
        monomer_pcts = [s.get('peak_areas', {}).get('monomer_pct', 0) for s in samples]

        fig.add_trace(go.Scatter(
            x=days,
            y=monomer_pcts,
            mode='lines+markers',
            name=condition,
            line=dict(color=colors[idx % len(colors)], width=3),
            marker=dict(size=10, symbol='circle'),
            hovertemplate=f'<b>{condition}</b><br>Day %{{x}}<br>Monomer: %{{y:.2f}}%<extra></extra>'
        ))

    fig.update_layout(
        title={
            'text': f"<b>{molecule_id} - Stability Trend</b>",
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 16, 'color': '#374151', 'family': 'Arial'}
        },
        xaxis_title="Day",
        yaxis_title="Monomer (%)",
        template='plotly_white',
        height=400,
        showlegend=True,
        legend=dict(
            x=0.98,  # Inside plot area, right side
            y=0.98,  # Top of plot area
            xanchor='right',
            yanchor='top',
            bgcolor='rgba(255,255,255,0.9)',
            bordercolor='#e5e7eb',
            borderwidth=1
        ),
        hovermode='x unified',
        margin=dict(l=60, r=60, t=60, b=20),  # Reduced right and bottom margins
        plot_bgcolor='white',
        paper_bgcolor='white'
    )

    # Style axes
    fig.update_xaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='#f3f4f6',
        zeroline=False,
        showline=True,
        linewidth=1,
        linecolor='#d1d5db'
    )

    fig.update_yaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor='#f3f4f6',
        zeroline=False,
        showline=True,
        linewidth=1,
        linecolor='#d1d5db',
        range=[0, 100]
    )

    return dcc.Graph(
        figure=fig,
        config={
            'displayModeBar': 'hover',
            'displaylogo': False,
            'modeBarButtonsToRemove': ['lasso2d', 'select2d']
        }
    )
