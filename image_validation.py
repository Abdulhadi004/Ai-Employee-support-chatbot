import base64
import binascii
import os
import struct
import tempfile
import warnings
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image, UnidentifiedImageError


MAX_GENERATED_IMAGE_BYTES = 10 * 1024 * 1024
MAX_GENERATED_IMAGE_DIMENSION = 4096
MAX_GENERATED_IMAGE_PIXELS = MAX_GENERATED_IMAGE_DIMENSION ** 2
SUPPORTED_IMAGE_FORMATS = frozenset({"PNG", "JPEG", "WEBP"})


class ImageValidationError(ValueError):
    pass


def validate_cloudflare_image(image_data):
    if not isinstance(image_data, str) or not image_data:
        raise ImageValidationError("Cloudflare returned no image data.")

    max_encoded_length = 4 * ((MAX_GENERATED_IMAGE_BYTES + 2) // 3)
    if len(image_data) > max_encoded_length:
        raise ImageValidationError("Cloudflare image exceeds the file-size limit.")

    try:
        image_bytes = base64.b64decode(image_data, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ImageValidationError(
            "Cloudflare returned malformed Base64 image data."
        ) from error

    if not image_bytes:
        raise ImageValidationError("Cloudflare returned no image data.")
    if len(image_bytes) > MAX_GENERATED_IMAGE_BYTES:
        raise ImageValidationError("Cloudflare image exceeds the file-size limit.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)

            with Image.open(BytesIO(image_bytes)) as image:
                image_format = image.format
                width, height = image.size

                if image_format not in SUPPORTED_IMAGE_FORMATS:
                    raise ImageValidationError(
                        "Cloudflare returned an unsupported image format."
                    )

                if (
                    width <= 0
                    or height <= 0
                    or width > MAX_GENERATED_IMAGE_DIMENSION
                    or height > MAX_GENERATED_IMAGE_DIMENSION
                    or width * height > MAX_GENERATED_IMAGE_PIXELS
                ):
                    raise ImageValidationError(
                        "Cloudflare image dimensions are too large."
                    )

                image.verify()

            with Image.open(BytesIO(image_bytes)) as image:
                if image.format != image_format or image.size != (width, height):
                    raise ImageValidationError(
                        "Cloudflare returned an inconsistent image."
                    )
                image.load()

    except ImageValidationError:
        raise
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        UnidentifiedImageError,
        OSError,
        ValueError,
        EOFError,
        SyntaxError,
        struct.error,
        RuntimeError
    ) as error:
        raise ImageValidationError(
            "Cloudflare returned a corrupted or incomplete image."
        ) from error

    return image_bytes, image_format


def save_validated_image(directory, image_bytes, image_format):
    if image_format not in SUPPORTED_IMAGE_FORMATS:
        raise ValueError("Unsupported image format.")

    directory = Path(directory)
    image_path = directory / f"{uuid4().hex}.{image_format.lower()}"
    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=".generated-",
            suffix=".tmp",
            dir=directory,
            delete=False
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(image_bytes)
            temporary_file.flush()

        os.replace(temporary_path, image_path)
        return image_path

    except OSError:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass
        raise
