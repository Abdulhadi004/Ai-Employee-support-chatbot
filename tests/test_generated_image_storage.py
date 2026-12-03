import os
import sqlite3
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import generated_image_storage
from generated_image_storage import (
    GeneratedImageStorageLimitError,
    cleanup_expired_generated_images,
    get_generated_image_storage_usage,
    save_generated_image
)


class GeneratedImageStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.image_dir = self.root / "generated_images"
        self.image_dir.mkdir()
        self.db_path = self.root / "chat_history.db"
        self.db_path_patch = patch.object(
            generated_image_storage,
            "DB_PATH",
            self.db_path
        )
        self.db_path_patch.start()
        self.addCleanup(self.db_path_patch.stop)

        connection = sqlite3.connect(self.db_path)
        try:
            connection.execute("""
                CREATE TABLE messages (
                    id INTEGER PRIMARY KEY,
                    image_url TEXT
                )
            """)
            connection.commit()
        finally:
            connection.close()

    def test_usage_reports_regular_file_sizes(self):
        (self.image_dir / "one.png").write_bytes(b"123")
        (self.image_dir / "two.webp").write_bytes(b"12345")

        self.assertEqual(
            get_generated_image_storage_usage(self.image_dir),
            {"used_bytes": 8, "file_count": 2}
        )

    def test_cleanup_removes_old_images_and_clears_history_references(self):
        old_image = self.image_dir / "old.png"
        recent_image = self.image_dir / "recent.webp"
        old_image.write_bytes(b"old")
        recent_image.write_bytes(b"recent")
        now = time.time()
        old_timestamp = now - (
            generated_image_storage.GENERATED_IMAGE_RETENTION_DAYS
            * 24 * 60 * 60
            + 1
        )
        os.utime(old_image, (old_timestamp, old_timestamp))

        connection = sqlite3.connect(self.db_path)
        try:
            connection.executemany(
                "INSERT INTO messages (image_url) VALUES (?)",
                [
                    (f"/generated_images/{old_image.name}",),
                    (f"/generated_images/{recent_image.name}",)
                ]
            )
            connection.commit()
        finally:
            connection.close()

        deleted = cleanup_expired_generated_images(
            self.image_dir,
            now=now
        )

        self.assertEqual(deleted, 1)
        self.assertFalse(old_image.exists())
        self.assertTrue(recent_image.exists())

        connection = sqlite3.connect(self.db_path)
        try:
            references = connection.execute(
                "SELECT image_url FROM messages ORDER BY id"
            ).fetchall()
        finally:
            connection.close()
        self.assertEqual(
            references,
            [(None,), (f"/generated_images/{recent_image.name}",)]
        )

    def test_storage_limit_prevents_writing_over_capacity(self):
        (self.image_dir / "existing.png").write_bytes(b"12345678")

        with self.assertRaises(GeneratedImageStorageLimitError):
            save_generated_image(
                self.image_dir,
                b"abc",
                "PNG",
                storage_limit_bytes=10
            )

        self.assertEqual(
            get_generated_image_storage_usage(self.image_dir)["used_bytes"],
            8
        )

    def test_concurrent_saves_cannot_exceed_storage_limit(self):
        def save():
            try:
                save_generated_image(
                    self.image_dir,
                    b"123456",
                    "PNG",
                    storage_limit_bytes=10
                )
                return True
            except GeneratedImageStorageLimitError:
                return False

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: save(), range(2)))

        self.assertEqual(sum(results), 1)
        self.assertEqual(
            get_generated_image_storage_usage(self.image_dir)["used_bytes"],
            6
        )


if __name__ == "__main__":
    unittest.main()
