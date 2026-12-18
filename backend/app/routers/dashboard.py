from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import clock
from app.db import get_db
from app.game.leveling import overall_level
from app.models import User
from app.routers.common import attribute_out_list
from app.schemas import DashboardOut, UserOut
from app.security import get_current_user
from app.services import progress

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardOut)
def get_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> DashboardOut:
    today = clock.today_for(user)
    progress.apply_decay(db, user, today)
    attrs = attribute_out_list(db, user, progress.active_attributes(db, user))
    return DashboardOut(
        user=UserOut.model_validate(user),
        overall_level=overall_level([a.level for a in attrs]),
        total_xp=sum(a.xp_total for a in attrs),
        streak=progress.streak_for(db, user, today),
        attributes=attrs,
    )
