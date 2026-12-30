import uuid
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone

from app.db import get_db
from app.models.custody import CustodyEvent
from app.models.evidence import Evidence
from app.models.user import User
from app.schemas.custody import TransferRequest, RejectTransferRequest
from app.security.rbac import get_current_user, require_role
from app.services.audit import append_audit_log

router = APIRouter(prefix="/custody", tags=["Chain of Custody"])


def _ip(r: Request) -> str:
    return r.client.host if r.client else "0.0.0.0"


def _event_dict(e: CustodyEvent) -> dict:
    return {
        "id": str(e.id),
        "evidence_id": str(e.evidence_id),
        "from_custodian": str(e.from_custodian),
        "to_custodian": str(e.to_custodian),
        "transfer_reason": e.transfer_reason,
        "transfer_notes": e.transfer_notes,
        "initiated_at": e.initiated_at.isoformat(),
        "accepted_at": e.accepted_at.isoformat() if e.accepted_at else None,
        "status": e.status,
        "initiated_by": str(e.initiated_by),
        "from_custodian_user": _user_mini(e.from_custodian_user),
        "to_custodian_user": _user_mini(e.to_custodian_user),
    }


def _user_mini(u) -> dict | None:
    return {"id": str(u.id), "username": u.username, "role": u.role} if u else None


@router.get("/analysts")
async def list_active_analysts(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("officer")),
):
    result = await db.execute(
        select(User)
        .where(User.role == "analyst", User.is_active.is_(True))
        .order_by(User.username.asc())
    )
    return [_user_mini(user) for user in result.scalars().all()]


@router.get("/{evidence_id}")
async def get_custody_chain(
    evidence_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        eid = uuid.UUID(evidence_id)
    except ValueError:
        raise HTTPException(404, "Evidence not found")

    result = await db.execute(
        select(CustodyEvent)
        .where(CustodyEvent.evidence_id == eid)
        .order_by(CustodyEvent.initiated_at.asc())
    )
    events = result.scalars().all()
    for e in events:
        await db.refresh(e, ["from_custodian_user", "to_custodian_user"])
    return [_event_dict(e) for e in events]


@router.post("/transfer", status_code=201)
async def initiate_transfer(
    body: TransferRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("officer")),
):
    # Validate evidence
    try:
        eid = uuid.UUID(body.evidence_id)
    except ValueError:
        raise HTTPException(400, "Invalid evidence_id")

    ev_res = await db.execute(select(Evidence).where(Evidence.id == eid))
    ev = ev_res.scalar_one_or_none()
    if not ev:
        raise HTTPException(404, "Evidence not found")

    # Only current custodian may initiate
    if ev.current_custodian != current_user.id:
        raise HTTPException(403, "Only the current custodian may transfer this evidence")

    if ev.lifecycle_status != "active":
        raise HTTPException(409, f"Evidence is currently '{ev.lifecycle_status}' — cannot transfer")

    # Validate target analyst
    try:
        to_id = uuid.UUID(body.to_custodian)
    except ValueError:
        raise HTTPException(400, "Invalid to_custodian ID")

    analyst_res = await db.execute(select(User).where(User.id == to_id, User.role == "analyst"))
    analyst = analyst_res.scalar_one_or_none()
    if not analyst or not analyst.is_active:
        raise HTTPException(404, "Target analyst not found or inactive")

    # Create custody event
    event = CustodyEvent(
        evidence_id=ev.id,
        from_custodian=current_user.id,
        to_custodian=to_id,
        transfer_reason=body.transfer_reason,
        transfer_notes=body.transfer_notes,
        status="pending",
        initiated_by=current_user.id,
    )
    db.add(event)
    ev.lifecycle_status = "in_transfer"
    await db.flush()

    await append_audit_log(
        db, "CUSTODY_TRANSFER_INITIATED", _ip(request), "success",
        actor_id=current_user.id,
        target_resource="custody_events",
        target_id=event.id,
        metadata={"to_custodian": analyst.username, "evidence_id": str(ev.id)},
    )
    await db.refresh(event, ["from_custodian_user", "to_custodian_user"])
    return _event_dict(event)


@router.get("/transfers/incoming")
async def get_incoming(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("analyst")),
):
    result = await db.execute(
        select(CustodyEvent)
        .where(CustodyEvent.to_custodian == current_user.id, CustodyEvent.status == "pending")
        .order_by(CustodyEvent.initiated_at.desc())
    )
    events = result.scalars().all()
    for e in events:
        await db.refresh(e, ["from_custodian_user", "to_custodian_user"])
    return {"items": [_event_dict(e) for e in events], "total": len(events), "page": 1, "page_size": 20, "total_pages": 1}


@router.get("/transfers/outgoing")
async def get_outgoing(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("officer")),
):
    result = await db.execute(
        select(CustodyEvent)
        .where(CustodyEvent.from_custodian == current_user.id)
        .order_by(CustodyEvent.initiated_at.desc())
    )
    events = result.scalars().all()
    for e in events:
        await db.refresh(e, ["from_custodian_user", "to_custodian_user"])
    return {"items": [_event_dict(e) for e in events], "total": len(events), "page": 1, "page_size": 20, "total_pages": 1}


@router.put("/transfers/{event_id}/accept")
async def accept_transfer(
    event_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("analyst")),
):
    event = await _get_event_or_404(db, event_id)

    if event.to_custodian != current_user.id:
        raise HTTPException(403, "This transfer is not addressed to you")
    if event.status != "pending":
        raise HTTPException(409, f"Transfer is already '{event.status}'")

    event.status = "accepted"
    event.accepted_at = datetime.now(timezone.utc)

    # Update evidence custodian
    ev_res = await db.execute(select(Evidence).where(Evidence.id == event.evidence_id))
    ev = ev_res.scalar_one_or_none()
    if ev:
        ev.current_custodian = current_user.id
        ev.lifecycle_status = "active"

    await append_audit_log(
        db, "CUSTODY_TRANSFER_ACCEPTED", _ip(request), "success",
        actor_id=current_user.id,
        target_resource="custody_events",
        target_id=event.id,
        metadata={"evidence_id": str(event.evidence_id)},
    )
    await db.refresh(event, ["from_custodian_user", "to_custodian_user"])
    return _event_dict(event)


@router.put("/transfers/{event_id}/reject")
async def reject_transfer(
    event_id: str,
    body: RejectTransferRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("analyst")),
):
    event = await _get_event_or_404(db, event_id)

    if event.to_custodian != current_user.id:
        raise HTTPException(403, "This transfer is not addressed to you")
    if event.status != "pending":
        raise HTTPException(409, f"Transfer is already '{event.status}'")

    event.status = "rejected"
    event.accepted_at = datetime.now(timezone.utc)
    event.transfer_notes = body.reason

    # Revert evidence lifecycle
    ev_res = await db.execute(select(Evidence).where(Evidence.id == event.evidence_id))
    ev = ev_res.scalar_one_or_none()
    if ev:
        ev.lifecycle_status = "active"

    await append_audit_log(
        db, "CUSTODY_TRANSFER_REJECTED", _ip(request), "success",
        actor_id=current_user.id,
        target_resource="custody_events",
        target_id=event.id,
        metadata={"reason": body.reason},
    )
    await db.refresh(event, ["from_custodian_user", "to_custodian_user"])
    return _event_dict(event)


async def _get_event_or_404(db: AsyncSession, event_id: str) -> CustodyEvent:
    try:
        eid = uuid.UUID(event_id)
    except ValueError:
        raise HTTPException(404, "Transfer event not found")
    result = await db.execute(select(CustodyEvent).where(CustodyEvent.id == eid))
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(404, "Transfer event not found")
    return event
