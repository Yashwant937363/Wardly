from pathlib import Path
import shutil
import urllib.parse
import uuid

import httpx


TMP_IMAGE_DIR = Path("tmp/images")


async def download_image(image_url: str) -> Path:
    """
    Download an image from a URL to a temporary local file.

    Returns:
        Path: Path to the downloaded image.
    """
    TMP_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    parsed_url = urllib.parse.urlparse(image_url)
    ext = Path(parsed_url.path).suffix or ".jpg"

    image_path = TMP_IMAGE_DIR / f"{uuid.uuid4().hex}{ext}"

    async with httpx.AsyncClient() as client:
        response = await client.get(image_url)
        response.raise_for_status()

    image_path.write_bytes(response.content)

    return image_path


def save_image_bytes(image_bytes: bytes, filename: str) -> Path:
    """
    Save image bytes to a temporary local file.

    Returns:
        Path: Path to the saved image.
    """
    TMP_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    ext = Path(filename).suffix or ".jpg"
    image_path = TMP_IMAGE_DIR / f"{uuid.uuid4().hex}{ext}"

    image_path.write_bytes(image_bytes)

    return image_path


def remove_image(image_path: Path) -> None:
    """
    Remove a temporary image file if it exists.
    """
    if image_path.exists():
        image_path.unlink()