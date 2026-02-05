"""
Enhanced PowerPoint Export
Generate PowerPoint with automated summary slides populated with metrics
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.oxml.xmlchemy import OxmlElement
import io
import pandas as pd
from typing import Dict, List, Tuple
from copy import deepcopy
from datetime import datetime
import requests

from .ppt_export import (
    create_chromatogram_matplotlib,
    create_trend_matplotlib,
    clone_slide
)
from .image_helper import get_molecule_image_url


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """Convert hex color to RGB tuple"""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def set_cell_color(cell, hex_color: str):
    """Set cell background color"""
    r, g, b = hex_to_rgb(hex_color)
    fill = cell.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(r, g, b)


def create_summary_slides_enhanced(
    prs,
    slide_config: Dict[int, List[Dict]],
    metrics_dict: Dict[str, Dict],
    classifications: Dict[str, Dict],
    template_path: str
):
    """
    Create and populate summary slides with automated metrics

    Args:
        prs: Presentation object
        slide_config: Dict from summary_config_parser {slide_num: [molecule_configs]}
        metrics_dict: Dict from metrics_calculator
        classifications: Dict from stability_classifier
        template_path: Path to template file
    """
    print(f"\n=== Creating Enhanced Summary Slides ===")
    print(f"   → {len(slide_config)} slide(s) to create")

    template_slide_idx = 0

    for slide_num in sorted(slide_config.keys()):
        molecules = slide_config[slide_num]

        print(f"\n   Slide {slide_num}: {[m['molecule_id'] for m in molecules]}")

        # Clone template for all slides (template slide at index 0 will be removed later)
        slide = clone_slide(prs, template_slide_idx)

        # Find table
        table_shape = None
        for shape in slide.shapes:
            if shape.has_table:
                table_shape = shape
                break

        if not table_shape:
            print(f"      ✗ No table found")
            continue

        table = table_shape.table

        # Populate table with metrics
        populate_summary_table(
            table=table,
            molecules=molecules,
            metrics_dict=metrics_dict,
            classifications=classifications
        )

        # Add molecule images
        add_molecule_images_to_slide(
            slide=slide,
            table_shape=table_shape,
            table=table,
            molecules=molecules
        )

        # Detailed peak results table moved to separate slide (see create_summary_tables_slide below)

        print(f"      ✓ Slide {slide_num} completed")

    # Note: Leaving template slide in place to avoid corruption
    # TODO: Find safer way to remove template slide in future version


def populate_summary_table(
    table,
    molecules: List[Dict],
    metrics_dict: Dict[str, Dict],
    classifications: Dict[str, Dict]
):
    """
    Populate summary table with calculated metrics

    Table structure (7 rows × 9 columns):
    Row 0: Images (overlaid on top)
    Row 1: Molecule IDs
    Row 2: Starting Material %
    Row 3: Plasma D0 %
    Row 4: Plasma D3 %
    Row 5: Plasma D7 %
    Row 6: Monomer Loss D0→D7
    """
    print("      → Populating table cells...")

    for molecule_info in molecules:
        position = molecule_info['position']
        molecule_id = molecule_info['molecule_id']
        label = molecule_info.get('label', '')

        # Column index: positions 1-6 → columns 3-8
        col_idx = 2 + position

        if col_idx > 8:  # Safety check
            continue

        # Get metrics for this molecule
        metrics = metrics_dict.get(molecule_id, {})
        classification_info = classifications.get(molecule_id, {})

        # Row 1: Molecule ID (with optional label)
        display_name = label if label else molecule_id
        set_cell_text(table.cell(1, col_idx), display_name, bold=True, size=11)

        # Row 2: Starting Material % (D0 control non-plasma) - NO decimals
        starting_pct = metrics.get('starting_pct')
        set_cell_text(table.cell(2, col_idx), format_pct_whole(starting_pct), size=11)

        # Row 3: Plasma D0 % - NO decimals
        plasma_d0 = metrics.get('plasma_d0')
        set_cell_text(table.cell(3, col_idx), format_pct_whole(plasma_d0), size=11)

        # Row 4: Plasma D3 % - NO decimals
        plasma_d3 = metrics.get('plasma_d3')
        set_cell_text(table.cell(4, col_idx), format_pct_whole(plasma_d3), size=11)

        # Row 5: Plasma D7 % - NO decimals
        plasma_d7 = metrics.get('plasma_d7')
        set_cell_text(table.cell(5, col_idx), format_pct_whole(plasma_d7), size=11)

        # Row 6: Monomer Loss D0→D7 (with color coding) - 1 decimal
        loss_d0_d7 = metrics.get('loss_d0_d7')
        cell_6 = table.cell(6, col_idx)
        set_cell_text(cell_6, format_pct(loss_d0_d7), size=11, bold=True)

        # Apply color coding based on loss
        if loss_d0_d7 is not None:
            color = get_loss_color(loss_d0_d7)
            set_cell_color(cell_6, color)

        print(f"         ✓ {molecule_id}: Starting {format_pct(starting_pct)}, D7 {format_pct(plasma_d7)}, Loss {format_pct(loss_d0_d7)}")


def set_cell_text(cell, text: str, bold: bool = False, size: int = 11, align=PP_ALIGN.CENTER):
    """Set cell text with formatting"""
    cell.text = text

    if cell.text_frame.paragraphs:
        paragraph = cell.text_frame.paragraphs[0]
        paragraph.font.size = Pt(size)
        paragraph.font.bold = bold
        paragraph.alignment = align


def format_pct(value) -> str:
    """Format percentage value for display (1 decimal place)"""
    if value is None:
        return "N/A"
    return f"{value:.1f}"


def format_pct_whole(value) -> str:
    """Format percentage value as whole number (no decimals)"""
    if value is None:
        return "N/A"
    return f"{value:.0f}"


def get_loss_color(loss_pct: float) -> str:
    """Get color code based on loss percentage (updated thresholds)"""
    if loss_pct < 5.0:
        return '#C6EFCE'  # Light green
    elif loss_pct < 10.0:
        return '#FFEB9C'  # Light yellow
    else:
        return '#FFC7CE'  # Light red


def get_monomer_color(monomer_pct: float) -> str:
    """Get color for Monomer % table"""
    if monomer_pct >= 95.0:
        return '#C6EFCE'  # Light green (Excellent)
    elif monomer_pct >= 90.0:
        return '#FFEB9C'  # Light yellow (Good)
    else:
        return '#FFC7CE'  # Light red (Poor)


def get_aggregate_color(aggregate_pct: float) -> str:
    """Get color for Aggregate % (HMW) table"""
    if aggregate_pct <= 5.0:
        return '#C6EFCE'  # Light green (Good)
    elif aggregate_pct <= 10.0:
        return '#FFEB9C'  # Light yellow (Medium)
    else:
        return '#FFC7CE'  # Light red (High)


def get_fragment_color(fragment_pct: float) -> str:
    """Get color for Fragment % (LMW) table"""
    if fragment_pct < 2.0:
        return '#C6EFCE'  # Light green (Good)
    elif fragment_pct <= 5.0:
        return '#FFEB9C'  # Light yellow (Medium)
    else:
        return '#FFC7CE'  # Light red (High)


def get_change_color(change_pct: float) -> str:
    """Get color for Change in Monomer % table

    Green: -5% to 0% and greater (gain or small loss) - excellent
    Yellow: -5% to -10% loss - moderate concern
    Red: < -10% loss - problematic
    """
    if change_pct >= -5.0:
        return '#C6EFCE'  # Light green (-5% to 0% and positive values)
    elif change_pct >= -10.0:
        return '#FFEB9C'  # Light yellow (-5% to -10%)
    else:
        return '#FFC7CE'  # Light red (< -10%)


def create_detailed_peak_table(
    slide,
    table_shape,
    table,
    molecules: List[Dict],
    metrics_dict: Dict[str, Dict]
):
    """
    Add detailed peak results table below the main summary table

    Shows: Start/Stop times, Area, % for HMW/Monomer/LMW for each molecule

    Args:
        slide: Slide object
        table_shape: Main table shape object
        table: Main table object
        molecules: List of molecule configs
        metrics_dict: Metrics dictionary
    """
    print("      → Adding detailed peak results table...")

    # Calculate position below main table
    main_table_bottom = table_shape.top + table_shape.height
    detail_table_top = main_table_bottom + Inches(0.3)

    # Create table (7 rows × positions count + 2)
    num_molecules = len(molecules)
    num_cols = num_molecules + 2  # Label column + units column + molecule columns
    num_rows = 8  # Header + 7 data rows

    table_width = Inches(9.0)
    table_height = Inches(2.5)
    table_left = Inches(1.5)

    detail_table_shape = slide.shapes.add_table(
        num_rows, num_cols,
        table_left, detail_table_top,
        table_width, table_height
    )
    detail_table = detail_table_shape.table

    # Set column widths
    detail_table.columns[0].width = Inches(2.0)  # Label column
    detail_table.columns[1].width = Inches(0.8)  # Units column
    for i in range(2, num_cols):
        detail_table.columns[i].width = Inches((table_width / 914400 - 2.8) / num_molecules)

    # Header row
    set_cell_text(detail_table.cell(0, 0), "Parameter", bold=True, size=10)
    set_cell_text(detail_table.cell(0, 1), "Units", bold=True, size=10)
    detail_table.cell(0, 0).fill.solid()
    detail_table.cell(0, 0).fill.fore_color.rgb = RGBColor(68, 114, 196)
    detail_table.cell(0, 1).fill.solid()
    detail_table.cell(0, 1).fill.fore_color.rgb = RGBColor(68, 114, 196)

    for col_idx, molecule_info in enumerate(molecules, 2):
        label = molecule_info.get('label', molecule_info['molecule_id'])
        set_cell_text(detail_table.cell(0, col_idx), label, bold=True, size=9)
        detail_table.cell(0, col_idx).fill.solid()
        detail_table.cell(0, col_idx).fill.fore_color.rgb = RGBColor(68, 114, 196)

    # Row labels
    row_labels = [
        ("HMW Start Time", "min"),
        ("HMW End Time", "min"),
        ("Monomer Start Time", "min"),
        ("Monomer End Time", "min"),
        ("LMW Start Time", "min"),
        ("LMW End Time", "min"),
        ("Total Area", "AU·min")
    ]

    for row_idx, (label, unit) in enumerate(row_labels, 1):
        set_cell_text(detail_table.cell(row_idx, 0), label, size=9)
        set_cell_text(detail_table.cell(row_idx, 1), unit, size=8)
        detail_table.cell(row_idx, 0).fill.solid()
        detail_table.cell(row_idx, 0).fill.fore_color.rgb = RGBColor(217, 225, 242)
        detail_table.cell(row_idx, 1).fill.solid()
        detail_table.cell(row_idx, 1).fill.fore_color.rgb = RGBColor(217, 225, 242)

    # Fill data for each molecule (using Plasma D7 data)
    for col_idx, molecule_info in enumerate(molecules, 2):
        molecule_id = molecule_info['molecule_id']
        metrics = metrics_dict.get(molecule_id, {})

        # Get Plasma D7 peak_areas (most relevant timepoint)
        plasma_d7_areas = metrics.get('plasma_d7_peak_areas')  # We'll need to store this

        if plasma_d7_areas:
            values = [
                format_time(plasma_d7_areas.get('hmw_start')),
                format_time(plasma_d7_areas.get('hmw_end')),
                format_time(plasma_d7_areas.get('main_start')),
                format_time(plasma_d7_areas.get('main_end')),
                format_time(plasma_d7_areas.get('lmw_start')),
                format_time(plasma_d7_areas.get('lmw_end')),
                format_area(plasma_d7_areas.get('total_area'))
            ]
        else:
            values = ["N/A"] * 7

        for row_idx, value in enumerate(values, 1):
            set_cell_text(detail_table.cell(row_idx, col_idx), value, size=8)

    print(f"      ✓ Detailed peak table added")


def format_time(value) -> str:
    """Format time value for display"""
    if value is None:
        return "N/A"
    return f"{value:.2f}"


def format_area(value) -> str:
    """Format area value for display"""
    if value is None:
        return "N/A"
    return f"{value:.1f}"


def add_molecule_images_to_slide(
    slide,
    table_shape,
    table,
    molecules: List[Dict]
):
    """
    Add molecule structure images overlaid on Row 0 of table
    Also adds annotation text above images if provided

    Args:
        slide: Slide object
        table_shape: Table shape object
        table: Table object
        molecules: List of molecule configs with position, molecule_id, and optional annotation
    """
    print("      → Adding molecule images...")

    for molecule_info in molecules:
        position = molecule_info['position']
        molecule_id = molecule_info['molecule_id']
        annotation = molecule_info.get('annotation', '')
        col_idx = 2 + position

        if col_idx > 8:
            continue

        try:
            # Calculate X position by summing column widths
            x_offset = table_shape.left
            for i in range(col_idx):
                x_offset += table.columns[i].width

            col_width = table.columns[col_idx].width
            col_center_x = x_offset + (col_width / 2)

            # Base y position for image
            y_pos = table_shape.top + Inches(0.05)

            # If annotation exists, add text box above image
            if annotation and annotation.strip():
                annotation_y = table_shape.top - Inches(0.3)
                text_box = slide.shapes.add_textbox(
                    int(x_offset),
                    int(annotation_y),
                    int(col_width),
                    Inches(0.25)
                )
                text_frame = text_box.text_frame
                text_frame.text = annotation.strip()
                text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
                text_frame.paragraphs[0].font.size = Pt(9)
                text_frame.paragraphs[0].font.bold = True
                text_frame.paragraphs[0].font.color.rgb = RGBColor(55, 65, 81)  # Gray-700
                print(f"         ✓ Annotation added: '{annotation}' for {molecule_id}")

            # Fetch image
            img_url = get_molecule_image_url(molecule_id)
            response = requests.get(img_url, timeout=10)

            if response.status_code == 200:
                img_stream = io.BytesIO(response.content)

                # Add image
                pic = slide.shapes.add_picture(
                    img_stream,
                    Inches(0), Inches(0),
                    height=Inches(1.3)
                )

                # Center in column
                pic.left = int(col_center_x - (pic.width / 2))
                pic.top = int(y_pos)

                print(f"         ✓ Image added for {molecule_id}")
            else:
                print(f"         ⚠ Image not found for {molecule_id}")

        except Exception as e:
            print(f"         ✗ Error adding image for {molecule_id}: {e}")


def create_comparison_slide(
    prs,
    rankings: List[Dict],
    metrics_dict: Dict[str, Dict]
):
    """
    Create comparison slide showing ranked stability data

    Args:
        prs: Presentation object
        rankings: List from stability_classifier.rank_molecules
        metrics_dict: Dict from metrics_calculator
    """
    print("\n   → Creating Comparison Slide...")

    # Add blank slide
    blank_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(blank_layout)

    # Add title
    title_box = slide.shapes.add_textbox(
        Inches(0.5), Inches(0.3),
        Inches(12.33), Inches(0.6)
    )
    title_frame = title_box.text_frame
    title_frame.text = "Stability Comparison - Ranked by Performance"
    paragraph = title_frame.paragraphs[0]
    paragraph.font.size = Pt(28)
    paragraph.font.bold = True
    paragraph.font.color.rgb = RGBColor(55, 65, 81)
    paragraph.alignment = PP_ALIGN.CENTER

    # Create comparison table
    # Position: centered, below title
    table_left = Inches(1.0)
    table_top = Inches(1.2)
    table_width = Inches(11.33)
    table_height = Inches(5.5)

    num_rows = len(rankings) + 1  # Header + data rows
    num_cols = 7  # Rank, Molecule, Starting %, D7 %, Loss %, Score, Classification

    table_shape = slide.shapes.add_table(
        num_rows, num_cols,
        table_left, table_top,
        table_width, table_height
    )
    table = table_shape.table

    # Set column widths
    table.columns[0].width = Inches(0.8)  # Rank
    table.columns[1].width = Inches(2.0)  # Molecule
    table.columns[2].width = Inches(1.5)  # Starting %
    table.columns[3].width = Inches(1.5)  # D7 %
    table.columns[4].width = Inches(1.5)  # Loss %
    table.columns[5].width = Inches(1.5)  # Score
    table.columns[6].width = Inches(2.5)  # Classification

    # Header row
    headers = ['Rank', 'Molecule ID', 'Starting %', 'D7 Plasma %', 'Loss %', 'Score', 'Classification']
    for col_idx, header in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.text = header
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(68, 114, 196)
        paragraph = cell.text_frame.paragraphs[0]
        paragraph.font.size = Pt(11)
        paragraph.font.bold = True
        paragraph.font.color.rgb = RGBColor(255, 255, 255)
        paragraph.alignment = PP_ALIGN.CENTER

    # Data rows
    for row_idx, ranking in enumerate(rankings, 1):
        molecule_id = ranking['molecule_id']

        # Rank
        set_cell_text(table.cell(row_idx, 0), str(ranking['rank']), size=11)

        # Molecule ID
        set_cell_text(table.cell(row_idx, 1), molecule_id, size=10)

        # Starting %
        set_cell_text(table.cell(row_idx, 2), format_pct(ranking.get('starting_pct')), size=10)

        # D7 Plasma %
        set_cell_text(table.cell(row_idx, 3), format_pct(ranking.get('plasma_d7')), size=10)

        # Loss %
        loss_cell = table.cell(row_idx, 4)
        set_cell_text(loss_cell, format_pct(ranking.get('loss_d0_d7')), size=10, bold=True)

        # Color code loss cell
        if ranking.get('loss_d0_d7') is not None:
            color = get_loss_color(ranking['loss_d0_d7'])
            set_cell_color(loss_cell, color)

        # Score
        set_cell_text(table.cell(row_idx, 5), format_pct(ranking.get('stability_score')), size=10)

        # Classification
        class_cell = table.cell(row_idx, 6)
        set_cell_text(class_cell, ranking['classification'], size=10, bold=True)

        # Color code classification cell
        set_cell_color(class_cell, ranking['color'])

    print(f"      ✓ Comparison table created with {len(rankings)} molecules")


def clone_slide_from_template(dest_prs, source_prs, slide_index):
    """
    Clone a slide from a source presentation to a destination presentation.

    Args:
        dest_prs: Destination presentation object
        source_prs: Source presentation object to copy from
        slide_index: Index of slide to clone from source

    Returns:
        Cloned slide object in destination presentation
    """
    source_slide = source_prs.slides[slide_index]

    # Create a new blank slide in destination
    blank_slide_layout = dest_prs.slide_layouts[6]  # Blank layout
    new_slide = dest_prs.slides.add_slide(blank_slide_layout)

    # Copy all shapes from source slide
    for shape in source_slide.shapes:
        el = shape.element
        newel = deepcopy(el)
        new_slide.shapes._spTree.insert_element_before(newel, 'p:extLst')

    return new_slide


def create_summary_tables_from_template(
    prs,
    molecule_data: Dict[str, Dict],
    template_data: List[Dict]
):
    """
    Create summary table slides using the 'Results Table Summary.pptx' template.

    Copies 4 template slides (1 per table) and fills in the data:
    1. % Aggregate by SEC (HMW)
    2. % Monomer by SEC
    3. % Fragment by SEC (LMW)
    4. Change in % Monomer (from Buffer D0 Baseline)

    Args:
        prs: Main presentation object to add slides to
        molecule_data: Dict mapping molecule_id to conditions data
        template_data: List of dicts from uploaded Excel template (preserves upload order)
    """
    print("\n   → Creating Summary Tables from template...")

    # Load the template with the 4 table slides
    import os
    template_dir = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'template'
    )
    template_path = os.path.join(template_dir, 'Results Table Summary.pptx')

    if not os.path.exists(template_path):
        print(f"      ✗ Template not found: {template_path}")
        return

    print(f"      Loading template: {template_path}")
    template_prs = Presentation(template_path)

    if len(template_prs.slides) < 2:
        print(f"      ✗ Expected at least 2 slides in template, found {len(template_prs.slides)}")
        return

    print(f"      Found {len(template_prs.slides)} slide(s) in template")

    # Prepare data for all 4 tables
    # Use template_data to preserve molecule upload order (CRITICAL FIX)
    template_df = pd.DataFrame(template_data)
    molecule_ids = template_df['Molecule ID'].unique().tolist()
    print(f"      Molecule order from template: {molecule_ids}")

    # Build table data (same logic as components/summary_tables.py)
    aggregate_data = []
    fragment_data = []
    monomer_data = []
    change_data = []

    for mol_id in molecule_ids:
        mol_info = molecule_data[mol_id]
        conditions = mol_info.get('conditions', {})

        def get_metric(condition, day, metric_name):
            cond_data = conditions.get(condition, {})
            day_data = cond_data.get(day, {})
            if not day_data:
                day_data = cond_data.get(str(day), {})  # Try string key
            if not day_data:
                return None
            if 'peak_areas' in day_data:
                return day_data['peak_areas'].get(metric_name)
            return day_data.get(metric_name)

        # Get Buffer D0 baseline for change calculation
        buffer_d0_monomer = get_metric('Buffer', 0, 'monomer_pct')

        # Build rows - each row is [Molecule, Plasma D0, Plasma D3, Plasma D7, Buffer D0, Buffer D3, Buffer D7]
        agg_row = [mol_id]
        frag_row = [mol_id]
        mono_row = [mol_id]
        change_row = [mol_id]

        for day in [0, 3, 7]:
            # Plasma values
            plasma_agg = get_metric('Plasma', day, 'hmw_pct')   # High MW (peaks BEFORE monomer, earlier RT)
            plasma_frag = get_metric('Plasma', day, 'lmw_pct')  # Low MW (peaks AFTER monomer, later RT)
            plasma_mono = get_metric('Plasma', day, 'monomer_pct')

            # Debug output for first molecule
            if mol_id == molecule_ids[0] and day == 0:
                print(f"\n=== PPT EXPORT VERIFICATION: {mol_id} Plasma D{day} ===")
                print(f"  HMW (Aggregate): {plasma_agg}% (peaks with RT < monomer RT)")
                print(f"  Monomer:         {plasma_mono}%")
                print(f"  LMW (Fragment):  {plasma_frag}% (peaks with RT > monomer RT)")
                print(f"  Sum:             {(plasma_agg or 0) + (plasma_mono or 0) + (plasma_frag or 0)}%")

            agg_row.append(f"{plasma_agg:.1f}%" if plasma_agg is not None else 'N/A')
            frag_row.append(f"{plasma_frag:.1f}%" if plasma_frag is not None else 'N/A')
            mono_row.append(f"{plasma_mono:.1f}%" if plasma_mono is not None else 'N/A')

            if plasma_mono is not None and buffer_d0_monomer is not None:
                change = plasma_mono - buffer_d0_monomer
                change_row.append(f"{change:+.1f}%")
            else:
                change_row.append('N/A')

        for day in [0, 3, 7]:
            # Buffer values
            buffer_agg = get_metric('Buffer', day, 'hmw_pct')
            buffer_frag = get_metric('Buffer', day, 'lmw_pct')
            buffer_mono = get_metric('Buffer', day, 'monomer_pct')

            agg_row.append(f"{buffer_agg:.1f}%" if buffer_agg is not None else 'N/A')
            frag_row.append(f"{buffer_frag:.1f}%" if buffer_frag is not None else 'N/A')
            mono_row.append(f"{buffer_mono:.1f}%" if buffer_mono is not None else 'N/A')

            if buffer_mono is not None and buffer_d0_monomer is not None:
                change = buffer_mono - buffer_d0_monomer
                change_row.append(f"{change:+.1f}%")
            else:
                change_row.append('N/A')

        # IMPORTANT: Verify correct data goes to correct array
        # agg_row contains HMW% data (hmw_pct)
        # frag_row contains LMW% data (lmw_pct)
        # mono_row contains Monomer% data (monomer_pct)
        # change_row contains Change% data (monomer - buffer_d0_monomer)
        aggregate_data.append(agg_row)   # HMW% → Aggregate table
        fragment_data.append(frag_row)   # LMW% → Fragment table
        monomer_data.append(mono_row)    # Monomer% → Monomer table
        change_data.append(change_row)   # Change% → Change table

    # Map tables to template slides
    # ATTEMPTING DIFFERENT ROTATION - LMW table left alone
    slide_tables_mapping = [
        {
            'slide_idx': 0,
            'tables': [
                # "% Aggregate" position - trying monomer_data
                {'table_idx': 0, 'data': monomer_data, 'name': "% Aggregate by SEC (HMW)"},
                # "% Monomer" position - trying change_data
                {'table_idx': 1, 'data': change_data, 'name': "% Monomer by SEC"}
            ]
        },
        {
            'slide_idx': 1,
            'tables': [
                # Fragment left alone
                {'table_idx': 0, 'data': fragment_data, 'name': "% Fragment by SEC (LMW)"},
                # "Change in % Monomer" position - trying aggregate_data
                {'table_idx': 1, 'data': aggregate_data, 'name': "Change in % Monomer"}
            ]
        }
    ]

    # Process each slide
    for slide_mapping in slide_tables_mapping:
        template_slide_idx = slide_mapping['slide_idx']
        tables_info = slide_mapping['tables']

        print(f"      Processing template slide {template_slide_idx + 1}...")

        # Clone the template slide from source presentation
        try:
            slide = clone_slide_from_template(prs, template_prs, template_slide_idx)
        except Exception as e:
            print(f"      ✗ Error cloning slide {template_slide_idx}: {e}")
            import traceback
            traceback.print_exc()
            continue

        # Find all tables in the slide
        table_shapes = []
        for shape in slide.shapes:
            if shape.has_table:
                table_shapes.append(shape)

        if len(table_shapes) < len(tables_info):
            print(f"      ✗ Expected {len(tables_info)} tables in slide {template_slide_idx}, found {len(table_shapes)}")
            continue

        print(f"      Found {len(table_shapes)} table(s) in slide")

        # Populate each table
        for table_info in tables_info:
            table_idx = table_info['table_idx']
            table_data = table_info['data']
            table_name = table_info['name']

            print(f"         Processing: {table_name}")

            if table_idx >= len(table_shapes):
                print(f"         ✗ Table index {table_idx} out of range")
                continue

            table_shape = table_shapes[table_idx]
            table = table_shape.table

            # Expected columns: Molecule, Plasma D0, Plasma D3, Plasma D7, Buffer D0, Buffer D3, Buffer D7
            expected_cols = 7

            # Verify table has correct structure
            if table.columns is None or len(table.columns) < expected_cols:
                print(f"         ✗ Table has insufficient columns: {len(table.columns) if table.columns else 0} (expected {expected_cols})")
                continue

            # Conditional formatting disabled - no cell shading
            # color_func = None
            # if 'Aggregate' in table_name or 'HMW' in table_name:
            #     color_func = get_aggregate_color
            # elif 'Monomer' in table_name and 'Change' not in table_name:
            #     color_func = get_monomer_color
            # elif 'Fragment' in table_name or 'LMW' in table_name:
            #     color_func = get_fragment_color
            # elif 'Change' in table_name:
            #     color_func = get_change_color

            # Populate table rows (skip header rows 0 and 1)
            num_rows = len(table.rows)
            for row_idx, row_data in enumerate(table_data):
                actual_row_idx = row_idx + 2  # +2 to skip two header rows

                if actual_row_idx >= num_rows:
                    print(f"         ! Not enough rows in template for molecule {row_data[0]}")
                    break

                # Fill each cell in the row
                for col_idx, value in enumerate(row_data):
                    if col_idx < expected_cols:
                        cell = table.cell(actual_row_idx, col_idx)
                        set_cell_text(cell, str(value), size=10)

                        # Cell shading disabled - no conditional formatting applied
                        # if col_idx > 0 and color_func is not None and value != 'N/A':
                        #     try:
                        #         # Extract numeric value from percentage string
                        #         if isinstance(value, str) and '%' in value:
                        #             numeric_value = float(value.replace('%', '').replace('+', ''))
                        #             color = color_func(numeric_value)
                        #             set_cell_color(cell, color)
                        #     except (ValueError, TypeError):
                        #         pass  # Skip coloring if value can't be parsed

            print(f"         ✓ {table_name} populated with {len(table_data)} molecules")

        print(f"      ✓ Slide {template_slide_idx + 1} completed")

    print(f"      ✓ All 4 summary tables created across 2 slides")


def create_powerpoint_enhanced(
    template_data: List[Dict],
    slide_config: Dict[int, List[Dict]],
    metrics_dict: Dict[str, Dict],
    classifications: Dict[str, Dict],
    rankings: List[Dict],
    molecule_data: Dict[str, Dict],
    analysis_data: Dict,
    batch_data: Dict
) -> bytes:
    """
    Create enhanced PowerPoint with automated summary slides

    Args:
        template_data: All sample data from template
        slide_config: Dict from summary_config_parser
        metrics_dict: Dict from metrics_calculator (starting material = Buffer D0)
        classifications: Dict from stability_classifier
        rankings: List from stability_classifier.rank_molecules
        molecule_data: Dict mapping molecule_id to conditions data
        analysis_data: Analysis settings
        batch_data: Fetched sample data

    Returns:
        bytes: PowerPoint file content
    """
    print("\n" + "="*80)
    print("CREATING ENHANCED POWERPOINT PRESENTATION")
    print("="*80)

    # Load template
    import os
    template_dir = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'template'
    )
    template_path = os.path.join(template_dir, 'Plasma Stability Report Final.pptx')

    print(f"Loading template: {template_path}")
    prs = Presentation(template_path)

    # Note: We'll remove the template slide AFTER creating all summary slides
    # to avoid index errors

    # Create summary slides with automated metrics
    create_summary_slides_enhanced(
        prs=prs,
        slide_config=slide_config,
        metrics_dict=metrics_dict,
        classifications=classifications,
        template_path=template_path
    )

    # Create summary tables from template (4 slides with data tables)
    create_summary_tables_from_template(
        prs=prs,
        molecule_data=molecule_data,
        template_data=template_data
    )

    # Comparison slide removed - user feedback: looks bad
    # create_comparison_slide(
    #     prs=prs,
    #     rankings=rankings,
    #     metrics_dict=metrics_dict
    # )

    # Create individual molecule slides
    # Import from original ppt_export
    from .ppt_export import create_molecule_slide

    sample_df = pd.DataFrame(template_data)
    molecules = sample_df['Molecule ID'].unique().tolist()

    for molecule_id in molecules:
        print(f"\n  → Creating individual slide for {molecule_id}")
        mol_df = sample_df[sample_df['Molecule ID'] == molecule_id].copy()

        try:
            create_molecule_slide(
                prs=prs,
                molecule_id=molecule_id,
                mol_df=mol_df,
                batch_data=batch_data,
                analysis_data=analysis_data,
                x_axis_range=analysis_data.get('x_axis_range', [4, 12])
            )
            print(f"    ✓ Slide created for {molecule_id}")
        except Exception as e:
            print(f"    ✗ Error creating slide for {molecule_id}: {e}")
            import traceback
            traceback.print_exc()

    # Now remove the first blank template slide (AFTER all slides are created)
    # This prevents XML corruption and duplicate slide naming issues
    if len(prs.slides) > 0:
        from pptx.util import Inches
        rId = prs.slides._sldIdLst[0].rId
        prs.part.drop_rel(rId)
        del prs.slides._sldIdLst[0]
        print("\n  ✓ Removed blank template slide (after all slides created)")

    # Save to bytes
    ppt_stream = io.BytesIO()
    prs.save(ppt_stream)
    ppt_stream.seek(0)

    print("\n" + "="*80)
    print("POWERPOINT CREATION COMPLETE")
    print("="*80)

    return ppt_stream.getvalue()
