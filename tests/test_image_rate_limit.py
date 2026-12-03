import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import image_rate_limit


class ImageGenerationRateLimitTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path_patch = patch.object(
            image_rate_limit,
            "DB_PATH",
            Path(self.temp_dir.name) / "chat_history.db"
        )
        self.db_path_patch.start()
        self.addCleanup(self.db_path_patch.stop)

    def test_limit_is_enforced_per_user(self):
        for _ in range(5):
            self.assertTrue(
                image_rate_limit.record_image_generation_request(
                    1,
                    max_requests=5
                )
            )

        self.assertFalse(
            image_rate_limit.record_image_generation_request(
                1,
                max_requests=5
            )
        )
        self.assertTrue(
            image_rate_limit.record_image_generation_request(
                2,
                max_requests=5
            )
        )

    def test_requests_older_than_window_do_not_count(self):
        image_rate_limit.record_image_generation_request(
            99,
            max_requests=1
        )
        connection = sqlite3.connect(image_rate_limit.DB_PATH)
        try:
            connection.execute(
                """
                INSERT INTO image_generation_requests (user_id, requested_at)
                VALUES (?, ?)
                """,
                (
                    1,
                    datetime.now(timezone.utc).timestamp() - 3601
                )
            )
            connection.commit()
        finally:
            connection.close()

        self.assertTrue(
            image_rate_limit.record_image_generation_request(
                1,
                max_requests=1
            )
        )


if __name__ == "__main__":
    unittest.main()
