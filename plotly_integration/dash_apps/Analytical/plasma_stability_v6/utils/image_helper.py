"""
Molecule Image Helper
Handles fetching molecule structure images
"""

import os
import requests
import base64
from functools import lru_cache


@lru_cache(maxsize=1)
def _check_server_accessible() -> bool:
    """Check if the image server is accessible (cached for performance)"""
    try:
        response = requests.head("http://pipeline-srvr.systimmune.net/", timeout=5)
        return response.status_code < 400
    except:
        return False


def get_local_image_path(molecule_id: str) -> str:
    """
    Get a local fallback image path

    Args:
        molecule_id: The molecule identifier

    Returns:
        str: Path to local placeholder image
    """
    # Use a placeholder image in the template folder
    template_dir = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'template'
    )
    placeholder = os.path.join(template_dir, 'img.png')

    if os.path.exists(placeholder):
        return f"file:///{placeholder.replace(os.sep, '/')}"

    # Return a data URL placeholder if file doesn't exist
    return "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='200'%3E%3Crect width='200' height='200' fill='%23f3f4f6'/%3E%3Ctext x='50%25' y='50%25' text-anchor='middle' dy='.3em' fill='%239ca3af' font-family='Arial' font-size='14'%3ENo Image%3C/text%3E%3C/svg%3E"


def _fetch_image_as_base64(url: str) -> str:
    """
    Fetch an image from a URL and convert to base64 data URL

    Args:
        url: HTTP URL to the image

    Returns:
        str: Base64-encoded data URL, or SVG placeholder on failure
    """
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            img_data = base64.b64encode(response.content).decode()
            return f"data:image/png;base64,{img_data}"
        else:
            print(f"Failed to fetch image from {url}: {response.status_code}")
            return get_local_image_path("unknown")
    except Exception as e:
        print(f"Error fetching image from {url}: {str(e)}")
        return get_local_image_path("unknown")


def get_molecule_image_url(molecule_id: str, use_local: bool = None, for_display: bool = False) -> str:
    """
    Generate the image URL for a given molecule ID
    With intelligent fallback to local images

    Args:
        molecule_id: The molecule identifier
        use_local: Force use of local images (if None, auto-detects server availability)
        for_display: If True, returns base64-encoded data URL for browser display (HTTPS-safe)
                     If False, returns HTTP URL for server-side use (e.g., PowerPoint export)

    Returns:
        str: The full URL to the molecule image or base64 data URL
    """
    if not molecule_id:
        return get_local_image_path("unknown")

    # Check if we should force local images
    force_local = os.getenv('USE_LOCAL_IMAGES', 'false').lower() == 'true'

    if use_local is True or force_local:
        return get_local_image_path(molecule_id)

    # Try server first
    server_url = f"http://pipeline-srvr.systimmune.net/imgs/{molecule_id}.png"

    # Check if server is available
    if _check_server_accessible():
        # If for display in browser, convert to base64 to avoid mixed content issues
        if for_display:
            return _fetch_image_as_base64(server_url)
        else:
            # For server-side use (PowerPoint), return HTTP URL
            return server_url
    else:
        print(f"Server not available, using local image for {molecule_id}")
        return get_local_image_path(molecule_id)
