import uuid
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models.case import Case, EvidenceFolder
from app.models.evidence import Evidence
from app.models.user import User
from app.schemas.case import CreateCaseRequest, UpdateCaseStatusRequest, CreateFolderRequest
from app.security.rbac import require_role, get_current_user
from app.services.audit import append_audit_log

router = APIRouter(prefix="/cases", tags=["Cases"])


def _ip(request: Request) -> str:
    return request.client.host if request.client else "0.0.0.0"


def _case_dict(c: Case, evidence_count: int = 0) -> dict:
    return {
        "id": str(c.id),
        "case_reference": c.case_reference,
        "title": c.title,
        "description": c.description,
        "category": c.category,
        "status": c.status,
        "created_by": str(c.created_by),
        "created_at": c.created_at.isoformat(),
        "updated_at": c.updated_at.isoformat(),
        "evidence_count": evidence_count,
        "created_by_user": {
            "id": str(c.created_by_user.id),
            "username": c.created_by_user.username,
            "role": c.created_by_user.role,
        } if c.created_by_user else None,
    }


@router.get("")
async def list_cases(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = select(Case)
    if current_user.role == "officer":
        q = q.where(Case.created_by == current_user.id)
    q = q.order_by(Case.created_at.desc())
    result = await db.execute(q)
    cases = result.scalars().all()

    output = []
    for c in cases:
        count_res = await db.execute(
            select(func.count(Evidence.id)).where(Evidence.case_id == c.id)
        )
        count = count_res.scalar_one()
        await db.refresh(c, ["created_by_user"])
        output.append(_case_dict(c, count))

    return {"items": output, "total": len(output), "page": 1, "page_size": 100, "total_pages": 1}


@router.post("", status_code=201)
async def create_case(
    body: CreateCaseRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("officer")),
):
    existing = await db.execute(
        select(Case).where(Case.case_reference == body.case_reference)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(409, "Case reference already exists")

    new_case = Case(
        case_reference=body.case_reference,
        title=body.title,
        description=body.description,
        category=body.category,
        created_by=current_user.id,
    )
    db.add(new_case)
    await db.flush()
    await db.refresh(new_case, ["created_by_user", "created_at", "updated_at"])

    await append_audit_log(
        db, "CASE_CREATED", _ip(request), "success",
        actor_id=current_user.id,
        target_resource="cases",
        target_id=new_case.id,
        metadata={"case_reference": new_case.case_reference},
    )
    return _case_dict(new_case)


@router.get("/{case_id}")
async def get_case(
    case_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    case = await _get_or_404(db, case_id)
    count_res = await db.execute(
        select(func.count(Evidence.id)).where(Evidence.case_id == case.id)
    )
    await db.refresh(case, ["created_by_user"])
    return _case_dict(case, count_res.scalar_one())


@router.patch("/{case_id}/status")
async def update_case_status(
    case_id: str,
    body: UpdateCaseStatusRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    case = await _get_or_404(db, case_id)
    if current_user.role == "officer" and case.created_by != current_user.id:
        raise HTTPException(403, "You can only update your own cases")
    case.status = body.status
    await append_audit_log(
        db, "CASE_STATUS_UPDATED", _ip(request), "success",
        actor_id=current_user.id, target_id=case.id,
        metadata={"new_status": body.status},
    )
    return _case_dict(case)


@router.get("/{case_id}/folders")
async def list_folders(
    case_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    case = await _get_or_404(db, case_id)
    result = await db.execute(
        select(EvidenceFolder).where(EvidenceFolder.case_id == case.id)
    )
    folders = result.scalars().all()
    return [
        {
            "id": str(f.id),
            "case_id": str(f.case_id),
            "folder_name": f.folder_name,
            "created_by": str(f.created_by),
            "created_at": f.created_at.isoformat(),
        }
        for f in folders
    ]


@router.post("/{case_id}/folders", status_code=201)
async def create_folder(
    case_id: str,
    body: CreateFolderRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("officer")),
):
    case = await _get_or_404(db, case_id)
    folder = EvidenceFolder(
        case_id=case.id,
        folder_name=body.folder_name,
        created_by=current_user.id,
    )
    db.add(folder)
    await db.flush()
    await db.refresh(folder)
    await append_audit_log(
        db, "FOLDER_CREATED", _ip(request), "success",
        actor_id=current_user.id,
        target_resource="evidence_folders",
        target_id=folder.id,
        metadata={"folder_name": folder.folder_name, "case_id": str(case.id)},
    )
    return {
        "id": str(folder.id),
        "case_id": str(folder.case_id),
        "folder_name": folder.folder_name,
        "created_by": str(folder.created_by),
        "created_at": folder.created_at.isoformat(),
    }


async def _get_or_404(db: AsyncSession, case_id: str) -> Case:
    try:
        cid = uuid.UUID(case_id)
    except ValueError:
        raise HTTPException(404, "Case not found")
    result = await db.execute(select(Case).where(Case.id == cid))
    c = result.scalar_one_or_none()
    if not c:
        raise HTTPException(404, "Case not found")
    return c
