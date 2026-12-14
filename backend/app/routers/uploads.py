import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from app.config import settings
from app.models import User
from app.security import get_current_user

router = APIRouter(prefix="/uploads", tags=["uploads"])

MAX_BYTES = 5 * 1024 * 1024
EXTENSIONS = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}


def _looks_like(content_type: str, data: bytes) -> bool:
    if content_type == "image/png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if content_type == "image/jpeg":
        return data.startswith(b"\xff\xd8\xff")
    if content_type == "image/webp":
        return data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


async def save_image(file: UploadFile) -> str:
    """Valida e salva a imagem; devolve o caminho público (/uploads/<arquivo>)."""
    invalid = HTTPException(status.HTTP_400_BAD_REQUEST, "Imagem inválida")
    content_type = file.content_type or ""
    if content_type not in EXTENSIONS:
        raise invalid
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES or not _looks_like(content_type, data):
        raise invalid
    name = f"{uuid.uuid4().hex}.{EXTENSIONS[content_type]}"
    folder = Path(settings.upload_dir)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_bytes(data)
    return f"/uploads/{name}"


@router.post("/image", status_code=status.HTTP_201_CREATED)
async def upload_image(file: UploadFile, user: User = Depends(get_current_user)) -> dict:
    return {"path": await save_image(file)}
