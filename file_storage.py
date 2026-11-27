
import os
import uuid
import zipfile

from pathlib import Path
from fastapi import UploadFile

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
CHUNK_SIZE = 1024 * 1024  # 1 MB

ALLOWED_FILES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png"
}

FILE_SIGNATURES = {
    ".pdf": lambda data: data.startswith(b"%PDF-"),
    ".jpg": lambda data: data.startswith(b"\xff\xd8\xff"),
    ".jpeg": lambda data: data.startswith(b"\xff\xd8\xff"),
    ".png": lambda data: data.startswith(
        b"\x89PNG\r\n\x1a\n"
    ),
    ".docx": lambda data: data.startswith(b"PK\x03\x04")
}


def validate_docx(file_path: Path) -> bool:
    try:
        with zipfile.ZipFile(file_path, "r") as archive:
            files = set(archive.namelist())

            return (
                "[Content_Types].xml" in files
                and "word/document.xml" in files
            )

    except (zipfile.BadZipFile, OSError):
        return False


async def save_uploaded_file(upload_file: UploadFile):
    original_filename = (
        (upload_file.filename or "uploaded_file")
        .replace("\\", "/")
        .rsplit("/", 1)[-1]
        .strip()
    )

    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_FILES:
        raise ValueError(
            "Unsupported file extension. Allowed formats: PDF, DOCX, JPG, JPEG, PNG"
        )

    expected_content_type = ALLOWED_FILES[extension]

    if upload_file.content_type != expected_content_type:
        raise ValueError("File content type does not match the allowed format")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid.uuid4().hex}{extension}"

    temp_path = UPLOAD_DIR / f"{uuid.uuid4().hex}.tmp"
    final_path = UPLOAD_DIR / stored_filename

    file_size = 0
    first_chunk = b""

    try:
        with open(temp_path, "wb") as file:

            while True:
                chunk = await upload_file.read(CHUNK_SIZE)

                if not chunk:
                    break

                if not first_chunk:
                    first_chunk = chunk[:16]

                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise ValueError("File size exceeds the 10 MB limit")

                file.write(chunk)

        if file_size == 0:
            raise ValueError("Uploaded file is empty")

        signature_validator = FILE_SIGNATURES[extension]

        if not signature_validator(first_chunk):
            raise ValueError("File content does not match its extension")

        if extension == ".docx" and not validate_docx(temp_path):
            raise ValueError("Invalid DOCX document")

        os.replace(temp_path, final_path)

        return {
            "original_filename": original_filename,
            "stored_filename": stored_filename,
            "content_type": expected_content_type,
            "file_size": file_size,
            "file_path": str(final_path)
        }

    except Exception:
        if temp_path.exists():
            temp_path.unlink()

        raise

    finally:
        await upload_file.close()
