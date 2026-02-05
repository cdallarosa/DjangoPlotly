"""
PowerPoint Export Utilities
Functions to export image layouts to PowerPoint presentations

KEY CONCEPTS:
-------------
1. SINGLE GROUP MODE: One control with multiple alternatives
   - Data format: {'control': [images], 'alternatives': [images]}
   - Layout: Control (vertical stack) → Arrow → Alternatives (grouped by subset)

2. MULTI-GROUP MODE: Multiple controls, each with their own alternatives
   - Data format: {'groups': [{'group_name': str, 'control': image, 'alternatives': [images]}]}
   - Layout: Each group gets its own row
     Row 1: Group1 Label | Control1 → Alternatives1
     Row 2: Group2 Label | Control2 → Alternatives2
     etc.

3. GROUPING: Images and labels can be grouped together for easier PowerPoint editing
   - Uses XML manipulation via OxmlElement
   - Falls back to ungrouped export if grouping fails

FLOW:
------
create_powerpoint_from_layout_with_grouping()
  ├─> Attempts to create PowerPoint with shape grouping
  ├─> Falls back to create_powerpoint_from_layout() if grouping fails
  └─> Returns BytesIO PowerPoint file

create_powerpoint_from_layout()
  └─> _create_alternative_comparison_slide()
       ├─> Detects if data is multi-group format (has 'groups' key)
       ├─> Multi-group: calls _create_multi_group_layout()
       └─> Single group: creates standard single control layout
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from io import BytesIO
import requests
from PIL import Image
from copy import deepcopy


def group_shapes(slide, shapes):
    """
    Group multiple shapes together on a slide using improved XML approach

    Args:
        slide: The slide object
        shapes: List of shape objects to group (minimum 2)

    Returns:
        The group shape element, or None if grouping fails
    """
    try:
        if not shapes or len(shapes) < 2:
            print(f"Cannot group: need at least 2 shapes, got {len(shapes) if shapes else 0}")
            return None

        # Calculate bounding box for the group
        min_x = min(int(shape.left) for shape in shapes)
        min_y = min(int(shape.top) for shape in shapes)
        max_x = max(int(shape.left + shape.width) for shape in shapes)
        max_y = max(int(shape.top + shape.height) for shape in shapes)

        cx = max_x - min_x
        cy = max_y - min_y

        # Get next shape ID
        shape_id = len(slide.shapes) + 100

        # Create group shape element
        grpSp = OxmlElement('p:grpSp')

        # Non-visual group shape properties
        nvGrpSpPr = OxmlElement('p:nvGrpSpPr')
        cNvPr = OxmlElement('p:cNvPr')
        cNvPr.set('id', str(shape_id))
        cNvPr.set('name', f'Group {shape_id}')
        nvGrpSpPr.append(cNvPr)
        nvGrpSpPr.append(OxmlElement('p:cNvGrpSpPr'))
        nvGrpSpPr.append(OxmlElement('p:nvPr'))
        grpSp.append(nvGrpSpPr)

        # Group shape properties with transform
        grpSpPr = OxmlElement('p:grpSpPr')
        xfrm = OxmlElement('a:xfrm')

        # Group position
        off = OxmlElement('a:off')
        off.set('x', str(min_x))
        off.set('y', str(min_y))
        xfrm.append(off)

        # Group extents (size)
        ext = OxmlElement('a:ext')
        ext.set('cx', str(cx))
        ext.set('cy', str(cy))
        xfrm.append(ext)

        # Child offset (usually same as group offset)
        chOff = OxmlElement('a:chOff')
        chOff.set('x', str(min_x))
        chOff.set('y', str(min_y))
        xfrm.append(chOff)

        # Child extents (usually same as group extents)
        chExt = OxmlElement('a:chExt')
        chExt.set('cx', str(cx))
        chExt.set('cy', str(cy))
        xfrm.append(chExt)

        grpSpPr.append(xfrm)
        grpSp.append(grpSpPr)

        # Add shapes to group using deepcopy to preserve originals
        for shape in shapes:
            grpSp.append(deepcopy(shape.element))

        # Remove original shapes from slide
        for shape in shapes:
            sp = shape.element
            sp.getparent().remove(sp)

        # Add group to slide's shape tree
        slide.shapes._spTree.append(grpSp)

        print(f"Successfully grouped {len(shapes)} shapes")
        return grpSp

    except Exception as e:
        print(f"Error in group_shapes: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


def create_powerpoint_from_layout(grouped_data, layout_mode='alternative', title="Molecular Image Arrangement"):
    """
    Create a PowerPoint presentation from grouped image data

    Args:
        grouped_data: Dictionary with control and alternative images
        layout_mode: 'alternative' or 'standard'
        title: Title for the presentation

    Returns:
        BytesIO: PowerPoint file in memory
    """
    print(f"\n=== PPT Creation Debug ===")
    print(f"layout_mode: {layout_mode}")
    print(f"grouped_data type: {type(grouped_data)}")
    print(f"grouped_data: {grouped_data}")

    # Create presentation
    prs = Presentation()
    prs.slide_width = Inches(13.333)  # 16:9 aspect ratio
    prs.slide_height = Inches(7.5)
    print("Presentation created")

    if layout_mode == 'alternative':
        # Create alternative comparison layout
        print("Creating alternative comparison slide...")
        _create_alternative_comparison_slide(prs, grouped_data)
    else:
        # Create standard layout
        print("Creating standard layout slides...")
        _create_standard_layout_slides(prs, grouped_data)

    # Save to BytesIO
    print("Saving to BytesIO...")
    ppt_io = BytesIO()
    prs.save(ppt_io)
    ppt_io.seek(0)
    print(f"PowerPoint saved, size: {len(ppt_io.getvalue())} bytes")

    return ppt_io


def _create_multi_group_layout(slide, groups_data):
    """
    Create a vertically stacked layout for multiple groups
    Each row contains: Group Label | Control → Arrow → Alternatives

    LAYOUT STRUCTURE:
    -----------------
    Row 1: [Group1 Name]
           [Control1 Image] → [Alt1] [Alt2] [Alt3]...
    ─────────────────────────────────────────────────
    Row 2: [Group2 Name]
           [Control2 Image] → [Alt1] [Alt2]...
    ─────────────────────────────────────────────────
    etc.

    VERTICAL STACKING:
    ------------------
    - Each group gets its own horizontal row
    - Groups are stacked vertically (current_y increments by row_height after each group)
    - Within each row, elements are positioned horizontally (current_x)

    LAYOUT PARAMETERS:
    ------------------
    - margin_left: Starting X position (left edge)
    - margin_top: Starting Y position (top edge)
    - current_y: Tracks vertical position as we add rows
    - current_x: Tracks horizontal position within each row
    - row_height: Vertical space allocated for each group (1.8 inches)

    Args:
        slide: PowerPoint slide object
        groups_data: List of group dictionaries with 'group_name', 'control', 'alternatives'
                     Example: [
                         {'group_name': 'K-1 EGFR', 'control': {...}, 'alternatives': [...]},
                         {'group_name': 'K-2 EGFR', 'control': {...}, 'alternatives': [...]}
                     ]
    """
    print(f"\n=== Multi-Group Layout Debug ===")
    print(f"Number of groups: {len(groups_data)}")

    # Layout parameters - smaller sizes to fit multiple groups vertically
    margin_left = Inches(0.2)   # Left edge of slide
    margin_top = Inches(0.5)    # Top edge of slide
    img_width = Inches(1.0)     # Image width (smaller for multi-group)
    img_height = Inches(1.0)    # Image height (smaller for multi-group)
    spacing = Inches(0.1)       # Space between elements (reduced for tighter layout)
    arrow_width = Inches(0.4)   # Width of arrow between control and alternatives
    row_height = Inches(1.8)    # Total height for each group row (image + labels + padding)

    # Track vertical position - starts at margin_top and increments for each group
    current_y = margin_top

    # Process each group - each loop iteration creates one horizontal row
    for group_idx, group_info in enumerate(groups_data):
        group_name = group_info.get('group_name', 'Ungrouped')
        control = group_info.get('control')
        alternatives = group_info.get('alternatives', [])

        print(f"\nProcessing group {group_idx + 1}: {group_name}")
        print(f"  Control: {control.get('project_id') if control else 'None'}")
        print(f"  Alternatives: {len(alternatives)}")

        # === STEP 1: Calculate total width of alternatives for layout planning ===
        total_alternatives = len(alternatives)
        alternatives_width = (img_width * min(total_alternatives, 6) +
                             spacing * (min(total_alternatives, 6) - 1))

        # === STEP 2: Add group label (positioned to the LEFT at same Y as images) ===
        # Position group label to the far left of the row, at EXACTLY the same Y as images
        # This ensures it doesn't interfere with vertical alignment
        group_label = slide.shapes.add_textbox(
            Inches(0.05),              # X: Far left edge (before margin)
            current_y,                 # Y: SAME as images - no offset!
            Inches(0.15),              # Width: Narrow strip
            img_height                 # Height: Same as images for perfect alignment
        )
        tf = group_label.text_frame
        tf.text = group_name
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.size = Pt(14)  # Increased from 8 to 14 for better visibility
        tf.paragraphs[0].font.color.rgb = RGBColor(0, 100, 200)
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        tf.vertical_anchor = 1  # MSO_ANCHOR.MIDDLE - vertically center text in box

        # === STEP 3: Add control image ===
        # Reset horizontal position to left edge for each new row
        current_x = margin_left
        if control:
            image_url = control.get('image_url')
            project_id = control.get('project_id')

            try:
                response = requests.get(image_url, timeout=10)
                if response.status_code == 200:
                    img_stream = BytesIO(response.content)

                    # Add control image
                    pic = slide.shapes.add_picture(
                        img_stream,
                        current_x,
                        current_y,
                        width=img_width,
                        height=img_height
                    )

                    # Add control label
                    label_box = slide.shapes.add_textbox(
                        current_x,
                        current_y + img_height,
                        img_width,
                        Inches(0.4)
                    )
                    tf = label_box.text_frame
                    tf.word_wrap = True
                    p = tf.paragraphs[0]
                    p.text = f"{project_id}\n(Control)"
                    p.font.bold = True
                    p.font.size = Pt(9)  # Increased from 7 to 9
                    p.font.color.rgb = RGBColor(0, 128, 0)
                    p.alignment = PP_ALIGN.CENTER

            except Exception as e:
                print(f"Error loading control image: {e}")

            # Move past control image
            current_x += img_width + spacing
        else:
            # No control for this group - add placeholder text
            placeholder_box = slide.shapes.add_textbox(
                current_x,
                current_y + Inches(0.3),
                img_width,
                Inches(0.4)
            )
            tf = placeholder_box.text_frame
            tf.text = "(No Control)"
            tf.paragraphs[0].font.size = Pt(9)
            tf.paragraphs[0].font.color.rgb = RGBColor(128, 128, 128)
            tf.paragraphs[0].alignment = PP_ALIGN.CENTER

            # Move past placeholder
            current_x += img_width + spacing

        arrow_box = slide.shapes.add_textbox(
            current_x,                  # X: Right of control
            current_y + Inches(0.3),    # Y: Current row (slightly down for centering)
            arrow_width,                # Width
            Inches(0.5)                 # Height
        )
        tf = arrow_box.text_frame
        tf.text = "→"
        tf.paragraphs[0].font.size = Pt(24)
        tf.paragraphs[0].font.color.rgb = RGBColor(0, 123, 255)
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

        # === STEP 5: Add alternatives ===
        # Move horizontally to the right: past arrow + spacing
        current_x += arrow_width + spacing

        # Store the starting X position for alternatives section
        alternatives_start_x = current_x

        # Group alternatives by subset for organized display
        alternatives_by_subset = {}
        for img_data in alternatives:
            subset = img_data.get('subset', 'No Subset')
            if subset not in alternatives_by_subset:
                alternatives_by_subset[subset] = []
            alternatives_by_subset[subset].append(img_data)

        # Add single underlined header spanning ALL alternatives
        if len(alternatives_by_subset) > 1:  # Only show header if multiple subsets
            # Create combined subset names for the header
            subset_names = list(alternatives_by_subset.keys())
            header_text = " | ".join(subset_names)

            # Calculate width to span ALL alternatives (not just one subset)
            header_width = alternatives_width

            subset_header_box = slide.shapes.add_textbox(
                alternatives_start_x,
                current_y - Inches(0.3),
                header_width,
                Inches(0.25)
            )
            tf = subset_header_box.text_frame
            tf.text = header_text
            tf.paragraphs[0].font.size = Pt(10)  # Increased from 7 to 10 for better visibility
            tf.paragraphs[0].font.color.rgb = RGBColor(128, 128, 128)
            tf.paragraphs[0].font.underline = True
            tf.paragraphs[0].alignment = PP_ALIGN.CENTER

        # Add alternatives horizontally (max 6 per row to fit on slide)
        for subset_name, images in alternatives_by_subset.items():
            subset_x = current_x

            # Add images
            for idx, img_data in enumerate(images[:6]):  # Limit to 6 images
                image_url = img_data.get('image_url')
                project_id = img_data.get('project_id')

                try:
                    response = requests.get(image_url, timeout=10)
                    if response.status_code == 200:
                        img_stream = BytesIO(response.content)

                        # Add image
                        pic = slide.shapes.add_picture(
                            img_stream,
                            subset_x,
                            current_y,
                            width=img_width,
                            height=img_height
                        )

                        # Add label
                        label_box = slide.shapes.add_textbox(
                            subset_x,
                            current_y + img_height,
                            img_width,
                            Inches(0.4)
                        )
                        tf = label_box.text_frame
                        tf.word_wrap = True
                        p = tf.paragraphs[0]
                        p.text = project_id
                        p.font.bold = True
                        p.font.size = Pt(9)  # Increased from 7 to 9
                        p.alignment = PP_ALIGN.CENTER

                        subset_x += img_width + spacing

                except Exception as e:
                    print(f"Error loading alternative image: {e}")
                    continue

            # Move horizontally past this subset's images for next subset
            current_x += (img_width * min(len(images), 6) + spacing * min(len(images), 6))

        # === STEP 5: Move to next row (CRITICAL FOR VERTICAL STACKING) ===
        # This is what makes groups stack vertically!
        # After finishing one group's row, increment current_y by row_height
        # This moves the next group down to a new row
        # Example with 4 groups:
        #   Group 1: current_y = 0.5" (margin_top)
        #   Group 2: current_y = 2.3" (0.5 + 1.8)
        #   Group 3: current_y = 4.1" (2.3 + 1.8)
        #   Group 4: current_y = 5.9" (4.1 + 1.8)
        current_y += row_height


def _create_alternative_comparison_slide(prs, grouped_data):
    """
    Create a slide with control -> arrow -> alternatives layout

    AUTOMATIC FORMAT DETECTION:
    ---------------------------
    This function automatically detects whether the data is:
    1. MULTI-GROUP: Data has a 'groups' key → calls _create_multi_group_layout()
    2. SINGLE-GROUP: Data has 'control' and 'alternatives' keys → uses standard layout

    DATA FORMAT EXAMPLES:
    ---------------------
    Multi-group format (4 groups, each with control + alternatives):
    {
        'groups': [
            {'group_name': 'K-1 EGFR', 'control': {...}, 'alternatives': [...]},
            {'group_name': 'K-2 EGFR', 'control': {...}, 'alternatives': [...]},
            {'group_name': 'K-3 EGFR', 'control': {...}, 'alternatives': [...]},
            {'group_name': 'K-9 EGFR', 'control': {...}, 'alternatives': [...]}
        ]
    }

    Single-group format (1 control, multiple alternatives):
    {
        'control': [{...}],
        'alternatives': [{...}, {...}, {...}]
    }
    """

    print(f"\n=== Alternative Comparison Slide Debug ===")
    print(f"grouped_data keys: {grouped_data.keys() if isinstance(grouped_data, dict) else 'Not a dict'}")

    # Add blank slide
    blank_slide_layout = prs.slide_layouts[6]  # Blank layout
    slide = prs.slides.add_slide(blank_slide_layout)
    print("Blank slide added")

    # === DETECTION LOGIC: Check for 'groups' key ===
    # If 'groups' key exists, this is multi-group format → use vertical stacking
    if 'groups' in grouped_data:
        print("Multi-group format detected - using vertical stacking layout")
        _create_multi_group_layout(slide, grouped_data['groups'])
        return  # Exit early, multi-group layout complete

    # === SINGLE-GROUP FORMAT ===
    # If no 'groups' key, this is single-group format → use standard horizontal layout
    print("Single-group format detected - using standard layout")
    control_images = grouped_data.get('control', [])
    alternative_images = grouped_data.get('alternatives', [])

    print(f"control_images count: {len(control_images)}")
    print(f"alternative_images count: {len(alternative_images)}")
    print(f"control_images: {control_images}")
    print(f"alternative_images: {alternative_images}")

    if not control_images:
        # Add text if no control images
        txBox = slide.shapes.add_textbox(Inches(1), Inches(3), Inches(11), Inches(1))
        tf = txBox.text_frame
        tf.text = "No control images selected"
        return

    # Layout parameters
    margin_left = Inches(0.3)
    margin_top = Inches(0.8)
    img_width = Inches(1.3)
    img_height = Inches(1.3)
    spacing = Inches(0.15)  # Reduced from 0.2 to 0.15 for tighter layout
    arrow_width = Inches(0.6)

    # Add control section title
    title_box = slide.shapes.add_textbox(margin_left, Inches(0.3), Inches(1.3), Inches(0.4))
    tf = title_box.text_frame
    tf.text = "Control"
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.size = Pt(14)  # Increased from 11 to 14
    tf.paragraphs[0].font.color.rgb = RGBColor(0, 128, 0)  # Green

    # Add control images vertically
    current_y = margin_top
    for img_data in control_images:
        image_url = img_data.get('image_url')
        project_id = img_data.get('project_id')
        phase = img_data.get('phase', '')
        notes = img_data.get('notes', '')

        try:
            # Download image
            response = requests.get(image_url, timeout=10)
            if response.status_code == 200:
                img_stream = BytesIO(response.content)

                # Add image
                pic = slide.shapes.add_picture(
                    img_stream,
                    margin_left,
                    current_y,
                    width=img_width,
                    height=img_height
                )

                # Add label below image
                label_box = slide.shapes.add_textbox(
                    margin_left,
                    current_y + img_height + Inches(0.05),
                    img_width,
                    Inches(0.5)
                )
                tf = label_box.text_frame
                tf.word_wrap = True

                # Add project ID
                p = tf.paragraphs[0]
                p.text = project_id
                p.font.bold = True
                p.font.size = Pt(10)  # Increased from 8 to 10
                p.alignment = PP_ALIGN.CENTER

                # Add phase badge
                if phase:
                    p = tf.add_paragraph()
                    p.text = phase
                    p.font.size = Pt(8)  # Increased from 7 to 8
                    p.alignment = PP_ALIGN.CENTER

                # Add notes
                if notes:
                    p = tf.add_paragraph()
                    p.text = notes
                    p.font.size = Pt(7)  # Increased from 6 to 7
                    p.font.color.rgb = RGBColor(128, 128, 128)
                    p.alignment = PP_ALIGN.CENTER

                current_y += img_height + Inches(0.5)

        except Exception as e:
            print(f"Error loading image {image_url}: {e}")
            continue

    # Add arrow
    arrow_left = margin_left + img_width + spacing
    arrow_top = margin_top + Inches(0.5)
    arrow_box = slide.shapes.add_textbox(arrow_left, arrow_top, arrow_width, Inches(0.8))
    tf = arrow_box.text_frame
    tf.text = "→"
    tf.paragraphs[0].font.size = Pt(32)
    tf.paragraphs[0].font.color.rgb = RGBColor(0, 123, 255)  # Blue
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER

    # Group alternatives by subset
    alternatives_by_subset = {}
    for img_data in alternative_images:
        subset = img_data.get('subset', 'No Subset')
        if subset not in alternatives_by_subset:
            alternatives_by_subset[subset] = []
        alternatives_by_subset[subset].append(img_data)

    # Add alternatives grouped by subset
    current_x = arrow_left + arrow_width + spacing

    for subset_name, images in alternatives_by_subset.items():
        # Add subset title
        subset_title_box = slide.shapes.add_textbox(
            current_x,
            Inches(0.3),
            img_width * len(images[:4]) + spacing * (len(images[:4]) - 1),
            Inches(0.4)
        )
        tf = subset_title_box.text_frame
        tf.text = subset_name
        tf.paragraphs[0].font.size = Pt(12)  # Increased from 10 to 12
        tf.paragraphs[0].font.color.rgb = RGBColor(128, 128, 128)
        tf.paragraphs[0].font.underline = True
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

        # Add images horizontally (max 4 per subset)
        img_x = current_x
        for idx, img_data in enumerate(images[:4]):  # Limit to 4 images per subset
            image_url = img_data.get('image_url')
            project_id = img_data.get('project_id')
            phase = img_data.get('phase', '')
            notes = img_data.get('notes', '')

            try:
                # Download image
                response = requests.get(image_url, timeout=10)
                if response.status_code == 200:
                    img_stream = BytesIO(response.content)

                    # Add image
                    pic = slide.shapes.add_picture(
                        img_stream,
                        img_x,
                        margin_top,
                        width=img_width,
                        height=img_height
                    )

                    # Add label below image
                    label_box = slide.shapes.add_textbox(
                        img_x,
                        margin_top + img_height + Inches(0.05),
                        img_width,
                        Inches(0.5)
                    )
                    tf = label_box.text_frame
                    tf.word_wrap = True

                    # Add project ID
                    p = tf.paragraphs[0]
                    p.text = project_id
                    p.font.bold = True
                    p.font.size = Pt(10)  # Increased from 8 to 10
                    p.alignment = PP_ALIGN.CENTER

                    # Add phase badge
                    if phase:
                        p = tf.add_paragraph()
                        p.text = phase
                        p.font.size = Pt(8)  # Increased from 7 to 8
                        p.alignment = PP_ALIGN.CENTER

                    # Add notes
                    if notes:
                        p = tf.add_paragraph()
                        p.text = notes
                        p.font.size = Pt(7)  # Increased from 6 to 7
                        p.font.color.rgb = RGBColor(128, 128, 128)
                        p.alignment = PP_ALIGN.CENTER

                    img_x += img_width + spacing

            except Exception as e:
                print(f"Error loading image {image_url}: {e}")
                continue

        current_x += (img_width * len(images[:4]) + spacing * (len(images[:4]) + 1))


def _create_standard_layout_slides(prs, grouped_data):
    """Create slides for standard layout (one group per slide)"""

    # Iterate through groups
    for group_name in grouped_data.get('groups_order', []):
        group_info = grouped_data.get(group_name, {})

        # Add slide for this group
        blank_slide_layout = prs.slide_layouts[6]
        slide = prs.slides.add_slide(blank_slide_layout)

        # Add group title
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(12), Inches(0.5))
        tf = title_box.text_frame
        tf.text = f"Group: {group_name}"
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.size = Pt(22)  # Increased from 18 to 22
        tf.paragraphs[0].font.color.rgb = RGBColor(0, 123, 255)

        # Layout parameters
        margin_left = Inches(0.5)
        margin_top = Inches(1)
        img_width = Inches(1.5)
        img_height = Inches(1.5)
        spacing = Inches(0)  # Set to 0 as requested - images already have white space

        current_x = margin_left

        # Add subsets horizontally
        for subset_name in group_info.get('order', []):
            images = group_info.get('subsets', {}).get(subset_name, [])

            if not images:
                continue

            # Add subset title
            subset_box = slide.shapes.add_textbox(
                current_x,
                margin_top,
                img_width,
                Inches(0.3)
            )
            tf = subset_box.text_frame
            tf.text = subset_name
            tf.paragraphs[0].font.size = Pt(16)  # Increased from 12 to 16
            tf.paragraphs[0].font.bold = True  # Made bold for better visibility
            tf.paragraphs[0].alignment = PP_ALIGN.CENTER

            # Add images vertically
            img_y = margin_top + Inches(0.4)

            for img_data in images[:3]:  # Limit to 3 images per subset
                image_url = img_data.get('image_url')
                project_id = img_data.get('project_id')

                try:
                    response = requests.get(image_url, timeout=10)
                    if response.status_code == 200:
                        img_stream = BytesIO(response.content)

                        # Add image
                        pic = slide.shapes.add_picture(
                            img_stream,
                            current_x,
                            img_y,
                            width=img_width,
                            height=img_height
                        )

                        # Add label
                        label_box = slide.shapes.add_textbox(
                            current_x,
                            img_y + img_height + Inches(0.05),
                            img_width,
                            Inches(0.3)
                        )
                        tf = label_box.text_frame
                        tf.text = project_id
                        tf.paragraphs[0].font.size = Pt(12)  # Increased from 10 to 12
                        tf.paragraphs[0].font.bold = True  # Made bold for better visibility
                        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

                        img_y += img_height + Inches(0.5)

                except Exception as e:
                    print(f"Error loading image {image_url}: {e}")
                    continue

            current_x += img_width + spacing


def _create_alternative_comparison_slide_with_grouping(prs, grouped_data):
    """Create a slide with control -> arrow -> alternatives layout WITH GROUPING"""

    print(f"\n=== Alternative Comparison Slide with Grouping ===")
    print(f"grouped_data keys: {grouped_data.keys() if isinstance(grouped_data, dict) else 'Not a dict'}")

    # Add blank slide
    blank_slide_layout = prs.slide_layouts[6]  # Blank layout
    slide = prs.slides.add_slide(blank_slide_layout)
    print("Blank slide added")

    # Get control and alternative images
    control_images = grouped_data.get('control', [])
    alternative_images = grouped_data.get('alternatives', [])

    print(f"control_images count: {len(control_images)}")
    print(f"alternative_images count: {len(alternative_images)}")

    if not control_images:
        # Add text if no control images
        txBox = slide.shapes.add_textbox(Inches(1), Inches(3), Inches(11), Inches(1))
        tf = txBox.text_frame
        tf.text = "No control images selected"
        return

    # Layout parameters
    margin_left = Inches(0.3)
    margin_top = Inches(0.8)
    img_width = Inches(1.3)
    img_height = Inches(1.3)
    spacing = Inches(0.15)  # Reduced from 0.2 to 0.15 for tighter layout
    arrow_width = Inches(0.6)

    # Add control section title
    title_box = slide.shapes.add_textbox(margin_left, Inches(0.3), Inches(1.3), Inches(0.4))
    tf = title_box.text_frame
    tf.text = "Control"
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.size = Pt(14)  # Increased from 11 to 14
    tf.paragraphs[0].font.color.rgb = RGBColor(0, 128, 0)  # Green

    # Add control images vertically
    current_y = margin_top
    for img_data in control_images:
        image_url = img_data.get('image_url')
        project_id = img_data.get('project_id')
        phase = img_data.get('phase', '')
        notes = img_data.get('notes', '')

        try:
            # Download image
            response = requests.get(image_url, timeout=10)
            if response.status_code == 200:
                img_stream = BytesIO(response.content)

                # Add image
                pic = slide.shapes.add_picture(
                    img_stream,
                    margin_left,
                    current_y,
                    width=img_width,
                    height=img_height
                )

                # Add label below image
                label_box = slide.shapes.add_textbox(
                    margin_left,
                    current_y + img_height + Inches(0.05),
                    img_width,
                    Inches(0.5)
                )
                tf = label_box.text_frame
                tf.word_wrap = True

                # Add project ID
                p = tf.paragraphs[0]
                p.text = project_id
                p.font.bold = True
                p.font.size = Pt(8)
                p.alignment = PP_ALIGN.CENTER

                # Add phase badge
                if phase:
                    p = tf.add_paragraph()
                    p.text = phase
                    p.font.size = Pt(7)
                    p.alignment = PP_ALIGN.CENTER

                # Add notes
                if notes:
                    p = tf.add_paragraph()
                    p.text = notes
                    p.font.size = Pt(6)
                    p.font.color.rgb = RGBColor(128, 128, 128)
                    p.alignment = PP_ALIGN.CENTER

                # TRY TO GROUP the image and label together
                group_result = group_shapes(slide, [pic, label_box])
                if group_result:
                    print(f"Successfully grouped {project_id} image with label")
                else:
                    print(f"Could not group {project_id}, shapes will remain separate")

                current_y += img_height + Inches(0.5)

        except Exception as e:
            print(f"Error loading image {image_url}: {e}")
            continue

    # Add arrow
    arrow_left = margin_left + img_width + spacing
    arrow_top = margin_top + Inches(0.5)
    arrow_box = slide.shapes.add_textbox(arrow_left, arrow_top, arrow_width, Inches(0.8))
    tf = arrow_box.text_frame
    tf.text = "→"
    tf.paragraphs[0].font.size = Pt(32)
    tf.paragraphs[0].font.color.rgb = RGBColor(0, 123, 255)  # Blue
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER

    # Group alternatives by subset
    alternatives_by_subset = {}
    for img_data in alternative_images:
        subset = img_data.get('subset', 'No Subset')
        if subset not in alternatives_by_subset:
            alternatives_by_subset[subset] = []
        alternatives_by_subset[subset].append(img_data)

    # Add alternatives grouped by subset
    current_x = arrow_left + arrow_width + spacing

    for subset_name, images in alternatives_by_subset.items():
        # Add subset title
        subset_title_box = slide.shapes.add_textbox(
            current_x,
            Inches(0.3),
            img_width * len(images[:4]) + spacing * (len(images[:4]) - 1),
            Inches(0.4)
        )
        tf = subset_title_box.text_frame
        tf.text = subset_name
        tf.paragraphs[0].font.size = Pt(12)  # Increased from 10 to 12
        tf.paragraphs[0].font.color.rgb = RGBColor(128, 128, 128)
        tf.paragraphs[0].font.underline = True
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

        # Add images horizontally (max 4 per subset)
        img_x = current_x
        for idx, img_data in enumerate(images[:4]):  # Limit to 4 images per subset
            image_url = img_data.get('image_url')
            project_id = img_data.get('project_id')
            phase = img_data.get('phase', '')
            notes = img_data.get('notes', '')

            try:
                # Download image
                response = requests.get(image_url, timeout=10)
                if response.status_code == 200:
                    img_stream = BytesIO(response.content)

                    # Add image
                    pic = slide.shapes.add_picture(
                        img_stream,
                        img_x,
                        margin_top,
                        width=img_width,
                        height=img_height
                    )

                    # Add label below image
                    label_box = slide.shapes.add_textbox(
                        img_x,
                        margin_top + img_height + Inches(0.05),
                        img_width,
                        Inches(0.5)
                    )
                    tf = label_box.text_frame
                    tf.word_wrap = True

                    # Add project ID
                    p = tf.paragraphs[0]
                    p.text = project_id
                    p.font.bold = True
                    p.font.size = Pt(8)
                    p.alignment = PP_ALIGN.CENTER

                    # Add phase badge
                    if phase:
                        p = tf.add_paragraph()
                        p.text = phase
                        p.font.size = Pt(7)
                        p.alignment = PP_ALIGN.CENTER

                    # Add notes
                    if notes:
                        p = tf.add_paragraph()
                        p.text = notes
                        p.font.size = Pt(6)
                        p.font.color.rgb = RGBColor(128, 128, 128)
                        p.alignment = PP_ALIGN.CENTER

                    # TRY TO GROUP the image and label together
                    group_result = group_shapes(slide, [pic, label_box])
                    if group_result:
                        print(f"Successfully grouped {project_id} image with label")
                    else:
                        print(f"Could not group {project_id}, shapes will remain separate")

                    img_x += img_width + spacing

            except Exception as e:
                print(f"Error loading image {image_url}: {e}")
                continue

        current_x += (img_width * len(images[:4]) + spacing * (len(images[:4]) + 1))


def create_powerpoint_from_layout_with_grouping(grouped_data, layout_mode='alternative', title="Molecular Image Arrangement"):
    """
    Create a PowerPoint presentation with grouped shapes (image + label)
    Falls back to standard export if grouping fails

    Args:
        grouped_data: Dictionary with control and alternative images
        layout_mode: 'alternative' or 'standard'
        title: Title for the presentation

    Returns:
        BytesIO: PowerPoint file in memory
    """
    print(f"\n=== PPT Creation with Grouping ===")
    print(f"layout_mode: {layout_mode}")
    print(f"Will attempt to group images with labels")

    try:
        # Create presentation
        prs = Presentation()
        prs.slide_width = Inches(13.333)  # 16:9 aspect ratio
        prs.slide_height = Inches(7.5)

        if layout_mode == 'alternative':
            # Create alternative comparison layout with grouping
            print("Creating alternative comparison slide with grouping...")
            _create_alternative_comparison_slide_with_grouping(prs, grouped_data)
        else:
            # Create standard layout (grouping not yet implemented for this mode)
            print("Creating standard layout slides (grouping not supported in standard mode)...")
            _create_standard_layout_slides(prs, grouped_data)

        # Validate by saving to BytesIO
        print("Validating presentation structure...")
        ppt_io = BytesIO()
        prs.save(ppt_io)
        ppt_io.seek(0)
        print(f"PowerPoint with grouping created successfully, size: {len(ppt_io.getvalue())} bytes")

        return ppt_io

    except Exception as e:
        print(f"ERROR: Grouping failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        print("Falling back to standard export without grouping...")

        # Fallback to working version without grouping
        return create_powerpoint_from_layout(grouped_data, layout_mode, title)
