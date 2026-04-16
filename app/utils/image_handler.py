"""
Image processing and handling utilities.
Supports downloading from URLs, resizing, and format conversion.
"""

import os
import uuid
import requests
from pathlib import Path
from PIL import Image
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

# Platform-recommended image dimensions
PLATFORM_SIZES = {
    "twitter": (1200, 675),       # 16:9 recommended
    "linkedin": (1200, 627),      # 1.91:1 recommended
    "instagram": (1080, 1080),    # 1:1 square
    "instagram_story": (1080, 1920),  # 9:16 vertical
}


class ImageHandler:
    """Download, resize, and prepare images for different platforms."""

    def __init__(self, media_dir: str = os.path.join("data", "media")):
        self.media_dir = media_dir
        os.makedirs(media_dir, exist_ok=True)

    def download_image(self, url: str, filename: str = None) -> str:
        """
        Download an image from URL and save to media directory.
        Returns the local file path.
        """
        try:
            if not filename:
                ext = Path(url).suffix or ".jpg"
                filename = f"{uuid.uuid4().hex}{ext}"

            filepath = os.path.join(self.media_dir, filename)

            response = requests.get(url, timeout=30, stream=True)
            response.raise_for_status()

            with open(filepath, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            logger.info(f"Image downloaded: {filepath}")
            return filepath

        except requests.RequestException as e:
            logger.error(f"Failed to download image from {url}: {e}")
            raise

    def resize_for_platform(self, image_path: str, platform: str) -> str:
        """
        Resize an image to fit platform-recommended dimensions.
        Returns path to the resized image.
        """
        try:
            if platform not in PLATFORM_SIZES:
                logger.warning(f"No size mapping for platform: {platform}. Using original.")
                return image_path

            target_size = PLATFORM_SIZES[platform]
            img = Image.open(image_path)

            # Convert RGBA to RGB if needed (for JPEG compatibility)
            if img.mode == "RGBA":
                background = Image.new("RGB", img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[3])
                img = background

            # Resize maintaining aspect ratio with padding
            img.thumbnail(target_size, Image.Resampling.LANCZOS)

            # Create output path
            stem = Path(image_path).stem
            ext = Path(image_path).suffix or ".jpg"
            output_path = os.path.join(
                self.media_dir, f"{stem}_{platform}{ext}"
            )

            img.save(output_path, quality=95, optimize=True)
            logger.info(f"Image resized for {platform}: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Failed to resize image: {e}")
            return image_path

    def validate_image(self, image_path: str) -> bool:
        """Check if a file is a valid image."""
        try:
            img = Image.open(image_path)
            img.verify()
            return True
        except Exception:
            return False

    def get_image_info(self, image_path: str) -> dict:
        """Get image metadata."""
        try:
            img = Image.open(image_path)
            return {
                "width": img.width,
                "height": img.height,
                "format": img.format,
                "mode": img.mode,
                "size_bytes": os.path.getsize(image_path),
            }
        except Exception as e:
            return {"error": str(e)}
