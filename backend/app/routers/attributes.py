from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import clock
from app.db import get_db
from app.models import Attribute, User
from app.routers.common import owned_attribute
from app.schemas import AttributeIn, AttributeOut, AttributePatch
from app.security import get_current_user

router = APIRouter(prefix="/attributes", tags=["attributes"])


@router.get("", response_model=list[AttributeOut])
def list_attributes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    attrs = db.scalars(
        select(Attribute).where(Attribute.user_id == user.id, Attribute.archived.is_(False)).order_by(Attribute.id)
    ).all()
    return [AttributeOut.build(a) for a in attrs]


@router.post("", response_model=AttributeOut, status_code=status.HTTP_201_CREATED)
def create_attribute(body: AttributeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    attr = Attribute(user_id=user.id, last_activity_date=clock.today_for(user), is_default=False, **body.model_dump())
    db.add(attr)
    db.commit()
    return AttributeOut.build(attr)


@router.patch("/{attribute_id}", response_model=AttributeOut)
def patch_attribute(
    attribute_id: int,
    body: AttributePatch,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    attr = owned_attribute(db, user, attribute_id)
    changes = body.model_dump(exclude_unset=True)
    if changes.get("archived") and attr.is_default:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Atributos padrão não podem ser arquivados")
    for field, value in changes.items():
        if value is None and field != "image_path":
            continue
        setattr(attr, field, value)
    db.commit()
    return AttributeOut.build(attr)
