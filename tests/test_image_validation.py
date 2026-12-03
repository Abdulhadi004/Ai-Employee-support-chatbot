import base64
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import image_validation
from image_validation import (
    ImageValidationError,
    save_validated_image,
    validate_cloudflare_image
)


class CloudflareImageValidationTests(unittest.TestCase):
    @staticmethod
    def create_image(image_format, size=(12, 8)):
        output = io.BytesIO()
        Image.new("RGB", size, color="blue").save(output, format=image_format)
        return output.getvalue()

    def test_accepts_only_supported_formats(self):
        for image_format in ("PNG", "JPEG", "WEBP"):
            with self.subTest(image_format=image_format):
                encoded_image = base64.b64encode(
                    self.create_image(image_format)
                ).decode("ascii")

                image_bytes, detected_format = validate_cloudflare_image(
                    encoded_image
                )

                self.assertEqual(detected_format, image_format)
                self.assertTrue(image_bytes)

    def test_rejects_malformed_base64(self):
        with self.assertRaises(ImageValidationError):
            validate_cloudflare_image("not-valid-base64!")

    def test_rejects_image_over_file_size_limit(self):
        image_bytes = self.create_image("PNG")
        encoded_image = base64.b64encode(image_bytes).decode("ascii")

        with patch.object(
            image_validation,
            "MAX_GENERATED_IMAGE_BYTES",
            len(image_bytes) - 1
        ):
            with self.assertRaisesRegex(ImageValidationError, "file-size limit"):
                validate_cloudflare_image(encoded_image)

    def test_rejects_unsupported_format(self):
        encoded_image = base64.b64encode(
            self.create_image("GIF")
        ).decode("ascii")

        with self.assertRaisesRegex(ImageValidationError, "unsupported"):
            validate_cloudflare_image(encoded_image)

    def test_rejects_corrupted_image_data(self):
        incomplete_image = self.create_image("PNG")[:-12]
        encoded_image = base64.b64encode(incomplete_image).decode("ascii")

        with self.assertRaises(ImageValidationError):
            validate_cloudflare_image(encoded_image)

    def test_rejects_unreasonable_dimensions(self):
        encoded_image = base64.b64encode(
            self.create_image("PNG", size=(9, 1))
        ).decode("ascii")

        with patch.object(
            image_validation,
            "MAX_GENERATED_IMAGE_DIMENSION",
            8
        ):
            with self.assertRaisesRegex(ImageValidationError, "dimensions"):
                validate_cloudflare_image(encoded_image)

    def test_saves_validated_image_atomically_with_detected_extension(self):
        image_bytes = self.create_image("PNG")

        with tempfile.TemporaryDirectory() as directory:
            path = save_validated_image(directory, image_bytes, "PNG")

            self.assertEqual(path.parent, Path(directory))
            self.assertEqual(path.suffix, ".png")
            self.assertEqual(path.read_bytes(), image_bytes)
            self.assertEqual(
                [item.name for item in Path(directory).iterdir()],
                [path.name]
            )


if __name__ == "__main__":
    unittest.main()
