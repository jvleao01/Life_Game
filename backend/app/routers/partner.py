from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import clock
from app.db import get_db
from app.models import CoupleInvite, User
from app.schemas import InviteIn, InviteOut, PartnerBrief, PartnerOut
from app.security import get_current_user
from app.services import couple as couples

router = APIRouter(prefix="/partner", tags=["partner"])


def _state(db: Session, user: User) -> PartnerOut:
    couple = couples.active_couple(db, user)
    partner = db.get(User, couples.partner_id(couple, user)) if couple else None
    incoming = db.scalars(
        select(CoupleInvite)
        .where(CoupleInvite.to_user_id == user.id, CoupleInvite.status == "pending")
        .order_by(CoupleInvite.id)
    ).all()
    outgoing = db.scalar(
        select(CoupleInvite).where(CoupleInvite.from_user_id == user.id, CoupleInvite.status == "pending")
    )
    return PartnerOut(
        partner=PartnerBrief.model_validate(partner) if partner else None,
        attribute_id=couple.attribute_id if couple else None,
        incoming=[InviteOut.build(i) for i in incoming],
        outgoing=InviteOut.build(outgoing) if outgoing else None,
    )


@router.get("", response_model=PartnerOut)
def get_partner(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> PartnerOut:
    return _state(db, user)


@router.post("/invite", response_model=InviteOut, status_code=status.HTTP_201_CREATED)
def send_invite(body: InviteIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> InviteOut:
    return InviteOut.build(couples.send_invite(db, user, body.username))


@router.post("/invites/{invite_id}/accept", response_model=PartnerOut)
def accept(invite_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> PartnerOut:
    couples.accept_invite(db, user, invite_id, clock.today_for(user))
    return _state(db, user)


@router.post("/invites/{invite_id}/decline", status_code=status.HTTP_204_NO_CONTENT)
def decline(invite_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    couples.decline_invite(db, user, invite_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/invites/{invite_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
def cancel(invite_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    couples.cancel_invite(db, user, invite_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def end(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    couples.end_couple(db, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
