
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.exceptions.errors import ConflictError


MEDIA_ROOT = Path("/app/media")
PRODUCT_IMAGE_DIR = MEDIA_ROOT / "products"
MAX_FILE_SIZE = 5 * 1024 * 1024

ALLOWED_TYPES = {
    "image/jpeg": (".jpg", b"\xff\xd8\xff"),
    "image/png": (".png", b"\x89PNG\r\n\x1a\n"),
    "image/webp": (".webp", b"RIFF"),
}


class LocalImageStorage:
    async def save_product_image(
        self,
        file: UploadFile,
    ) -> tuple[str, str]:
        content_type = file.content_type

        if content_type not in ALLOWED_TYPES:
            raise ConflictError(
                "Invalid image",
                "Only JPEG, PNG and WebP images are allowed",
            )

        content = await file.read(MAX_FILE_SIZE + 1)

        if not content:
            raise ConflictError("Invalid image", "File is empty")

        if len(content) > MAX_FILE_SIZE:
            raise ConflictError(
                "Invalid image",
                "Maximum image size is 5 MB",
            )

        extension, signature = ALLOWED_TYPES[content_type]

        if not content.startswith(signature):
            raise ConflictError(
                "Invalid image",
                "Image content does not match its file type",
            )

        if content_type == "image/webp":
            if len(content) < 12 or content[8:12] != b"WEBP":
                raise ConflictError(
                    "Invalid image",
                    "Invalid WebP image",
                )

        PRODUCT_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

        filename = f"{uuid.uuid4().hex}{extension}"
        file_path = PRODUCT_IMAGE_DIR / filename

        file_path.write_bytes(content)

        storage_key = f"products/{filename}"
        image_url = f"/media/{storage_key}"

        return image_url, storage_key

    def delete_product_image(self, storage_key: str) -> None:
        if not storage_key.startswith("products/"):
            return

        filename = storage_key.removeprefix("products/")

        if not filename or Path(filename).name != filename:
            return

        file_path = PRODUCT_IMAGE_DIR / filename

        if file_path.is_file():
            file_path.unlink()
