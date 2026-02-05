"""
Image caching utilities for the Molecule Stability Dashboard
"""
import os
import base64
from typing import Dict, Optional
from ..config import AVAILABLE_IMAGES, IMAGE_DIRECTORY


class ImageCache:
    """Cache for base64-encoded images to avoid repeated file reads."""

    def __init__(self):
        """Initialize the image cache."""
        self._cache: Dict[str, str] = {}
        self._load_all_images()

    def _load_all_images(self) -> None:
        """Pre-load all available images into cache."""
        for image_file in AVAILABLE_IMAGES:
            self._load_image(image_file)

    def _load_image(self, image_file: str) -> None:
        """
        Load a single image into cache.

        Args:
            image_file: Name of the image file
        """
        image_path = os.path.join(IMAGE_DIRECTORY, image_file)

        try:
            if os.path.exists(image_path):
                with open(image_path, 'rb') as f:
                    encoded_image = base64.b64encode(f.read()).decode()

                image_type = 'png' if image_file.endswith('.png') else 'jpeg'
                self._cache[image_file] = f"data:image/{image_type};base64,{encoded_image}"
            else:
                print(f"Warning: Image file not found: {image_path}")
        except Exception as e:
            print(f"Error loading image {image_file}: {e}")

    def get_image(self, image_file: str) -> Optional[str]:
        """
        Get base64-encoded image data from cache.

        Args:
            image_file: Name of the image file

        Returns:
            Base64-encoded image data URI or None if not found
        """
        if image_file not in self._cache:
            # Try to load it if it wasn't in the initial cache
            self._load_image(image_file)

        return self._cache.get(image_file)

    def get_image_path(self, image_file: str) -> str:
        """
        Get the relative path for an image file.

        Args:
            image_file: Name of the image file

        Returns:
            Relative path to the image
        """
        return f'{IMAGE_DIRECTORY}/{image_file}'

    def clear_cache(self) -> None:
        """Clear all cached images."""
        self._cache.clear()

    def reload_cache(self) -> None:
        """Reload all images into cache."""
        self.clear_cache()
        self._load_all_images()


# Global image cache instance
_image_cache = None


def get_image_cache() -> ImageCache:
    """
    Get the global image cache instance (singleton pattern).

    Returns:
        ImageCache instance
    """
    global _image_cache
    if _image_cache is None:
        _image_cache = ImageCache()
    return _image_cache
