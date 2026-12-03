import sqlite3
import stat
import time
from pathlib import Path

from image_validation import save_validated_image


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "chat_history.db"
MAX_GENERATED_IMAGE_STORAGE_BYTES = 500 * 1024 * 1024
GENERATED_IMAGE_RETENTION_DAYS = 30
GENERATED_IMAGE_URL_PREFIX = "/generated_images/"


class GeneratedImageStorageLimitError(Exception):
    def __init__(self, used_bytes, requested_bytes, limit_bytes):
        super().__init__("Generated image storage limit reached.")
        self.used_bytes = used_bytes
        self.requested_bytes = requested_bytes
        self.limit_bytes = limit_bytes


def _regular_files(directory):
    directory = Path(directory)
    if not directory.exists():
        return []

    files = []
    for path in directory.iterdir():
        try:
            if stat.S_ISREG(path.lstat().st_mode):
                files.append(path)
        except FileNotFoundError:
            continue
    return files


def get_generated_image_storage_usage(directory):
    files = _regular_files(directory)
    used_bytes = 0
    file_count = 0

    for path in files:
        try:
            file_size = path.lstat().st_size
        except FileNotFoundError:
            continue
        used_bytes += file_size
        file_count += 1

    return {
        "used_bytes": used_bytes,
        "file_count": file_count
    }


def cleanup_expired_generated_images(directory, now=None):
    directory = Path(directory)
    if not directory.exists():
        return 0

    current_time = time.time() if now is None else now
    cutoff = current_time - GENERATED_IMAGE_RETENTION_DAYS * 24 * 60 * 60
    connection = sqlite3.connect(DB_PATH, timeout=30.0)
    deleted_count = 0

    try:
        for path in _regular_files(directory):
            try:
                modified_at = path.lstat().st_mtime
            except FileNotFoundError:
                continue

            if modified_at >= cutoff:
                continue

            image_url = f"{GENERATED_IMAGE_URL_PREFIX}{path.name}"
            connection.execute("BEGIN IMMEDIATE")
            try:
                connection.execute(
                    "UPDATE messages SET image_url = NULL WHERE image_url = ?",
                    (image_url,)
                )
                connection.commit()
            except sqlite3.Error:
                connection.rollback()
                raise

            try:
                path.unlink()
            except FileNotFoundError:
                continue

            deleted_count += 1

        return deleted_count

    finally:
        connection.close()


def save_generated_image(
    directory,
    image_bytes,
    image_format,
    storage_limit_bytes=MAX_GENERATED_IMAGE_STORAGE_BYTES
):
    if storage_limit_bytes <= 0:
        raise ValueError("Storage limit must be positive.")

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    cleanup_expired_generated_images(directory)

    connection = sqlite3.connect(DB_PATH, timeout=30.0)
    image_path = None

    try:
        connection.execute("BEGIN IMMEDIATE")
        used_bytes = get_generated_image_storage_usage(directory)["used_bytes"]

        if used_bytes + len(image_bytes) > storage_limit_bytes:
            connection.rollback()
            raise GeneratedImageStorageLimitError(
                used_bytes,
                len(image_bytes),
                storage_limit_bytes
            )

        image_path = save_validated_image(
            directory,
            image_bytes,
            image_format
        )
        connection.commit()
        return image_path

    except (OSError, sqlite3.Error):
        if connection.in_transaction:
            connection.rollback()
        if image_path is not None:
            try:
                image_path.unlink()
            except FileNotFoundError:
                pass
        raise

    finally:
        connection.close()
