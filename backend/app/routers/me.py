from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy.orm import Session

from app.routers.uploads import save_image
from app.db import get_db
from app.models import User
from app.schemas import UserOut, UserPatch
from app.security import get_current_user

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)) -> User:
    return user


@router.post("/avatar", response_model=UserOut)
async def upload_avatar(
    file: UploadFile, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> User:
    user.avatar_path = await save_image(file)
    db.commit()
    return user


@router.patch("", response_model=UserOut)
def patch_me(body: UserPatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
    for field, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(user, field, value)
    db.commit()
    return user
