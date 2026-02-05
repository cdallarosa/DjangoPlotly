"""
Chart generation functions for the Molecule Stability Dashboard
Uses network-based image URLs
"""
from typing import List, Dict, Any
from datetime import datetime, timedelta
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from .config import (
    PHASES, PHASE_COLORS, PHASE_WEIGHTS, CRITICAL_PHASES,
    DAYS_PER_PHASE, GANTT_CHART_HEIGHT, IMAGE_SERVER_URL
)
from .utils.helpers import get_image_url, get_priority_color


def create_enhanced_gantt_chart(df: pd.DataFrame, sort_by: str = 'date') -> go.Figure:
    """
    Create enhanced Gantt chart with critical phase emphasis.
    Shows past 1 month + future 1 month time window.

    Args:
        df: DataFrame with molecule data
        sort_by: Sort order - 'date' (most recent first) or 'project_id' (alphabetical)

    Returns:
        Plotly Figure object
    """
    # Define time window: past 1 month to future 1 month
    today = datetime.now()
    window_start = today - timedelta(days=30)
    window_end = today + timedelta(days=30)

    # Filter molecules active in this time window
    df_filtered = _filter_molecules_by_date_range(df, window_start, window_end)

    if len(df_filtered) == 0:
        # Return empty figure if no molecules in time window
        fig = go.Figure()
        fig.add_annotation(
            text="No molecules active in the current time window",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=16)
        )
        return fig

    gantt_data = []
    image_data = []

    for _, molecule in df_filtered.iterrows():
        molecule_id = molecule['Molecule ID']
        phase_dates = molecule['Phase Dates']
        current_phase = molecule['Current Phase']

        # Store image info for current phase
        if current_phase in phase_dates:
            image_data.append({
                'molecule_id': molecule_id,
                'image_file': molecule['Image File'],
                'phase': current_phase,
                'phase_dates': phase_dates[current_phase],
                'priority': molecule['Priority'],
                'description': molecule['Description'],
                'stability': molecule['Plasma Stability'],
                'stock': molecule['Stock Level']
            })

        for phase, dates in phase_dates.items():
            # Mark completed and current phases differently
            if PHASES.index(phase) < PHASES.index(current_phase):
                status = 'Completed'
            elif phase == current_phase:
                status = 'Current'
            else:
                status = 'Planned'

            gantt_data.append({
                'Molecule': molecule_id,
                'Phase': phase,
                'Start': dates['start'],
                'End': dates['end'],
                'Description': molecule['Description'],
                'Status': status,
                'Current Phase': current_phase,
                'Is Critical': phase in CRITICAL_PHASES,
                'Weight': PHASE_WEIGHTS[phase]
            })

    gantt_df = pd.DataFrame(gantt_data)

    # Create base timeline with enhanced colors for critical phases
    fig = px.timeline(
        gantt_df,
        x_start='Start',
        x_end='End',
        y='Molecule',
        color='Phase',
        color_discrete_map=PHASE_COLORS,
        title='Molecule Timeline - Critical Phases Highlighted (Analytics & Plasma Stability)',
        hover_data=['Description', 'Status', 'Current Phase', 'Weight']
    )

    # Make bars more transparent and add spacing between molecules
    fig.update_traces(
        opacity=0.7,
        marker_line_width=0,
        marker_line_color='rgba(0,0,0,0)',
    )

    # Add enhanced image markers with stability status
    _add_image_markers(fig, image_data, df_filtered)

    # Enhanced layout with critical phase emphasis
    _configure_gantt_layout(fig, df_filtered, sort_by, window_start, window_end)

    # Emphasize critical phases by adjusting transparency
    _emphasize_critical_phases(fig)

    return fig


def _filter_molecules_by_date_range(df: pd.DataFrame, window_start: datetime, window_end: datetime) -> pd.DataFrame:
    """
    Filter molecules to only show those active within the time window.

    Args:
        df: DataFrame with molecule data
        window_start: Start of time window
        window_end: End of time window

    Returns:
        Filtered DataFrame with only molecules active in the time window
    """
    filtered_molecules = []

    for _, molecule in df.iterrows():
        phase_dates = molecule['Phase Dates']
        molecule_active = False

        # Check if any phase overlaps with the time window
        for phase, dates in phase_dates.items():
            phase_start = datetime.strptime(dates['start'], '%Y-%m-%d')
            phase_end = datetime.strptime(dates['end'], '%Y-%m-%d')

            # Check for overlap: phase overlaps if it starts before window ends AND ends after window starts
            if phase_start <= window_end and phase_end >= window_start:
                molecule_active = True
                break

        if molecule_active:
            filtered_molecules.append(molecule)

    return pd.DataFrame(filtered_molecules) if filtered_molecules else pd.DataFrame()


def _add_image_markers(fig: go.Figure, image_data: List[Dict], df: pd.DataFrame) -> None:
    """
    Add image markers to the Gantt chart using network URLs.

    Args:
        fig: Plotly figure to add markers to
        image_data: List of image information dictionaries
        df: DataFrame with molecule data
    """
    for img_info in image_data:
        molecule_id = img_info['molecule_id']
        phase_dates = img_info['phase_dates']
        priority = img_info['priority']
        stability = img_info['stability']
        stock = img_info['stock']

        # Get priority color for border
        border_color = get_priority_color(priority)

        # Get network image URL
        image_url = get_image_url(molecule_id)

        if image_url:
            # Calculate position
            phase_start = datetime.strptime(phase_dates['start'], '%Y-%m-%d')
            phase_mid = phase_start + timedelta(days=DAYS_PER_PHASE/2)

            # Add marker with colored border based on priority
            fig.add_scatter(
                x=[phase_mid],
                y=[molecule_id],
                mode='markers',
                marker=dict(
                    size=55,
                    symbol='square',
                    color='white',  # White background for all images
                    opacity=0.9,
                    line=dict(width=4, color=border_color)  # Colored border by priority
                ),
                text=[f"{priority} Priority"],
                name=f'{priority} Priority',
                showlegend=True if molecule_id == df.iloc[0]['Molecule ID'] and priority == df.iloc[0]['Priority'] else False,
                legendgroup=priority,
                hovertemplate=f"<b>{molecule_id}</b><br>" +
                            f"Phase: {img_info['phase']}<br>" +
                            f"Priority: {priority}<br>" +
                            f"Stability: {stability}<br>" +
                            f"Stock: {stock} units<br>" +
                            f"Description: {img_info['description']}<br>" +
                            f"<b>Click to expand image</b><br>" +
                            "<extra></extra>",
                customdata=[{
                    'molecule_id': molecule_id,
                    'image_url': image_url,
                    'description': img_info['description'],
                    'phase': img_info['phase'],
                    'priority': priority,
                    'stability': stability,
                    'stock': stock
                }]
            )

            # Add the actual image from network
            sizex_ms = 1.5 * 24 * 60 * 60 * 1000

            fig.add_layout_image(
                dict(
                    source=image_url,
                    xref="x",
                    yref="y",
                    x=phase_mid,
                    y=molecule_id,
                    sizex=sizex_ms,
                    sizey=0.6,
                    sizing="contain",
                    opacity=0.95,
                    layer="above",
                    xanchor="center",
                    yanchor="middle"
                )
            )
        else:
            # Fallback marker if image not found
            _add_fallback_marker(fig, phase_dates, molecule_id, border_color, priority)


def _add_fallback_marker(fig: go.Figure, phase_dates: Dict, molecule_id: str,
                         border_color: str, priority: str) -> None:
    """
    Add a fallback marker when image is not available.

    Args:
        fig: Plotly figure to add marker to
        phase_dates: Phase date information
        molecule_id: Molecule identifier
        border_color: Color for the border (based on priority)
        priority: Priority level
    """
    phase_start = datetime.strptime(phase_dates['start'], '%Y-%m-%d')
    phase_mid = phase_start + timedelta(days=DAYS_PER_PHASE/2)

    fig.add_scatter(
        x=[phase_mid],
        y=[molecule_id],
        mode='markers+text',
        marker=dict(
            size=35,
            symbol='square',
            color='white',  # White background
            line=dict(width=4, color=border_color)  # Colored border by priority
        ),
        text=['🧬'],
        textposition='middle center',
        textfont=dict(size=16),
        name=f'{priority} Priority (Fallback)',
        showlegend=False
    )


def _configure_gantt_layout(fig: go.Figure, df: pd.DataFrame, sort_by: str,
                           window_start: datetime, window_end: datetime) -> None:
    """
    Configure the layout of the Gantt chart with sorting and time window.

    Args:
        fig: Plotly figure to configure
        df: DataFrame with molecule data
        sort_by: Sort order - 'date' (most recent first) or 'project_id' (alphabetical)
        window_start: Start of time window
        window_end: End of time window
    """
    # Determine sort order for Y-axis
    if sort_by == 'project_id':
        # Sort alphabetically by Molecule ID
        category_array = sorted(df['Molecule ID'].tolist())
    else:
        # Sort by most recent (highest weighted score first)
        category_array = df.sort_values(['Weighted Score'], ascending=False)['Molecule ID'].tolist()

    fig.update_layout(
        height=GANTT_CHART_HEIGHT,
        xaxis_title='Timeline',
        yaxis_title='Molecules',
        font=dict(size=14),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        showlegend=True,
        legend=dict(
            orientation="v",
            yanchor="top",
            y=1,
            xanchor="left",
            x=1.02
        ),
        margin=dict(r=150, t=60, b=50),
        xaxis=dict(
            range=[window_start, window_end],  # Set x-axis range to time window
            fixedrange=False
        ),
        yaxis=dict(
            categoryorder='array',
            categoryarray=category_array
        ),
        bargap=0.15,  # Add spacing between molecules (15% gap)
        bargroupgap=0,
        barmode='overlay'
    )


def _emphasize_critical_phases(fig: go.Figure) -> None:
    """
    Emphasize critical phases by adjusting transparency.

    Args:
        fig: Plotly figure to modify
    """
    for i, trace in enumerate(fig.data):
        if hasattr(trace, 'name') and trace.name in CRITICAL_PHASES:
            trace.opacity = 0.9  # Slightly more opaque for critical phases
        elif hasattr(trace, 'name') and trace.name in PHASES:
            trace.opacity = 0.5  # More transparent for non-critical phases
