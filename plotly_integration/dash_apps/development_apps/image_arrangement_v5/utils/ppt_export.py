"""
PowerPoint Export Utilities
Functions to export image layouts to PowerPoint presentations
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
import os


def load_image_stream(image_url: str) -> BytesIO:
    """
    Load image from URL or local file path
    
    Args:
        image_url: URL or file path to the image
        
    Returns:
        BytesIO: Image stream ready for PowerPoint
    """
    if image_url.startswith('file:///'):
        # Handle local file
        local_path = image_url.replace('file:///', '').replace('/', os.sep)
        with open(local_path, 'rb') as f:
            return BytesIO(f.read())
    else:
        # Handle URL
        response = requests.get(image_url, timeout=10)
        if response.status_code == 200:
            return BytesIO(response.content)
        else:
            raise Exception(f"Failed to load image from {image_url}")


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


def create_powerpoint_from_layout(grouped_data, layout_mode='alternative', title="Molecular Image Arrangement", control_title="Control"):
    """
    Create a PowerPoint presentation from grouped image data

    Args:
        grouped_data: Dictionary with control and alternative images
        layout_mode: 'alternative' or 'standard'
        title: Title for the presentation
        control_title: Custom title for control items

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
        _create_alternative_comparison_slide(prs, grouped_data, control_title)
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


def _create_multi_group_layout(slide, groups_data, control_title="Control"):
    """
    Create layout matching the app structure exactly:
    Group: [Group Name] | Subset Title  Subset Title  
                       |    |  |  |        |  |  |      
                       | [img][img][img] [img][img][img]

    Args:
        slide: PowerPoint slide object
        groups_data: List of group dictionaries with 'group_name', 'control', 'alternatives'
        control_title: Custom title for control items
    """
    print(f"\n=== Multi-Group Layout Debug (App Style) ===")
    print(f"Number of groups: {len(groups_data)}")

    # Layout parameters - matching app style
    margin_left = Inches(0.3)
    margin_top = Inches(0.5)
    img_width = Inches(1.2)
    img_height = Inches(1.2)
    spacing = Inches(0.2)
    row_height = Inches(2.5)
    group_label_width = Inches(2.0)  # Reduced to prevent overlap

    current_y = margin_top

    for group_idx, group_info in enumerate(groups_data):
        group_name = group_info.get('group_name', 'Ungrouped')
        control = group_info.get('control')
        alternatives = group_info.get('alternatives', [])

        print(f"\nProcessing group {group_idx + 1}: {group_name}")
        print(f"  Control: {control.get('project_id') if control else 'None'}")
        print(f"  Alternatives: {len(alternatives)}")

        # Add group label on the left (positioned to not overlap with control titles)
        group_label = slide.shapes.add_textbox(
            margin_left,
            current_y + Inches(0.3),  # Shifted down to avoid overlap with control titles
            group_label_width,
            Inches(0.4)
        )
        tf = group_label.text_frame
        tf.text = f"Group: {group_name}"
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.size = Pt(14)
        tf.paragraphs[0].font.color.rgb = RGBColor(13, 110, 253)  # Bootstrap primary
        tf.paragraphs[0].alignment = PP_ALIGN.LEFT

        # Start content to the right of group label - reduced spacing to shift images left
        content_start_x = margin_left + group_label_width + Inches(0.1)
        current_x = content_start_x

        # Collect all images (control + alternatives) into subsets like the app does
        all_images_by_subset = {}
        
        # Add control to appropriate subset
        if control:
            subset = control.get('subset', 'Control')
            if subset not in all_images_by_subset:
                all_images_by_subset[subset] = []
            # Mark as control
            control_copy = control.copy()
            control_copy['is_control'] = True
            all_images_by_subset[subset].append(control_copy)
        
        # Add alternatives to their subsets
        for alt in alternatives:
            subset = alt.get('subset', 'Alternatives')
            if subset not in all_images_by_subset:
                all_images_by_subset[subset] = []
            alt_copy = alt.copy()
            alt_copy['is_control'] = False
            all_images_by_subset[subset].append(alt_copy)

        # Create subset sections horizontally (like in the app)
        control_section_x = None
        alternatives_start_x = None
        
        for subset_idx, (subset_name, images) in enumerate(all_images_by_subset.items()):
            subset_width = len(images) * (img_width + spacing) - spacing
            
            # Track control and alternatives positions for arrow
            has_control = any(img.get('is_control') for img in images)
            if has_control:
                control_section_x = current_x + subset_width / 2
            elif alternatives_start_x is None and not has_control:
                alternatives_start_x = current_x
            
            # Add control title above subset if this contains control
            if has_control:
                control_title_box = slide.shapes.add_textbox(
                    current_x,
                    current_y - Inches(0.3),
                    subset_width,
                    Inches(0.25)
                )
                tf = control_title_box.text_frame
                tf.text = control_title
                tf.paragraphs[0].font.size = Pt(12)
                tf.paragraphs[0].font.bold = True
                tf.paragraphs[0].font.color.rgb = RGBColor(0, 128, 0)  # Green
                tf.paragraphs[0].alignment = PP_ALIGN.CENTER
            
            # Add subset title
            subset_title_box = slide.shapes.add_textbox(
                current_x,
                current_y,
                subset_width,
                Inches(0.3)
            )
            tf = subset_title_box.text_frame
            tf.text = subset_name
            tf.paragraphs[0].font.size = Pt(12)
            tf.paragraphs[0].font.color.rgb = RGBColor(108, 117, 125)  # Muted gray
            tf.paragraphs[0].alignment = PP_ALIGN.CENTER

            # Add horizontal line under subset title (like app)
            underline = slide.shapes.add_connector(
                1,  # Straight line
                current_x,
                current_y + Inches(0.25),
                current_x + subset_width,
                current_y + Inches(0.25)
            )
            underline.line.color.rgb = RGBColor(222, 226, 230)  # Light gray
            underline.line.width = Pt(1)

            # Add images horizontally
            img_x = current_x
            for img_data in images:
                try:
                    img_stream = load_image_stream(img_data.get('image_url'))

                    # Add image
                    pic = slide.shapes.add_picture(
                        img_stream,
                        img_x,
                        current_y + Inches(0.4),  # Below subset title
                        width=img_width,
                        height=img_height
                    )

                    # Add image label (matching app format exactly)
                    label_box = slide.shapes.add_textbox(
                        img_x,
                        current_y + Inches(0.4) + img_height + Inches(0.05),
                        img_width,
                        Inches(0.8)
                    )
                    tf = label_box.text_frame
                    tf.word_wrap = True
                    
                    # Project ID (bold, 14px equivalent)
                    p = tf.paragraphs[0]
                    p.text = img_data.get('project_id', '')
                    p.font.bold = True
                    p.font.size = Pt(14)
                    p.alignment = PP_ALIGN.CENTER
                    
                    # Control title will be added above the subset, not in parentheses
                    
                    # Phase (like app badge)
                    phase = img_data.get('phase')
                    if phase:
                        p = tf.add_paragraph()
                        p.text = phase
                        p.font.size = Pt(11)
                        p.font.color.rgb = RGBColor(13, 110, 253)
                        p.alignment = PP_ALIGN.CENTER
                    
                    # Notes (muted, like app)
                    notes = img_data.get('notes')
                    if notes:
                        p = tf.add_paragraph()
                        p.text = notes
                        p.font.size = Pt(11)
                        p.font.color.rgb = RGBColor(108, 117, 125)
                        p.alignment = PP_ALIGN.CENTER

                    img_x += img_width + spacing

                except Exception as e:
                    print(f"Error loading image: {e}")
                    continue

            # Move to next subset
            current_x += subset_width + Inches(0.4)

        # Add arrow from control to alternatives if both exist
        if control_section_x is not None and alternatives_start_x is not None:
            arrow_y = current_y + Inches(1.0)  # Middle of images
            arrow = slide.shapes.add_connector(
                1,  # Straight line  
                control_section_x + Inches(0.6),  # Start from right of control
                arrow_y,
                alternatives_start_x - Inches(0.3),  # End at left of alternatives
                arrow_y
            )
            arrow.line.color.rgb = RGBColor(0, 123, 255)  # Blue
            arrow.line.width = Pt(2)
            
            # Add arrow head text
            arrow_text = slide.shapes.add_textbox(
                (control_section_x + alternatives_start_x) / 2 - Inches(0.2),
                arrow_y - Inches(0.2),
                Inches(0.4),
                Inches(0.4)
            )
            tf = arrow_text.text_frame
            tf.text = "→"
            tf.paragraphs[0].font.size = Pt(16)
            tf.paragraphs[0].font.color.rgb = RGBColor(0, 123, 255)  # Blue
            tf.paragraphs[0].alignment = PP_ALIGN.CENTER

        # Move to next group row
        current_y += row_height


def _create_alternative_comparison_slide(prs, grouped_data, control_title="Control"):
    """Create a slide with control -> arrow -> alternatives layout"""

    print(f"\n=== Alternative Comparison Slide Debug ===")
    print(f"grouped_data keys: {grouped_data.keys() if isinstance(grouped_data, dict) else 'Not a dict'}")

    # Add blank slide
    blank_slide_layout = prs.slide_layouts[6]  # Blank layout
    slide = prs.slides.add_slide(blank_slide_layout)
    print("Blank slide added")

    # Check if this is multi-group format
    if 'groups' in grouped_data:
        print("Multi-group format detected")
        _create_multi_group_layout(slide, grouped_data['groups'], control_title)
        return

    # Get control and alternative images (single group format)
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
    spacing = Inches(0.2)
    arrow_width = Inches(0.6)

    # Add control section title
    title_box = slide.shapes.add_textbox(margin_left, Inches(0.3), Inches(1.3), Inches(0.4))
    tf = title_box.text_frame
    tf.text = control_title
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.size = Pt(14)  # Increased from 11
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
        tf.paragraphs[0].font.size = Pt(10)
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
        tf.paragraphs[0].font.size = Pt(18)
        tf.paragraphs[0].font.color.rgb = RGBColor(0, 123, 255)

        # Layout parameters
        margin_left = Inches(0.5)
        margin_top = Inches(1)
        img_width = Inches(1.5)
        img_height = Inches(1.5)
        spacing = Inches(0.2)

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
            tf.paragraphs[0].font.size = Pt(12)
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
                        tf.paragraphs[0].font.size = Pt(10)
                        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

                        img_y += img_height + Inches(0.5)

                except Exception as e:
                    print(f"Error loading image {image_url}: {e}")
                    continue

            current_x += img_width + spacing


def _create_alternative_comparison_slide_with_grouping(prs, grouped_data, control_title="Control"):
    """Create a slide with control -> arrow -> alternatives layout WITH GROUPING"""

    print(f"\n=== Alternative Comparison Slide with Grouping ===")
    print(f"grouped_data keys: {grouped_data.keys() if isinstance(grouped_data, dict) else 'Not a dict'}")

    # Add blank slide
    blank_slide_layout = prs.slide_layouts[6]  # Blank layout
    slide = prs.slides.add_slide(blank_slide_layout)
    print("Blank slide added")
    
    # Check if this is multi-group format
    if 'groups' in grouped_data:
        print("Multi-group format detected in grouping function")
        _create_multi_group_layout(slide, grouped_data['groups'], control_title)
        return

    # Get control and alternative images (single group format)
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
    spacing = Inches(0.2)
    arrow_width = Inches(0.6)

    # Add control section title
    title_box = slide.shapes.add_textbox(margin_left, Inches(0.3), Inches(1.3), Inches(0.4))
    tf = title_box.text_frame
    tf.text = control_title
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.size = Pt(14)  # Increased from 11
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
        tf.paragraphs[0].font.size = Pt(10)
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


def create_powerpoint_from_layout_with_grouping(grouped_data, layout_mode='alternative', title="Molecular Image Arrangement", control_title="Control"):
    """
    Create a PowerPoint presentation with grouped shapes (image + label)
    Falls back to standard export if grouping fails

    Args:
        grouped_data: Dictionary with control and alternative images
        layout_mode: 'alternative' or 'standard'
        title: Title for the presentation
        control_title: Custom title for control items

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
            _create_alternative_comparison_slide_with_grouping(prs, grouped_data, control_title)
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
        return create_powerpoint_from_layout(grouped_data, layout_mode, title, control_title)
