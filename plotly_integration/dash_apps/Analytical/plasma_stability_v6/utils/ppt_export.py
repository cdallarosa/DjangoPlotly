"""
PowerPoint Export
Generate PowerPoint presentation from molecule analysis data
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
import io
import pandas as pd
from typing import Dict, List
from datetime import datetime
import requests
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt

from .data_fetchers import batch_fetch_samples
from .peak_detection import detect_main_peak, calculate_peak_areas
from .image_helper import get_molecule_image_url




def create_chromatogram_matplotlib(condition_name, sample_data, channels, x_axis_range=None,
                                   width_inches=4.0, height_inches=6.9, shading_options=None, dropline_options=None):
    """
    Create chromatogram plot directly with matplotlib for PowerPoint export

    Args:
        condition_name: Name of condition (e.g., "Plasma", "Buffer")
        sample_data: List of dicts with {day, timeseries_df, peak_areas}
        channels: List of channel names to plot
        x_axis_range: X-axis range [min, max] in minutes
        width_inches: Plot width in inches
        height_inches: Plot height in inches
        shading_options: List of regions to shade ('hmw', 'monomer', 'lmw')
        dropline_options: List of regions to show droplines ('hmw', 'monomer', 'lmw')

    Returns:
        BytesIO stream with PNG image
    """
    if x_axis_range is None:
        x_axis_range = [0, 6]
    if shading_options is None:
        shading_options = []
    if dropline_options is None:
        dropline_options = []

    # Create figure with exact dimensions
    plt_fig, ax = plt.subplots(figsize=(width_inches, height_inches), dpi=150)

    # Color palette (matches Plotly)
    colors = ['#3b82f6', '#f97316', '#10b981', '#ec4899', '#8b5cf6', '#f59e0b']

    # Plot each sample
    for idx, sample in enumerate(sample_data):
        ts_data = sample['timeseries_df']
        day = sample['day']
        color = colors[idx % len(colors)]

        for channel in channels:
            if channel in ts_data.columns:
                day_label = f'D{day}'
                ax.plot(ts_data['time'], ts_data[channel],
                       label=day_label, color=color, linewidth=1)

    # Title
    ax.set_title(f"{condition_name} - Stability", fontsize=14, fontweight='bold',
                color='#374151', pad=10)

    # Axis labels
    ax.set_xlabel("Time (Minutes)", fontsize=11, color='#374151')
    uv_label = 'UV280' if (not channels or channels[0] == 'channel_1') else 'UV214'
    ax.set_ylabel(f"{uv_label} (AU)", fontsize=11, color='#374151')

    # Set x-axis range
    ax.set_xlim(x_axis_range)

    # Legend
    legend = ax.legend(loc='upper right', framealpha=0.9,
                      edgecolor='#e5e7eb', fancybox=False,
                      fontsize=10, frameon=True)
    legend.get_frame().set_linewidth(1)

    # Grid
    ax.grid(True, alpha=0.3, color='#f3f4f6', linewidth=1)
    ax.set_axisbelow(True)

    # Background colors
    ax.set_facecolor('white')
    plt_fig.patch.set_facecolor('white')

    # Spine styling - only show left and bottom
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#d1d5db')
    ax.spines['left'].set_linewidth(1)
    ax.spines['bottom'].set_color('#d1d5db')
    ax.spines['bottom'].set_linewidth(1)

    # Tick styling
    ax.tick_params(axis='both', which='major', labelsize=9, colors='#6b7280',
                  direction='out', length=4, width=1)

    # Save to bytes
    img_stream = io.BytesIO()
    plt_fig.savefig(img_stream, format='png', dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none', pad_inches=0.1)
    plt.close(plt_fig)
    img_stream.seek(0)

    return img_stream


def create_chromatogram_subplots_matplotlib(
    conditions_data,
    channels,
    x_axis_range=None,
    width_inches=8.5,
    height_inches=6.9,
    shading_options=None,
    dropline_options=None
):
    """
    Create 3×2 subplot grid with matplotlib for PowerPoint export
    3 rows (days) × 2 columns (Buffer, Plasma) with shared x-axis

    Args:
        conditions_data: Dict mapping condition name to list of sample data
                        e.g., {'Buffer': [{day:0, ...}, {day:3, ...}], 'Plasma': [...]}
        channels: List of channel names to plot
        x_axis_range: X-axis range [min, max] in minutes
        width_inches: Plot width in inches
        height_inches: Plot height in inches
        shading_options: List of regions to shade ('hmw', 'monomer', 'lmw')
        dropline_options: List of regions to show droplines ('hmw', 'monomer', 'lmw')

    Returns:
        BytesIO stream with PNG image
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
    day_colors = {0: '#3b82f6', 3: '#f97316', 7: '#10b981'}

    # Create subplot grid: 3 rows × 2 columns
    fig, axes = plt.subplots(3, 2, figsize=(width_inches, height_inches), dpi=150,
                             sharex=True, sharey=False)

    # Populate each subplot
    for row_idx, day in enumerate(days_order):
        for col_idx, condition in enumerate(conditions_order):
            ax = axes[row_idx, col_idx]

            # Get data for this condition
            condition_samples = conditions_data.get(condition, [])

            # Find sample for this specific day
            day_sample = None
            for sample in condition_samples:
                if sample['day'] == day:
                    day_sample = sample
                    break

            if not day_sample:
                # No data - add placeholder text
                ax.text(sum(x_axis_range)/2, 0.5, 'No data',
                       ha='center', va='center', fontsize=10, color='#9ca3af')
                ax.set_xlim(x_axis_range)
                ax.set_ylim(0, 1)
            else:
                ts_data = day_sample['timeseries_df']
                peak_areas = day_sample.get('peak_areas')
                # Use black color for all lines in subplots
                color = '#000000'  # Black

                # Plot chromatogram for each channel (20% thinner lines)
                primary_channel = channels[0] if channels else None
                for channel in channels:
                    if channel in ts_data.columns:
                        ax.plot(ts_data['time'], ts_data[channel],
                               color=color, linewidth=1.2)  # 20% thinner (was 1.5)

                # Add shading if requested and peak_areas available
                if shading_options and peak_areas and primary_channel and primary_channel in ts_data.columns:
                    # Determine baseline start and end points for diagonal baseline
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

                    # Get y-values at baseline start/end (simple interpolation)
                    def get_y_at_time(t):
                        if t is None:
                            return 0
                        idx = (ts_data['time'] - t).abs().idxmin()
                        return ts_data.loc[idx, primary_channel]

                    baseline_start_y = get_y_at_time(baseline_start_time)
                    baseline_end_y = get_y_at_time(baseline_end_time)

                    # Define shading regions (same colors as app)
                    shading_regions = {
                        'hmw': ('hmw_start', 'hmw_end', 'HMW', '#dc2626'),  # Red
                        'monomer': ('main_start', 'main_end', 'Monomer', '#22c55e'),  # Green
                        'lmw': ('lmw_start', 'lmw_end', 'LMW', '#3b82f6')  # Blue
                    }

                    for region_key in shading_options:
                        if region_key in shading_regions:
                            start_key, end_key, label, color_hex = shading_regions[region_key]
                            if start_key in peak_areas and end_key in peak_areas:
                                start_val = peak_areas[start_key]
                                end_val = peak_areas[end_key]

                                if start_val is not None and end_val is not None:
                                    # Extract curve segment
                                    mask = (ts_data['time'] >= start_val) & (ts_data['time'] <= end_val)
                                    segment = ts_data[mask]

                                    if not segment.empty:
                                        # Create diagonal baseline
                                        baseline_x = segment['time'].values
                                        if baseline_start_time and baseline_end_time and baseline_end_time > baseline_start_time:
                                            baseline_y = []
                                            for x in baseline_x:
                                                t = (x - baseline_start_time) / (baseline_end_time - baseline_start_time)
                                                t = max(0, min(1, t))
                                                y = baseline_start_y + t * (baseline_end_y - baseline_start_y)
                                                baseline_y.append(y)
                                        else:
                                            baseline_y = [baseline_start_y] * len(baseline_x)

                                        # Fill between baseline and curve
                                        ax.fill_between(baseline_x, baseline_y, segment[primary_channel].values,
                                                       color=color_hex, alpha=0.35, linewidth=0)

                # Add droplines if requested
                if dropline_options and peak_areas and primary_channel and primary_channel in ts_data.columns:
                    # Calculate per-sample offset (2% of max)
                    data_min = ts_data[primary_channel].min()
                    data_max = ts_data[primary_channel].max()
                    data_range = data_max - data_min
                    offset = data_max * 0.02
                    threshold_pct = 0.02  # Only extend above/below if dropline < 2% of data range

                    dropline_color = '#dc2626'  # Red

                    # Define dropline regions
                    dropline_regions = {
                        'hmw': ('hmw_start', 'hmw_end', 'HMW'),
                        'monomer': ('main_start', 'main_end', 'Monomer'),
                        'lmw': ('lmw_start', 'lmw_end', 'LMW')
                    }

                    for region_key in dropline_options:
                        if region_key in dropline_regions:
                            start_key, end_key, peak_name = dropline_regions[region_key]
                            if start_key in peak_areas and end_key in peak_areas:
                                start_time = peak_areas[start_key]
                                end_time = peak_areas[end_key]

                                if start_time is not None and end_time is not None:
                                    # Get y-values at dropline positions
                                    def get_y_at_time_interp(t):
                                        idx = (ts_data['time'] - t).abs().idxmin()
                                        return ts_data.loc[idx, primary_channel]

                                    y_start = get_y_at_time_interp(start_time)
                                    y_end = get_y_at_time_interp(end_time)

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

                                    # Draw droplines (50% thinner: 1.25 instead of 2.5)
                                    ax.plot([start_time, start_time], [dropline_bottom_start, dropline_top_start],
                                           color=dropline_color, linewidth=1.25, linestyle='-', alpha=0.8)
                                    ax.plot([end_time, end_time], [dropline_bottom_end, dropline_top_end],
                                           color=dropline_color, linewidth=1.25, linestyle='-', alpha=0.8)

            # Set x-axis range
            ax.set_xlim(x_axis_range)

            # Grid
            ax.grid(True, alpha=0.3, color='#f3f4f6', linewidth=0.5)
            ax.set_axisbelow(True)

            # Styling
            ax.set_facecolor('white')
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            ax.spines['left'].set_color('#d1d5db')
            ax.spines['left'].set_linewidth(0.5)
            ax.spines['bottom'].set_color('#d1d5db')
            ax.spines['bottom'].set_linewidth(0.5)

            # Tick styling
            ax.tick_params(axis='both', which='major', labelsize=8, colors='#6b7280',
                          direction='out', length=3, width=0.5)

            # Add row labels (Day X) on left side
            if col_idx == 0:
                ax.set_ylabel(f'Day {day}', fontsize=10, fontweight='bold', color='#374151')

            # Add column headers on top row
            if row_idx == 0:
                ax.set_title(condition, fontsize=10, fontweight='bold', color='#374151', pad=8)

    # Add common y-axis label
    uv_subplot_label = 'UV280' if (not channels or channels[0] == 'channel_1') else 'UV214'
    fig.text(0.02, 0.5, f'{uv_subplot_label} (AU)', va='center', rotation='vertical',
             fontsize=10, color='#374151')

    # Adjust layout to prevent overlap (leave space at bottom for x-axis label and legend)
    bottom_space = 0.12 if shading_options else 0.03
    plt.tight_layout(rect=[0.03, bottom_space, 1, 1])

    # Add common x-axis label (positioned higher up to avoid legend overlap)
    x_label_y = 0.08 if shading_options else 0.02
    fig.text(0.5, x_label_y, 'Time (Minutes)', ha='center', fontsize=10, color='#374151')

    # Add legend for shading regions (if shading is enabled) - centered below x-axis label
    if shading_options:
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor='#dc2626', alpha=0.35, label='HMW'),
            Patch(facecolor='#22c55e', alpha=0.35, label='Monomer'),
            Patch(facecolor='#3b82f6', alpha=0.35, label='LMW')
        ]
        # Add legend below x-axis label, centered, horizontal orientation
        fig.legend(handles=legend_elements, loc='lower center', ncol=3, framealpha=0.9,
                  edgecolor='#e5e7eb', fontsize=9, frameon=True, bbox_to_anchor=(0.5, 0.02))

    # Save to bytes
    img_stream = io.BytesIO()
    fig.savefig(img_stream, format='png', dpi=150, bbox_inches='tight',
               facecolor='white', edgecolor='none', pad_inches=0.1)
    plt.close(fig)
    img_stream.seek(0)

    return img_stream


def create_trend_matplotlib(molecule_id, conditions_data, width_inches=5.0, height_inches=2.0):
    """
    Create stability trend plot directly with matplotlib for PowerPoint export

    Args:
        molecule_id: Molecule identifier for title
        conditions_data: Dict mapping condition name to list of sample data
        width_inches: Plot width in inches
        height_inches: Plot height in inches

    Returns:
        BytesIO stream with PNG image
    """
    # Create figure with exact dimensions
    plt_fig, ax = plt.subplots(figsize=(width_inches, height_inches), dpi=150)

    # Color palette
    colors = ['#ec4899', '#10b981', '#3b82f6', '#f59e0b', '#8b5cf6']

    # Plot each condition
    for idx, (condition, samples) in enumerate(sorted(conditions_data.items())):
        if not samples:
            continue

        days = [s['day'] for s in samples]
        monomer_pcts = [s.get('peak_areas', {}).get('monomer_pct', 0) for s in samples]

        color = colors[idx % len(colors)]
        ax.plot(days, monomer_pcts, label=condition, color=color,
               linewidth=3, marker='o', markersize=10)

    # Title
    ax.set_title(f"{molecule_id} - Stability Trend", fontsize=14, fontweight='bold',
                color='#374151', pad=10)

    # Axis labels
    ax.set_xlabel("Day", fontsize=11, color='#374151')
    ax.set_ylabel("Monomer (%)", fontsize=11, color='#374151')

    # Y-axis range
    ax.set_ylim([0, 100])

    # Legend
    legend = ax.legend(loc='upper right', framealpha=0.9,
                      edgecolor='#e5e7eb', fancybox=False,
                      fontsize=10, frameon=True)
    legend.get_frame().set_linewidth(1)

    # Grid
    ax.grid(True, alpha=0.3, color='#f3f4f6', linewidth=1)
    ax.set_axisbelow(True)

    # Background colors
    ax.set_facecolor('white')
    plt_fig.patch.set_facecolor('white')

    # Spine styling
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#d1d5db')
    ax.spines['left'].set_linewidth(1)
    ax.spines['bottom'].set_color('#d1d5db')
    ax.spines['bottom'].set_linewidth(1)

    # Tick styling
    ax.tick_params(axis='both', which='major', labelsize=9, colors='#6b7280',
                  direction='out', length=4, width=1)

    # Save to bytes
    img_stream = io.BytesIO()
    plt_fig.savefig(img_stream, format='png', dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none', pad_inches=0.1)
    plt.close(plt_fig)
    img_stream.seek(0)

    return img_stream


def clone_slide(prs, slide_index):
    """
    Clone a slide within the presentation.

    Args:
        prs: Presentation object
        slide_index: Index of slide to clone

    Returns:
        Cloned slide object
    """
    from pptx.oxml.xmlchemy import OxmlElement
    from copy import deepcopy

    source_slide = prs.slides[slide_index]

    # Create a new blank slide with same layout
    blank_slide_layout = prs.slide_layouts[6]  # Blank layout
    new_slide = prs.slides.add_slide(blank_slide_layout)

    # Copy all shapes from source slide
    for shape in source_slide.shapes:
        el = shape.element
        newel = deepcopy(el)
        new_slide.shapes._spTree.insert_element_before(newel, 'p:extLst')

    return new_slide


def create_summary_slides(prs, molecules, template_path):
    """
    Create summary slide(s) by cloning template slide and updating with molecule data.
    Maximum 6 molecules per slide. Unused columns left blank.

    Args:
        prs: Presentation object (loaded from template)
        molecules: List of molecule IDs
        template_path: Path to template file
    """
    # Split molecules into chunks of 6
    molecule_chunks = [molecules[i:i+6] for i in range(0, len(molecules), 6)]

    print(f"\n  → Creating {len(molecule_chunks)} summary slide(s) for {len(molecules)} molecules")

    # Template slide is at index 0
    template_slide_idx = 0

    # Keep track of the original template slide index for cloning
    # We need to clone BEFORE modifying for the first chunk to keep template pristine
    pristine_template_idx = template_slide_idx

    for chunk_idx, chunk in enumerate(molecule_chunks, 1):
        print(f"    Summary slide {chunk_idx}: {', '.join(chunk)}")

        # Always clone the pristine template slide to avoid image overlap
        if chunk_idx == 1:
            # First chunk: clone the template and work on the clone
            # This keeps the original template pristine for subsequent clones
            slide = clone_slide(prs, pristine_template_idx)
            # After cloning, the new slide is at the end, move pristine_template_idx reference
            # Actually, we want to keep using index 0 as our pristine template
        else:
            # Additional chunks: clone the pristine template slide (index 0)
            slide = clone_slide(prs, pristine_template_idx)

        # Find the table shape in the slide
        table_shape = None
        for shape in slide.shapes:
            if shape.has_table:
                table_shape = shape
                break

        if not table_shape:
            print(f"      ✗ No table found in slide")
            continue

        table = table_shape.table

        # Update molecule IDs in Row 1 (columns 3-9 for up to 7 molecules in template)
        # Only update columns that have molecules - leave rest blank
        for mol_idx, molecule_id in enumerate(chunk):
            if mol_idx >= 6:  # Safety check - max 6 molecules per slide
                break
            col_idx = 3 + mol_idx  # Columns 3-8
            try:
                cell = table.cell(1, col_idx)
                cell.text = molecule_id
                # Preserve/set formatting
                if cell.text_frame.paragraphs:
                    cell.text_frame.paragraphs[0].font.size = Pt(11)
                    cell.text_frame.paragraphs[0].font.bold = True
                    cell.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
                print(f"      ✓ Updated cell for {molecule_id} at column {col_idx}")
            except Exception as e:
                print(f"      ✗ Error updating cell for {molecule_id}: {e}")

        # Note: Unused columns are left as-is (blank from template)

        # Add molecule images - overlay on Row 0
        # Calculate positions based on actual table column widths
        for mol_idx, molecule_id in enumerate(chunk):
            if mol_idx >= 6:
                break

            try:
                # Get actual column position from table
                col_idx = 3 + mol_idx

                # Calculate the X position by summing actual column widths
                x_offset = table_shape.left
                for i in range(col_idx):
                    x_offset += table.columns[i].width

                # Get the width of the current column
                col_width = table.columns[col_idx].width

                # Y position - Row 0 top with small padding
                y_pos = table_shape.top + Inches(0.05)

                # Fetch molecule image
                img_url = get_molecule_image_url(molecule_id)
                response = requests.get(img_url, timeout=10)

                if response.status_code == 200:
                    img_stream = io.BytesIO(response.content)

                    # Add image with height that fits in Row 0
                    # Use a temporary position first
                    pic = slide.shapes.add_picture(
                        img_stream,
                        Inches(0), Inches(0),  # Temporary position
                        height=Inches(1.3)
                    )

                    # Now center the image in the column
                    # Column center X position
                    col_center_x = x_offset + (col_width / 2)
                    # Image left should be center minus half the image width
                    pic.left = int(col_center_x - (pic.width / 2))
                    # Set Y position
                    pic.top = int(y_pos)

                    print(f"      ✓ Added image for {molecule_id} at column {col_idx}")
                else:
                    print(f"      ✗ Image not found for {molecule_id}")

            except Exception as e:
                print(f"      ✗ Error adding image for {molecule_id}: {e}")
                import traceback
                traceback.print_exc()

        print(f"    ✓ Summary slide {chunk_idx} updated")


def create_powerpoint(template_data: List[Dict], analysis_data: Dict) -> bytes:
    """
    Create PowerPoint presentation from analysis data

    Args:
        template_data: List of sample dictionaries from Excel template
        analysis_data: Analysis settings and metadata

    Returns:
        bytes: PowerPoint file content
    """
    print("\n" + "="*80)
    print("CREATING POWERPOINT PRESENTATION")
    print("="*80)

    # Load template presentation
    import os
    template_dir = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'template'
    )
    template_path = os.path.join(template_dir, 'Plasma Stability Report Final.pptx')

    print(f"Loading template: {template_path}")
    prs = Presentation(template_path)
    # Template already has correct dimensions (16:9 widescreen)

    # Process data
    df = pd.DataFrame(template_data)
    molecules = df['Molecule ID'].unique().tolist()
    all_result_ids = df['Result ID'].tolist()

    print(f"Molecules to export: {list(molecules)}")

    # Batch fetch all data
    batch_data = batch_fetch_samples(all_result_ids)

    # Create summary slide(s) by updating/cloning template slide
    # The first summary slide modifies the template's Slide 0 in place
    # Additional summary slides (if >6 molecules) are clones of Slide 0
    create_summary_slides(prs, molecules, template_path)

    # Create individual analysis slides for each molecule
    for molecule_id in molecules:
        print(f"\n  → Creating slide for {molecule_id}")
        mol_df = df[df['Molecule ID'] == molecule_id].copy()

        try:
            create_molecule_slide(
                prs=prs,
                molecule_id=molecule_id,
                mol_df=mol_df,
                batch_data=batch_data,
                analysis_data=analysis_data,
                x_axis_range=analysis_data.get('x_axis_range', [0, 6])
            )
            print(f"    ✓ Slide created for {molecule_id}")
        except Exception as e:
            print(f"    ✗ Error creating slide for {molecule_id}: {e}")
            import traceback
            traceback.print_exc()

    # Save to bytes
    ppt_bytes = io.BytesIO()
    prs.save(ppt_bytes)
    ppt_bytes.seek(0)

    print(f"\n✓ PowerPoint created successfully with {len(molecules)} slides")
    print("="*80 + "\n")

    return ppt_bytes.getvalue()


def create_molecule_slide(prs, molecule_id, mol_df, batch_data, analysis_data, x_axis_range=None):
    """
    Create one slide for a molecule
    Layout matches web app: Left 30% (image, trend, table), Right 70% (2 plots side by side)

    Args:
        prs: Presentation object
        molecule_id: Molecule identifier
        mol_df: DataFrame with samples for this molecule
        batch_data: Batch-fetched database data
        analysis_data: Analysis settings
        x_axis_range: X-axis range [min, max]
    """
    if x_axis_range is None:
        x_axis_range = [0, 6]
    # Add blank slide
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout

    # Calculate layout dimensions
    left_x = 0.2
    left_width = 4.75

    # Title (centered over image column, black font)
    title_box = slide.shapes.add_textbox(
        Inches(left_x), Inches(0.1),
        Inches(left_width), Inches(0.4)
    )
    title_frame = title_box.text_frame
    title_frame.text = molecule_id
    title_para = title_frame.paragraphs[0]
    title_para.font.size = Pt(28)
    title_para.font.bold = True
    title_para.font.color.rgb = RGBColor(0, 0, 0)  # Black
    title_para.alignment = PP_ALIGN.CENTER

    # Get analysis settings
    peak_mode = analysis_data.get('peak_mode', 'auto')
    channels = analysis_data.get('channels', ['channel_1'])
    shading_options = analysis_data.get('shading_options', [])
    dropline_options = analysis_data.get('dropline_options', [])

    # Process molecule data by condition
    conditions_data = {}
    conditions = sorted(mol_df['Matrix'].unique())

    # Store reference RTs for auto mode (Day 0 reference for each condition)
    reference_rts = {}

    for condition in conditions:
        cond_df = mol_df[mol_df['Matrix'] == condition].sort_values('Day')

        # First pass: Find Day 0 reference RT for auto mode
        day_0_samples = cond_df[cond_df['Day'] == 0]
        if not day_0_samples.empty:
            day_0_row = day_0_samples.iloc[0]
            result_id = day_0_row['Result ID']
            peak_rt_type = int(day_0_row.get('Peak RT Type', 0))
            user_peak_rt = day_0_row.get('Peak RT')

            # Get data for Day 0
            if result_id in batch_data and batch_data[result_id]['found']:
                peaks_df = batch_data[result_id]['peaks_df']

                # Detect main peak for Day 0
                if peak_rt_type == 0:
                    # Auto mode
                    if pd.notna(user_peak_rt):
                        peak_info = detect_main_peak(peaks_df, mode=1, reference_rt=float(user_peak_rt))
                    else:
                        peak_info = detect_main_peak(peaks_df, mode=0, reference_rt=None)
                elif peak_rt_type == 1:
                    # Manual RT
                    peak_info = detect_main_peak(peaks_df, mode=1, reference_rt=float(user_peak_rt))
                else:
                    # Highest peak
                    peak_info = detect_main_peak(peaks_df, mode=2)

                if peak_info:
                    reference_rts[condition] = peak_info['main_peak_rt']

        # Second pass: Process all samples
        samples = []
        for _, row in cond_df.iterrows():
            result_id = row['Result ID']
            day = row['Day']
            peak_rt_type = int(row.get('Peak RT Type', 0))
            user_peak_rt = row.get('Peak RT')

            # Get data from batch
            if result_id not in batch_data or not batch_data[result_id].get('found'):
                continue

            ts_data = batch_data[result_id].get('timeseries_df')
            peaks_df = batch_data[result_id].get('peaks_df')

            if ts_data is None or ts_data.empty:
                continue

            # Detect main peak based on mode (same logic as web app)
            if peak_rt_type == 0:
                # Auto mode
                if day == 0:
                    # Day 0: Use reference
                    if condition in reference_rts:
                        peak_info = detect_main_peak(peaks_df, mode=1, reference_rt=reference_rts[condition])
                    else:
                        if pd.notna(user_peak_rt):
                            peak_info = detect_main_peak(peaks_df, mode=1, reference_rt=float(user_peak_rt))
                        else:
                            peak_info = detect_main_peak(peaks_df, mode=0, reference_rt=None)
                else:
                    # Day 3+: Use Day 0 reference
                    ref_rt = reference_rts.get(condition)
                    if ref_rt:
                        peak_info = detect_main_peak(peaks_df, mode=0, reference_rt=ref_rt)
                    else:
                        peak_info = detect_main_peak(peaks_df, mode=2)

            elif peak_rt_type == 1:
                # Manual RT
                if pd.notna(user_peak_rt):
                    peak_info = detect_main_peak(peaks_df, mode=1, reference_rt=float(user_peak_rt))
                else:
                    peak_info = detect_main_peak(peaks_df, mode=2)

            else:
                # Highest peak (mode 2)
                peak_info = detect_main_peak(peaks_df, mode=2)

            # Calculate peak areas
            peak_areas = None
            if peak_info:
                peak_areas = calculate_peak_areas(peaks_df, peak_info['main_peak_index'])

            if peak_areas:
                samples.append({
                    'day': day,
                    'timeseries_df': ts_data,
                    'peak_areas': peak_areas
                })

        if samples:
            conditions_data[condition] = sorted(samples, key=lambda x: x['day'])

    # Calculate positions based on plot alignment
    plot_y = 0.3  # Plots centered vertically on 7.5" slide
    plot_height = 6.9
    plot_bottom = plot_y + plot_height  # = 7.2"

    # Table positioned so bottom aligns with plot bottom
    table_height = 1.5
    table_y = plot_bottom - table_height  # = 5.7"

    # Image centered vertically between title bottom (0.5") and table top
    title_bottom = 0.5
    image_height = 2.75  # Changed from 2.5"
    table_header_height = 0.3
    table_top = table_y - table_header_height
    image_y = (title_bottom + table_top) / 2 - (image_height / 2)

    # Image centered horizontally in left column (left_x to left_x + left_width)
    # Will be calculated after image is loaded to get actual width

    # Download and add molecule image (aspect ratio locked, centered in left column)
    try:
        image_url = get_molecule_image_url(molecule_id)
        if image_url.startswith('http'):
            response = requests.get(image_url, timeout=10)
            if response.status_code == 200:
                img_stream = io.BytesIO(response.content)
                # Add picture with locked aspect ratio (only height specified)
                pic = slide.shapes.add_picture(
                    img_stream,
                    Inches(0), Inches(0),  # Temp position
                    height=Inches(image_height)
                )
                # Center horizontally in left column
                pic.left = Inches(left_x + (left_width - pic.width / 914400) / 2)  # 914400 EMUs per inch
                pic.top = Inches(image_y)
    except Exception as e:
        print(f"    Warning: Could not add image for {molecule_id}: {e}")

    # Add trend plot below image
    show_trend = analysis_data.get('show_trend', False)
    trend_y = image_y + image_height + 0.2
    trend_width = 5.0
    trend_height = 2.0

    if show_trend and conditions_data:
        try:
            # Create trend plot directly with matplotlib
            trend_stream = create_trend_matplotlib(molecule_id, conditions_data,
                                                   width_inches=trend_width, height_inches=trend_height)

            if trend_stream:
                slide.shapes.add_picture(
                    trend_stream,
                    Inches(left_x), Inches(trend_y),
                    width=Inches(trend_width),
                    height=Inches(trend_height)
                )
                print(f"    ✓ Added trend plot (matplotlib)")
        except Exception as e:
            print(f"    Warning: Could not add trend plot: {e}")

    # RIGHT SIDE: Chromatogram plots (overlay or subplots mode)
    right_x_start = left_x + left_width + 0.2
    plot_mode = analysis_data.get('plot_mode', 'overlay')

    if plot_mode == 'subplots':
        # Subplot mode: Create single 3×2 grid
        plot_width = 8.0
        try:
            img_stream = create_chromatogram_subplots_matplotlib(
                conditions_data=conditions_data,
                channels=channels,
                x_axis_range=x_axis_range,
                width_inches=plot_width,
                height_inches=plot_height,
                shading_options=shading_options,
                dropline_options=dropline_options
            )

            if img_stream:
                slide.shapes.add_picture(
                    img_stream,
                    Inches(right_x_start), Inches(plot_y),
                    width=Inches(plot_width),
                    height=Inches(plot_height)
                )
                print(f"    ✓ Added subplot grid (matplotlib)")
        except Exception as e:
            print(f"    ✗ Error creating subplot grid: {e}")
    else:
        # Overlay mode: Two plots side by side (original behavior)
        plot_width = 4.0
        for idx, condition in enumerate(sorted(conditions)):
            samples = conditions_data.get(condition, [])
            if not samples:
                continue

            # Position: side by side (idx 0 = left, idx 1 = right plot shifted 0.5" left)
            x_pos = right_x_start + (idx * (plot_width - 0.3))

            # Create chromatogram plot directly with matplotlib
            try:
                img_stream = create_chromatogram_matplotlib(
                    condition_name=condition,
                    sample_data=samples,
                    channels=channels,
                    x_axis_range=x_axis_range,
                    width_inches=plot_width,
                    height_inches=plot_height,
                    shading_options=shading_options,
                    dropline_options=dropline_options
                )

                if img_stream:
                    slide.shapes.add_picture(
                        img_stream,
                        Inches(x_pos), Inches(plot_y),
                        width=Inches(plot_width),
                        height=Inches(plot_height)
                    )
                    print(f"    ✓ Added plot for {condition} (matplotlib)")
            except Exception as e:
                print(f"    ✗ Error creating plot for {condition}: {e}")
                # Add placeholder text if plot creation fails
                plot_box = slide.shapes.add_textbox(
                    Inches(x_pos), Inches(plot_y),
                    Inches(plot_width), Inches(plot_height)
                )
                plot_frame = plot_box.text_frame
                plot_frame.text = f"[{condition} Chromatogram Plot]\n\nError: {str(e)}"
                plot_frame.paragraphs[0].alignment = PP_ALIGN.CENTER

    # Add results table (bottom aligned with plot bottom at 7.2")
    table_data = create_results_table_data(conditions_data)
    if table_data:
        # Add table section header above table
        table_header_y = table_y - 0.3
        table_header = slide.shapes.add_textbox(
            Inches(left_x), Inches(table_header_y),
            Inches(left_width), Inches(0.3)
        )
        table_header_frame = table_header.text_frame
        table_header_frame.text = "Monomer % by SEC"
        para = table_header_frame.paragraphs[0]
        para.font.size = Pt(16)  # Changed from 14pt
        para.font.bold = True
        para.font.color.rgb = RGBColor(55, 65, 81)  # #374151

        add_results_table(slide, table_data, left_x, table_y, left_width)


def create_results_table_data(conditions_data):
    """Create data for results table"""
    table_data = []

    for condition, samples in sorted(conditions_data.items()):
        row = {'Condition': condition}
        for sample in samples:
            day = sample['day']
            peak_areas = sample.get('peak_areas')
            if peak_areas:
                monomer_pct = peak_areas.get('monomer_pct', 0)
                row[f'D{day}'] = f"{monomer_pct:.1f}%"
            else:
                row[f'D{day}'] = "N/A"
        table_data.append(row)

    return table_data


def add_results_table(slide, table_data, x_position=0.2, y_position=5.1, width=4.75):
    """Add results table to slide with PowerPoint's Medium Style 1"""
    if not table_data:
        return

    # Get all day columns
    all_days = set()
    for row in table_data:
        all_days.update([k for k in row.keys() if k.startswith('D')])
    all_days = sorted(all_days, key=lambda x: int(x[1:]))

    rows = len(table_data) + 1  # +1 for header
    cols = len(all_days) + 1  # +1 for condition column

    # Create table
    table_shape = slide.shapes.add_table(
        rows, cols,
        Inches(x_position), Inches(y_position),
        Inches(width), Inches(1.5)
    )
    table = table_shape.table

    # Apply PowerPoint's built-in Medium Style 1
    # Access the XML element to set the style
    graphic_frame = table_shape._element
    tbl = graphic_frame.graphic.graphicData.tbl

    # Find the tableStyleId element and set its text to Medium Style 1
    ns = {'a': 'http://schemas.openxmlformats.org/drawingml/2006/main'}
    style_elem = tbl.tblPr.find('.//a:tableStyleId', ns)
    if style_elem is not None:
        style_elem.text = "{793D81CF-94F2-401A-BA57-92F5A7B2D0C5}"  # Medium Style 1

    # Enable first row formatting
    table.first_row = True

    # Header row text
    table.cell(0, 0).text = "Matrix"
    for col_idx, day in enumerate(all_days):
        table.cell(0, col_idx + 1).text = day

    # Set header row font size to 16pt
    for col_idx in range(cols):
        cell = table.cell(0, col_idx)
        cell.text_frame.paragraphs[0].font.size = Pt(16)

    # Data rows
    for row_idx, row_data in enumerate(table_data):
        # First column (Condition)
        cell = table.cell(row_idx + 1, 0)
        cell.text = row_data['Condition']
        cell.text_frame.paragraphs[0].font.size = Pt(14)

        # Data columns
        for col_idx, day in enumerate(all_days):
            value = row_data.get(day, "N/A")
            cell = table.cell(row_idx + 1, col_idx + 1)
            cell.text = value
            # Center align the data
            cell.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
            cell.text_frame.paragraphs[0].font.size = Pt(14)

def export_molecule_data_to_ppt(
    molecule_id: str,
    conditions_data: Dict,
    image_url: str
) -> dict:
    """
    Export single molecule data (for future enhancement)

    Args:
        molecule_id: Molecule identifier
        conditions_data: Conditions and sample data
        image_url: URL to molecule image

    Returns:
        dict: Export data for PowerPoint generation
    """
    return {
        'molecule_id': molecule_id,
        'image_url': image_url,
        'conditions': list(conditions_data.keys()),
        'sample_count': sum(len(samples) for samples in conditions_data.values())
    }
