import io
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile, status
from PIL import Image, ImageOps
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import StoredImage, User
from app.routers.common import not_found
from app.security import get_current_user

router = APIRouter(prefix="/uploads", tags=["uploads"])

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 50_000_000
MAX_SIDE = 512
FORMATS = {"image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WEBP"}
MEDIA_TYPES = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}
IMAGE_NAME = re.compile(r"([0-9a-f]{32})\.(png|jpg|webp)")


def _shrink(data: bytes, image_format: str) -> bytes:
    """Reduz para 512 px em WebP e descarta os metadados (a foto do celular pode trazer a localização)."""
    with Image.open(io.BytesIO(data), formats=[image_format]) as image:
        if image.width * image.height > MAX_PIXELS:
            raise ValueError("imagem grande demais")
        image = ImageOps.exif_transpose(image)
        image.thumbnail((MAX_SIDE, MAX_SIDE))
        clean = image.convert("RGBA" if image.has_transparency_data else "RGB")
        clean.info.clear()
        output = io.BytesIO()
        clean.save(output, "WEBP", quality=85)
        return output.getvalue()


def save_image(db: Session, user: User, file: UploadFile) -> str:
    """Valida e guarda a imagem no banco (sem commit); devolve o caminho público."""
    invalid = HTTPException(status.HTTP_400_BAD_REQUEST, "Imagem inválida")
    image_format = FORMATS.get(file.content_type or "")
    if image_format is None:
        raise invalid
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise invalid
    try:
        small = _shrink(data, image_format)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise invalid
    image = StoredImage(id=uuid.uuid4().hex, user_id=user.id, content_type="image/webp", data=small)
    db.add(image)
    return f"/uploads/{image.id}.webp"


@router.post("/image", status_code=status.HTTP_201_CREATED)
def upload_image(file: UploadFile, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    path = save_image(db, user, file)
    db.commit()
    return {"path": path}


@router.get("/{name}")
def get_image(name: str, db: Session = Depends(get_db)) -> Response:
    """Pública porque <img> não envia o token; o nome é aleatório e impossível de adivinhar."""
    match = IMAGE_NAME.fullmatch(name)
    if match is None:
        raise not_found()
    headers = {"Cache-Control": "public, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff"}
    image = db.get(StoredImage, match[1])
    if image is not None:
        return Response(image.data, media_type=image.content_type, headers=headers)
    old_file = Path(settings.upload_dir) / name
    if old_file.is_file():
        return Response(old_file.read_bytes(), media_type=MEDIA_TYPES[match[2]], headers=headers)
    raise not_found()
