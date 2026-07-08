"""
Layout Helper Functions
Utility functions for processing table data and generating image layouts
"""

from collections import defaultdict
from typing import List, Dict, Tuple
import os
import random
import requests
from functools import lru_cache
import base64
from io import BytesIO
from PIL import Image


def _check_server_accessible() -> bool:
    """
    Check if the image server is accessible

    NOTE: This function is NOT cached to ensure each user/request gets fresh results.
    Different users may have different network access (VPN, firewall, etc.)
    """
    print(f"\n[DEBUG] _check_server_accessible: Checking server accessibility...")
    try:
        print(f"[DEBUG] _check_server_accessible: Sending HEAD request to http://pipeline-srvr.systimmune.net/ with 5s timeout...")
        response = requests.head("http://pipeline-srvr.systimmune.net/", timeout=5)
        print(f"[DEBUG] _check_server_accessible: Server response status code: {response.status_code}")
        is_accessible = response.status_code < 400
        print(f"[DEBUG] _check_server_accessible: Server accessible: {is_accessible}")
        return is_accessible
    except requests.exceptions.Timeout as e:
        print(f"[ERROR] _check_server_accessible: Server check timed out after 5s")
        print(f"[ERROR] _check_server_accessible: Error: {str(e)}")
        return False
    except Exception as e:
        print(f"[ERROR] _check_server_accessible: Failed to check server accessibility")
        print(f"[ERROR] _check_server_accessible: Error type: {type(e).__name__}")
        print(f"[ERROR] _check_server_accessible: Error: {str(e)}")
        return False


@lru_cache(maxsize=50)  # Reduced from 100 to 50 to lower memory pressure
def _image_to_base64(image_source: str) -> str:
    """
    Convert an image (from URL or file path) to base64 data URI

    Args:
        image_source: URL or file path to the image

    Returns:
        str: Base64-encoded data URI (data:image/png;base64,...)
    """
    print(f"\n{'='*80}")
    print(f"[DEBUG] _image_to_base64: Starting conversion for: {image_source}")

    try:
        # Handle URL
        if image_source.startswith('http://') or image_source.startswith('https://'):
            print(f"[DEBUG] _image_to_base64: Detected HTTP/HTTPS URL")
            print(f"[DEBUG] _image_to_base64: Requesting URL with 10s timeout...")
            response = requests.get(image_source, timeout=10)
            print(f"[DEBUG] _image_to_base64: Response status code: {response.status_code}")
            print(f"[DEBUG] _image_to_base64: Response headers: {dict(response.headers)}")
            response.raise_for_status()
            image_bytes = response.content
            print(f"[DEBUG] _image_to_base64: Downloaded {len(image_bytes)} bytes")
        # Handle file:// URL
        elif image_source.startswith('file:///'):
            file_path = image_source.replace('file:///', '').replace('/', os.sep)
            print(f"[DEBUG] _image_to_base64: Detected file:// URL, converted to path: {file_path}")
            print(f"[DEBUG] _image_to_base64: Checking if file exists: {os.path.exists(file_path)}")
            with open(file_path, 'rb') as f:
                image_bytes = f.read()
            print(f"[DEBUG] _image_to_base64: Read {len(image_bytes)} bytes from file")
        # Handle regular file path
        else:
            print(f"[DEBUG] _image_to_base64: Detected regular file path")
            print(f"[DEBUG] _image_to_base64: Checking if file exists: {os.path.exists(image_source)}")
            with open(image_source, 'rb') as f:
                image_bytes = f.read()
            print(f"[DEBUG] _image_to_base64: Read {len(image_bytes)} bytes from file")

        # Verify we got actual image data
        if len(image_bytes) == 0:
            print(f"[ERROR] _image_to_base64: Image bytes length is 0 - empty file!")
            raise ValueError("Image file is empty (0 bytes)")

        # Convert to base64
        print(f"[DEBUG] _image_to_base64: Encoding {len(image_bytes)} bytes to base64...")
        encoded = base64.b64encode(image_bytes).decode('utf-8')
        print(f"[DEBUG] _image_to_base64: Base64 encoded string length: {len(encoded)} characters")

        # Determine image type (default to png)
        if image_source.lower().endswith('.jpg') or image_source.lower().endswith('.jpeg'):
            mime_type = 'image/jpeg'
        elif image_source.lower().endswith('.gif'):
            mime_type = 'image/gif'
        else:
            mime_type = 'image/png'

        print(f"[DEBUG] _image_to_base64: Detected MIME type: {mime_type}")
        print(f"[SUCCESS] _image_to_base64: Successfully converted image!")
        print(f"{'='*80}\n")

        return f"data:{mime_type};base64,{encoded}"

    except requests.exceptions.Timeout as e:
        print(f"[ERROR] _image_to_base64: Request timeout after 10s for {image_source}")
        print(f"[ERROR] _image_to_base64: Error details: {str(e)}")
        print(f"{'='*80}\n")
        # Return a placeholder gray image
        return "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mN8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] _image_to_base64: HTTP request failed for {image_source}")
        print(f"[ERROR] _image_to_base64: Error type: {type(e).__name__}")
        print(f"[ERROR] _image_to_base64: Error details: {str(e)}")
        print(f"{'='*80}\n")
        # Return a placeholder gray image
        return "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mN8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="
    except FileNotFoundError as e:
        print(f"[ERROR] _image_to_base64: File not found: {image_source}")
        print(f"[ERROR] _image_to_base64: Error details: {str(e)}")
        print(f"{'='*80}\n")
        # Return a placeholder gray image
        return "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mN8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="
    except Exception as e:
        print(f"[ERROR] _image_to_base64: Unexpected error converting image to base64")
        print(f"[ERROR] _image_to_base64: Error type: {type(e).__name__}")
        print(f"[ERROR] _image_to_base64: Error details: {str(e)}")
        print(f"[ERROR] _image_to_base64: Image source: {image_source}")
        print(f"{'='*80}\n")
        # Return a placeholder gray image
        return "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mN8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="


def sanitize_project_id(project_id: str) -> str:
    """
    Remove whitespace and control characters from project ID

    Handles invisible characters like \r, \n, \t that can appear from copy/paste
    operations from Excel, text files, etc.

    Args:
        project_id: Raw project ID string

    Returns:
        str: Cleaned project ID without whitespace or control characters
    """
    if not project_id:
        return project_id

    # Remove all types of whitespace and control characters
    cleaned = project_id.strip()  # Remove leading/trailing whitespace
    cleaned = cleaned.replace('\r', '')  # Remove carriage returns
    cleaned = cleaned.replace('\n', '')  # Remove line feeds
    cleaned = cleaned.replace('\t', '')  # Remove tabs

    if cleaned != project_id:
        print(f"[SANITIZE] Cleaned project ID: '{repr(project_id)}' → '{cleaned}'")

    return cleaned


def get_local_image_path(molecule_id: str = None, project_id: str = None) -> str:
    """Get a local image path for testing purposes"""
    local_dir = r"C:\Users\Chris\PycharmProjects\PythonProject5\project_images"
    
    # Available local images
    local_images = [
        "milstein-antibodies-m3.png",
        "download.png", 
        "test3.png"
    ]
    
    # Use a deterministic selection based on the ID to ensure consistency
    img_id = molecule_id if molecule_id else project_id
    if img_id:
        # Use hash of ID to select image consistently
        index = hash(img_id) % len(local_images)
        selected_image = local_images[index]
    else:
        # Default to first image
        selected_image = local_images[0]
    
    # Return file:// URL for local image
    local_path = os.path.join(local_dir, selected_image)
    return f"file:///{local_path.replace(os.sep, '/')}"


def get_raw_image_url(molecule_id: str = None, project_id: str = None, use_local: bool = None) -> str:
    """
    Generate the raw image URL (no base64 encoding) for server-side processing like PowerPoint export

    Args:
        molecule_id: The molecule identifier (optional, will use project_id if not provided)
        project_id: The project identifier (used as fallback for molecule_id)
        use_local: Force use of local images (if None, uses server only)

    Returns:
        str: The raw URL to the image or file path
    """
    # Sanitize the image ID to remove whitespace/control characters
    img_id = molecule_id if molecule_id else project_id
    img_id = sanitize_project_id(img_id)

    # Check if we should force local images (for testing only)
    force_local = os.getenv('USE_LOCAL_IMAGES', 'false').lower() == 'true'

    if use_local is True or force_local:
        print(f"[DEBUG] get_raw_image_url: Using local images (forced - testing mode)")
        return get_local_image_path(img_id, img_id)

    # Production behavior: Always use server, no fallback
    server_url = f"http://pipeline-srvr.systimmune.net/imgs/{img_id}.png"
    print(f"[DEBUG] get_raw_image_url: Using server URL: {server_url}")

    return server_url


def get_image_url(molecule_id: str = None, project_id: str = None, use_local: bool = None) -> str:
    """
    Generate the base64-encoded image data URI for a given molecule ID or project ID

    Args:
        molecule_id: The molecule identifier (optional, will use project_id if not provided)
        project_id: The project identifier (used as fallback for molecule_id)
        use_local: Force use of local images (if None, uses server only)

    Returns:
        str: Base64-encoded data URI (data:image/png;base64,...)
    """
    img_id = molecule_id if molecule_id else project_id
    print(f"\n" + "="*80)
    print(f"[DEBUG] get_image_url: Called for molecule_id='{molecule_id}', project_id='{project_id}'")
    print(f"[DEBUG] get_image_url: Raw image ID: '{repr(img_id)}'")

    # Sanitize the image ID to remove whitespace/control characters
    img_id = sanitize_project_id(img_id)
    print(f"[DEBUG] get_image_url: Sanitized image ID: '{img_id}'")

    # Check if we should force local images (for testing only)
    force_local = os.getenv('USE_LOCAL_IMAGES', 'false').lower() == 'true'
    print(f"[DEBUG] get_image_url: use_local={use_local}, force_local={force_local}")

    if use_local is True or force_local:
        print(f"[DEBUG] get_image_url: Using local images (forced - testing mode)")
        local_path = get_local_image_path(img_id, img_id)
        print(f"[DEBUG] get_image_url: Local path: {local_path}")
        return _image_to_base64(local_path)

    # Production behavior: Always use server, no fallback
    # (Local fallback caused issues with different users having different paths)
    server_url = f"http://pipeline-srvr.systimmune.net/imgs/{img_id}.png"
    print(f"[DEBUG] get_image_url: Fetching from server URL: {server_url}")

    return _image_to_base64(server_url)


def validate_table_data(data: List[Dict]) -> Tuple[bool, List[str]]:
    """
    Validate the configuration table data

    Args:
        data: List of row dictionaries from the DataTable

    Returns:
        Tuple of (is_valid, error_messages)
    """
    errors = []

    if not data or len(data) == 0:
        errors.append("No data rows configured")
        return False, errors

    for idx, row in enumerate(data):
        row_num = idx + 1

        # Check required fields
        if not row.get('project_id'):
            errors.append(f"Row {row_num}: Project ID is required")

        if not row.get('phase'):
            errors.append(f"Row {row_num}: Phase is required")

        if not row.get('group'):
            errors.append(f"Row {row_num}: Group is required")

        if not row.get('subset'):
            errors.append(f"Row {row_num}: Subset is required")

    is_valid = len(errors) == 0
    return is_valid, errors


def group_images_by_group_and_subset(data: List[Dict]) -> Dict:
    """
    Group image data by group and subset

    Args:
        data: List of row dictionaries from the DataTable

    Returns:
        Dict: Nested dictionary organized by group and subset
        Structure: {group: {subset: [image_data_list]}}
    """
    grouped = defaultdict(lambda: defaultdict(list))

    for row in data:
        group = row.get('group', 'Ungrouped')
        subset = row.get('subset', 'Default')

        # Add image URL to the row data
        row_with_url = row.copy()
        row_with_url['image_url'] = get_image_url(
            molecule_id=row.get('molecule_id'),
            project_id=row.get('project_id')
        )

        grouped[group][subset].append(row_with_url)

    return dict(grouped)


def calculate_stats(data: List[Dict]) -> Dict:
    """
    Calculate statistics about the configuration

    Args:
        data: List of row dictionaries from the DataTable

    Returns:
        Dict: Statistics dictionary
    """
    if not data:
        return {
            'total_images': 0,
            'total_groups': 0,
            'total_phases': 0,
            'total_projects': 0,
            'groups': [],
            'phases': [],
            'projects': []
        }

    groups = set()
    phases = set()
    projects = set()

    for row in data:
        if row.get('group'):
            groups.add(row['group'])
        if row.get('phase'):
            phases.add(row['phase'])
        if row.get('project_id'):
            projects.add(row['project_id'])

    return {
        'total_images': len(data),
        'total_groups': len(groups),
        'total_phases': len(phases),
        'total_projects': len(projects),
        'groups': sorted(list(groups)),
        'phases': sorted(list(phases)),
        'projects': sorted(list(projects))
    }


def sort_grouped_data(grouped_data: Dict) -> List[Tuple[str, str, List[Dict]]]:
    """
    Sort grouped data for consistent display order

    Args:
        grouped_data: Nested dictionary from group_images_by_group_and_subset

    Returns:
        List of tuples: [(group, subset, images_list)]
    """
    sorted_groups = []

    for group in sorted(grouped_data.keys()):
        for subset in sorted(grouped_data[group].keys()):
            images = grouped_data[group][subset]
            sorted_groups.append((group, subset, images))

    return sorted_groups


def filter_images_by_selection(data: List[Dict], selected_molecule_ids: List[str]) -> List[Dict]:
    """
    Filter images based on selected molecule IDs or project IDs

    Args:
        data: List of all image data
        selected_molecule_ids: List of molecule/project IDs to include

    Returns:
        List[Dict]: Filtered list of image data
    """
    return [
        {**row, 'image_url': get_image_url(
            molecule_id=row.get('molecule_id'),
            project_id=row.get('project_id')
        )}
        for row in data
        if row.get('molecule_id', row.get('project_id')) in selected_molecule_ids
    ]


def export_table_to_csv(data: List[Dict]) -> str:
    """
    Convert table data to CSV format

    Args:
        data: List of row dictionaries

    Returns:
        str: CSV formatted string
    """
    if not data:
        return ""

    # Headers
    headers = ['molecule_id', 'phase', 'project_id', 'group', 'subset', 'notes']
    csv_lines = [','.join(headers)]

    # Data rows
    for row in data:
        values = [
            str(row.get(header, '')).replace(',', ';')  # Replace commas to avoid CSV issues
            for header in headers
        ]
        csv_lines.append(','.join(values))

    return '\n'.join(csv_lines)


def get_phase_color(phase: str) -> str:
    """
    Get a consistent color for each phase

    Args:
        phase: Phase name

    Returns:
        str: Bootstrap color name
    """
    phase_colors = {
        'Sequence Design': 'primary',
        'Plasmid Design': 'success',
        'Transfection Purification': 'warning',
        'UCOE Clone': 'info',
        'CLD Development': 'danger'
    }
    return phase_colors.get(phase, 'secondary')
