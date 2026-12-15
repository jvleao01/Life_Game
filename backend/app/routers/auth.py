import hmac

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import clock
from app.config import settings
from app.db import get_db
from app.models import User
from app.schemas import LoginIn, RegisterIn, TokenOut
from app.ratelimit import invite_limiter, login_limiter
from app.security import create_access_token, hash_password, verify_password
from app.services.seed import create_default_attributes

router = APIRouter(prefix="/auth", tags=["auth"])


def _find_user(db: Session, username: str) -> User | None:
    # Sem diferenciar maiúsculas: o PostgreSQL diferencia e o teclado do celular costuma pôr a primeira.
    return db.scalar(select(User).where(func.lower(User.username) == username.lower()))


@router.get("/config")
def auth_config() -> dict:
    return {"invite_required": bool(settings.invite_code)}


def _check_invite(code: str) -> None:
    if not settings.invite_code:
        return
    invite_limiter.attempt("convite")
    if not hmac.compare_digest(code.strip().encode("utf-8"), settings.invite_code.encode("utf-8")):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Código de convite inválido")
    invite_limiter.reset("convite")


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, db: Session = Depends(get_db)) -> TokenOut:
    _check_invite(body.invite_code)
    username = body.username.strip()
    if _find_user(db, username):
        raise HTTPException(status.HTTP_409_CONFLICT, "Usuário já existe")
    user = User(
        username=username,
        password_hash=hash_password(body.password),
        display_name=body.display_name.strip(),
        timezone=settings.default_timezone,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:  # dois cadastros iguais ao mesmo tempo
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Usuário já existe")
    today = clock.today_for(user)
    user.last_decay_date = today
    create_default_attributes(db, user, today)
    db.commit()
    return TokenOut(access_token=create_access_token(user.id))


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)) -> TokenOut:
    key = body.username.strip().lower()
    login_limiter.attempt(key)
    user = _find_user(db, key)
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Usuário ou senha inválidos")
    login_limiter.reset(key)
    return TokenOut(access_token=create_access_token(user.id))
