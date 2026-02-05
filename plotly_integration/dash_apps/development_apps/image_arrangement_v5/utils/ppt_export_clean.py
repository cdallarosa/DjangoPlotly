"""
Clean PowerPoint Export - Matching Web App Structure Exactly
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from io import BytesIO
import os
import requests
import time

# THROTTLING: Delay between image fetches for PPT export to protect shared drive
PPT_IMAGE_DELAY_SECONDS = 0.05  # 50ms between each image fetch

def load_image_stream(image_url: str, apply_throttle: bool = True) -> BytesIO:
    """
    Load image from URL or local file path

    Args:
        image_url: URL or file path to the image
        apply_throttle: Whether to apply delay before fetching (default True)

    Returns:
        BytesIO: Image stream ready for PowerPoint
    """
    # Apply throttle delay BEFORE fetching to protect shared drive
    if apply_throttle and PPT_IMAGE_DELAY_SECONDS > 0:
        print(f"[THROTTLE] PPT Export: Waiting {PPT_IMAGE_DELAY_SECONDS}s before fetching image...")
        time.sleep(PPT_IMAGE_DELAY_SECONDS)

    print(f"[DEBUG] PPT Export: Fetching image from {image_url}")

    if image_url.startswith('file:///'):
        # Handle local file
        local_path = image_url.replace('file:///', '').replace('/', os.sep)
        print(f"[DEBUG] PPT Export: Reading local file: {local_path}")
        with open(local_path, 'rb') as f:
            content = f.read()
            print(f"[DEBUG] PPT Export: Loaded {len(content)} bytes from file")
            return BytesIO(content)
    else:
        # Handle URL
        try:
            response = requests.get(image_url, timeout=10)
            print(f"[DEBUG] PPT Export: HTTP {response.status_code} - {len(response.content)} bytes")
            if response.status_code == 200:
                return BytesIO(response.content)
            else:
                print(f"[ERROR] PPT Export: Failed to fetch image, status {response.status_code}")
                # Return a placeholder for failed images
                return None
        except Exception as e:
            print(f"[ERROR] PPT Export: Exception fetching image: {str(e)}")
            return None


def create_clean_powerpoint(grouped_data, layout_mode='alternative', title="Molecular Image Arrangement", control_title="Control"):
    """
    Create a clean PowerPoint matching the web app structure exactly
    
    Args:
        grouped_data: Dictionary with 'groups' key containing list of group data
        layout_mode: Layout mode (kept for compatibility, always uses alternative style)
        title: Presentation title
        control_title: Title for control sections
    
    Returns:
        BytesIO: PowerPoint file in memory
    """
    print("\n=== Creating Clean PowerPoint ===")
    
    # Create presentation
    prs = Presentation()
    prs.slide_width = Inches(13.333)  # 16:9 aspect ratio
    prs.slide_height = Inches(7.5)
    
    # Add blank slide
    blank_slide_layout = prs.slide_layouts[6]  # Blank layout
    slide = prs.slides.add_slide(blank_slide_layout)
    
    # Check if we have multi-group data
    if 'groups' in grouped_data:
        _create_clean_multi_group_layout(slide, grouped_data['groups'], control_title)
    else:
        # Handle single group format
        _create_single_group_layout(slide, grouped_data, control_title)
    
    # Save to BytesIO
    ppt_io = BytesIO()
    prs.save(ppt_io)
    ppt_io.seek(0)
    
    print(f"PowerPoint created successfully, size: {len(ppt_io.getvalue())} bytes")
    return ppt_io


def _create_clean_multi_group_layout(slide, groups_data, control_title="Control"):
    """
    Create clean layout matching web app structure:

    Group: [Group Name]
    [Control Title]    ->    [Subset1 Title]    [Subset2 Title]
    [Control Image]          [Images...]        [Images...]
    [Label]                  [Labels...]        [Labels...]
    """
    print(f"\nCreating clean multi-group layout with {len(groups_data)} groups")

    # Layout parameters
    left_margin = Inches(0.3)
    top_margin = Inches(0.5)
    img_width = Inches(1.3)
    img_height = Inches(1.3)
    img_spacing = Inches(0.15)
    subset_spacing = Inches(0.5)
    row_height = Inches(3.0)

    current_row_y = top_margin

    # Track if this is the first image (skip throttle for first)
    is_first_image = True
    
    for group_idx, group_info in enumerate(groups_data):
        group_name = group_info.get('group_name', 'Ungrouped')
        control = group_info.get('control')
        alternatives = group_info.get('alternatives', [])
        
        print(f"\nProcessing group: {group_name}")
        print(f"  Control: {control.get('project_id') if control else 'None'}")
        print(f"  Alternatives: {len(alternatives)}")
        
        # Add group title spanning full width
        group_title_box = slide.shapes.add_textbox(
            left_margin,
            current_row_y,
            Inches(12),
            Inches(0.4)
        )
        tf = group_title_box.text_frame
        tf.text = f"Group: {group_name}"
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.size = Pt(16)
        tf.paragraphs[0].font.color.rgb = RGBColor(13, 110, 253)  # Bootstrap primary blue
        
        # Move down for content
        content_y = current_row_y + Inches(0.5)
        
        # Control section on the left
        control_x = left_margin
        control_width = img_width
        
        # Add control title
        control_title_box = slide.shapes.add_textbox(
            control_x,
            content_y,
            control_width,
            Inches(0.3)
        )
        tf = control_title_box.text_frame
        tf.text = control_title
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.size = Pt(12)
        tf.paragraphs[0].font.color.rgb = RGBColor(0, 128, 0)  # Green
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        
        # Add horizontal line under control title
        line_y = content_y + Inches(0.25)
        control_line = slide.shapes.add_connector(
            1,  # Straight line
            control_x,
            line_y,
            control_x + control_width,
            line_y
        )
        control_line.line.color.rgb = RGBColor(222, 226, 230)
        control_line.line.width = Pt(1)
        
        # Add control image if exists
        if control:
            try:
                img_stream = load_image_stream(
                    control.get('export_url') or control.get('image_url'),
                    apply_throttle=(not is_first_image)
                )
                is_first_image = False  # Mark that we've processed first image
                if img_stream:
                    # Add image (with aspect ratio locked - same height, varying width)
                    pic = slide.shapes.add_picture(
                        img_stream,
                        control_x,
                        content_y + Inches(0.4),
                        height=img_height
                    )

                    # Add labels below image (using specified height, matching actual image width)
                    label_y = content_y + Inches(0.4) + img_height + Inches(0.05)
                    label_box = slide.shapes.add_textbox(
                        control_x,
                        label_y,
                        pic.width,  # Use actual image width
                        Inches(0.8)
                    )
                    tf = label_box.text_frame
                    tf.word_wrap = True
                    
                    # Project ID
                    p = tf.paragraphs[0]
                    p.text = control.get('project_id', '')
                    p.font.bold = True
                    p.font.size = Pt(10)
                    p.alignment = PP_ALIGN.CENTER
                    
                    # Phase
                    if control.get('phase'):
                        p = tf.add_paragraph()
                        p.text = control.get('phase')
                        p.font.size = Pt(9)
                        p.font.color.rgb = RGBColor(13, 110, 253)
                        p.alignment = PP_ALIGN.CENTER
                    
                    # Notes
                    if control.get('notes'):
                        p = tf.add_paragraph()
                        p.text = control.get('notes')
                        p.font.size = Pt(8)
                        p.font.color.rgb = RGBColor(108, 117, 125)
                        p.alignment = PP_ALIGN.CENTER
            except Exception as e:
                print(f"Error adding control image: {e}")
        
        # Add arrow between control and alternatives
        arrow_x = control_x + control_width + Inches(0.3)
        arrow_y = content_y + Inches(0.8)
        
        arrow_box = slide.shapes.add_textbox(
            arrow_x,
            arrow_y,
            Inches(0.5),
            Inches(0.5)
        )
        tf = arrow_box.text_frame
        tf.text = "→"
        tf.paragraphs[0].font.size = Pt(24)
        tf.paragraphs[0].font.color.rgb = RGBColor(0, 123, 255)
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        
        # Group alternatives by subset
        alternatives_by_subset = {}
        for alt in alternatives:
            subset = alt.get('subset', 'Alternatives')
            if subset not in alternatives_by_subset:
                alternatives_by_subset[subset] = []
            alternatives_by_subset[subset].append(alt)
        
        # Add alternative subsets
        subset_x = arrow_x + Inches(0.7)
        
        for subset_name, subset_images in alternatives_by_subset.items():
            # Calculate subset width based on number of images
            subset_width = len(subset_images) * (img_width + img_spacing)
            
            # Add subset title
            subset_title_box = slide.shapes.add_textbox(
                subset_x,
                content_y,
                subset_width,
                Inches(0.3)
            )
            tf = subset_title_box.text_frame
            tf.text = subset_name
            tf.paragraphs[0].font.size = Pt(12)
            tf.paragraphs[0].font.color.rgb = RGBColor(108, 117, 125)
            tf.paragraphs[0].alignment = PP_ALIGN.CENTER
            
            # Add horizontal line under subset title
            subset_line = slide.shapes.add_connector(
                1,  # Straight line
                subset_x,
                line_y,
                subset_x + subset_width - img_spacing,
                line_y
            )
            subset_line.line.color.rgb = RGBColor(222, 226, 230)
            subset_line.line.width = Pt(1)
            
            # Add images horizontally
            img_x = subset_x
            for img_data in subset_images:
                try:
                    img_stream = load_image_stream(
                        img_data.get('export_url') or img_data.get('image_url'),
                        apply_throttle=(not is_first_image)
                    )
                    is_first_image = False  # Mark that we've processed first image
                    if img_stream:
                        # Add image (with aspect ratio locked - same height, varying width)
                        pic = slide.shapes.add_picture(
                            img_stream,
                            img_x,
                            content_y + Inches(0.4),
                            height=img_height
                        )

                        # Add labels below image (using specified height, matching actual image width)
                        label_y = content_y + Inches(0.4) + img_height + Inches(0.05)
                        label_box = slide.shapes.add_textbox(
                            img_x,
                            label_y,
                            pic.width,  # Use actual image width
                            Inches(0.8)
                        )
                        tf = label_box.text_frame
                        tf.word_wrap = True

                        # Project ID
                        p = tf.paragraphs[0]
                        p.text = img_data.get('project_id', '')
                        p.font.bold = True
                        p.font.size = Pt(10)
                        p.alignment = PP_ALIGN.CENTER

                        # Phase
                        if img_data.get('phase'):
                            p = tf.add_paragraph()
                            p.text = img_data.get('phase')
                            p.font.size = Pt(9)
                            p.font.color.rgb = RGBColor(13, 110, 253)
                            p.alignment = PP_ALIGN.CENTER

                        # Notes
                        if img_data.get('notes'):
                            p = tf.add_paragraph()
                            p.text = img_data.get('notes')
                            p.font.size = Pt(8)
                            p.font.color.rgb = RGBColor(108, 117, 125)
                            p.alignment = PP_ALIGN.CENTER

                        # Move to next position based on actual image width
                        img_x += pic.width + img_spacing
                except Exception as e:
                    print(f"Error adding alternative image: {e}")
                    img_x += img_width + img_spacing
            
            # Move to next subset
            subset_x += subset_width + subset_spacing
        
        # Move to next group row
        current_row_y += row_height


def _create_single_group_layout(slide, grouped_data, control_title="Control"):
    """
    Handle single group format (backward compatibility)
    """
    # Convert to multi-group format
    single_group = {
        'group_name': 'Main Group',
        'control': grouped_data.get('control', [])[0] if grouped_data.get('control') else None,
        'alternatives': grouped_data.get('alternatives', [])
    }
    _create_clean_multi_group_layout(slide, [single_group], control_title)


# Create a wrapper function for compatibility
def create_powerpoint_from_layout_with_grouping(grouped_data, layout_mode='alternative', title="Molecular Image Arrangement", control_title="Control"):
    """
    Wrapper function for backward compatibility with existing code
    """
    return create_clean_powerpoint(grouped_data, layout_mode=layout_mode, title=title, control_title=control_title)

def create_simple_grid_powerpoint(molecules_data, title="Molecular Image Grid"):
    """
    Create a simple grid PowerPoint with 5×5 layout (25 images per slide, no labels)

    Args:
        molecules_data: List of molecule dictionaries with 'image_url' and 'molecule_id'
        title: Presentation title (not used in slides, just for metadata)

    Returns:
        BytesIO: PowerPoint file in memory
    """
    print("\n=== Creating Simple Grid PowerPoint ===")
    print(f"Total molecules: {len(molecules_data)}")

    # Create presentation
    prs = Presentation()
    prs.slide_width = Inches(13.333)  # 16:9 aspect ratio
    prs.slide_height = Inches(7.5)

    # Layout parameters for 5×5 grid
    cols = 5
    rows = 5
    images_per_slide = cols * rows  # 25

    # Calculate spacing and sizing
    margin = Inches(0.5)
    available_width = prs.slide_width - (2 * margin)
    available_height = prs.slide_height - (2 * margin)

    # Calculate image size with spacing
    h_spacing = Inches(0.15)
    v_spacing = Inches(0.15)

    img_width = (available_width - (h_spacing * (cols - 1))) / cols
    img_height = (available_height - (v_spacing * (rows - 1))) / rows

    # Track if this is the first image (skip throttle for first)
    is_first_image = True

    # Process molecules in batches of 25
    for slide_idx in range(0, len(molecules_data), images_per_slide):
        slide_molecules = molecules_data[slide_idx:slide_idx + images_per_slide]

        print(f"\nCreating slide {slide_idx // images_per_slide + 1} with {len(slide_molecules)} images")

        # Add blank slide
        blank_slide_layout = prs.slide_layouts[6]
        slide = prs.slides.add_slide(blank_slide_layout)

        # Place images in grid
        for idx, mol in enumerate(slide_molecules):
            row = idx // cols
            col = idx % cols

            # Calculate position
            x = margin + (col * (img_width + h_spacing))
            y = margin + (row * (img_height + v_spacing))

            try:
                img_stream = load_image_stream(
                    mol.get('export_url') or mol.get('image_url'),
                    apply_throttle=(not is_first_image)
                )
                is_first_image = False  # Mark that we've processed first image
                if img_stream:
                    # Add image with aspect ratio locked (same height, varying width)
                    pic = slide.shapes.add_picture(
                        img_stream,
                        x,
                        y,
                        height=img_height
                    )
                    # Center the image horizontally within its cell if it's narrower than img_width
                    if pic.width < img_width:
                        pic.left = x + (img_width - pic.width) // 2

                    print(f"  Added image {idx + 1}: {mol.get('molecule_id', 'Unknown')}")
            except Exception as e:
                print(f"  Error adding image {idx + 1}: {e}")

    # Save to BytesIO
    ppt_io = BytesIO()
    prs.save(ppt_io)
    ppt_io.seek(0)

    total_slides = (len(molecules_data) + images_per_slide - 1) // images_per_slide
    print(f"\nPowerPoint created successfully")
    print(f"  Total slides: {total_slides}")
    print(f"  File size: {len(ppt_io.getvalue())} bytes")

    return ppt_io


# Also export the clean function directly
__all__ = ['create_clean_powerpoint', 'create_powerpoint_from_layout_with_grouping', 'create_simple_grid_powerpoint']