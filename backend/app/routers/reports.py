"""
Forensic report generation using Jinja2 + WeasyPrint.
Reports are saved to secure_storage/reports/ and streamed on download.
"""
import os
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models.report import Report
from app.models.case import Case
from app.models.evidence import Evidence
from app.models.custody import CustodyEvent
from app.models.integrity import IntegrityCheck
from app.models.user import User
from app.schemas.report import GenerateReportRequest
from app.security.rbac import get_current_user, require_role
from app.services.audit import append_audit_log
from app.services.object_storage import (
    StorageError,
    is_object_storage_reference,
    read_file,
    store_file,
)
from app.config import settings

router = APIRouter(prefix="/reports", tags=["Reports"])


def _ip(r: Request) -> str:
    return r.client.host if r.client else "0.0.0.0"


def _report_dict(r: Report) -> dict:
    return {
        "id": str(r.id),
        "report_uid": r.report_uid,
        "case_id": str(r.case_id) if r.case_id else None,
        "evidence_id": str(r.evidence_id) if r.evidence_id else None,
        "generated_by": str(r.generated_by),
        "generated_at": r.generated_at.isoformat(),
        "report_type": r.report_type,
        "metadata_json": r.metadata_json,
        "generated_by_user": {
            "id": str(r.generated_by_user.id),
            "username": r.generated_by_user.username,
            "role": r.generated_by_user.role,
        } if r.generated_by_user else None,
        "case": {
            "id": str(r.case.id),
            "case_reference": r.case.case_reference,
            "title": r.case.title,
        } if r.case else None,
    }


@router.get("")
async def list_reports(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = select(Report).order_by(Report.generated_at.desc())
    if current_user.role == "analyst":
        q = q.where(Report.generated_by == current_user.id)
    result = await db.execute(q)
    reports = result.scalars().all()
    for r in reports:
        await db.refresh(r, ["generated_by_user", "case"])
    return {
        "items": [_report_dict(r) for r in reports],
        "total": len(reports),
        "page": 1,
        "page_size": 50,
        "total_pages": 1,
    }


@router.post("", status_code=201)
async def generate_report(
    body: GenerateReportRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("analyst", "admin")),
):
    # Gather data for the report
    case_obj = None
    evidence_list = []
    custody_chain = []
    integrity_history = []

    if body.case_id:
        try:
            cid = uuid.UUID(body.case_id)
        except ValueError:
            raise HTTPException(400, "Invalid case_id")
        case_res = await db.execute(select(Case).where(Case.id == cid))
        case_obj = case_res.scalar_one_or_none()
        if not case_obj:
            raise HTTPException(404, "Case not found")

        ev_res = await db.execute(
            select(Evidence).where(Evidence.case_id == cid).order_by(Evidence.registered_at)
        )
        evidence_list = ev_res.scalars().all()
        for ev in evidence_list:
            await db.refresh(ev, ["registered_by_user", "current_custodian_user"])

    if body.evidence_id:
        try:
            eid = uuid.UUID(body.evidence_id)
        except ValueError:
            raise HTTPException(400, "Invalid evidence_id")
        ev_res = await db.execute(select(Evidence).where(Evidence.id == eid))
        single_ev = ev_res.scalar_one_or_none()
        if single_ev and single_ev not in evidence_list:
            await db.refresh(single_ev, ["registered_by_user", "current_custodian_user"])
            evidence_list = [single_ev]

        # Custody chain for single evidence
        chain_res = await db.execute(
            select(CustodyEvent)
            .where(CustodyEvent.evidence_id == eid)
            .order_by(CustodyEvent.initiated_at)
        )
        custody_chain = chain_res.scalars().all()
        for ev in custody_chain:
            await db.refresh(ev, ["from_custodian_user", "to_custodian_user"])

        # Integrity checks
        checks_res = await db.execute(
            select(IntegrityCheck)
            .where(IntegrityCheck.evidence_id == eid)
            .order_by(IntegrityCheck.performed_at)
        )
        integrity_history = checks_res.scalars().all()
        for c in integrity_history:
            await db.refresh(c, ["performed_by_user"])

    # Generate PDF
    report_uid = f"rpt-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"
    storage_dir = os.path.abspath(os.path.join(settings.SECURE_STORAGE_PATH, "reports"))
    os.makedirs(storage_dir, exist_ok=True)
    pdf_path = os.path.join(storage_dir, f"{report_uid}.pdf")

    try:
        _generate_pdf(
            report_uid=report_uid,
            report_type=body.report_type,
            generated_by=current_user.username,
            generated_at=datetime.now(timezone.utc),
            case_obj=case_obj,
            evidence_list=evidence_list,
            custody_chain=custody_chain,
            integrity_history=integrity_history,
            notes=body.notes,
            output_path=pdf_path,
        )
    except Exception as exc:
        raise HTTPException(500, f"PDF generation failed: {exc}")

    try:
        storage_reference = await store_file(
            pdf_path, f"reports/{report_uid}.pdf"
        )
    except StorageError as exc:
        if os.path.exists(pdf_path):
            os.unlink(pdf_path)
        raise HTTPException(503, "Report storage is unavailable") from exc
    if is_object_storage_reference(storage_reference):
        os.unlink(pdf_path)

    # Save report record
    new_report = Report(
        report_uid=report_uid,
        case_id=uuid.UUID(body.case_id) if body.case_id else None,
        evidence_id=uuid.UUID(body.evidence_id) if body.evidence_id else None,
        generated_by=current_user.id,
        report_type=body.report_type,
        storage_path=storage_reference,
        metadata_json={"notes": body.notes, "evidence_count": len(evidence_list)},
    )
    db.add(new_report)
    await db.flush()
    await db.refresh(new_report, ["generated_by_user", "case"])

    await append_audit_log(
        db, "REPORT_GENERATED", _ip(request), "success",
        actor_id=current_user.id,
        target_resource="reports",
        target_id=new_report.id,
        metadata={"report_uid": report_uid, "report_type": body.report_type},
    )
    return _report_dict(new_report)


@router.get("/{report_uid}/download")
async def download_report(
    report_uid: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Report).where(Report.report_uid == report_uid)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(404, "Report not found")

    if current_user.role == "analyst" and report.generated_by != current_user.id:
        raise HTTPException(403, "Access denied")

    try:
        report_bytes = await read_file(report.storage_path)
    except FileNotFoundError as exc:
        raise HTTPException(404, "Report file not found") from exc
    except StorageError as exc:
        raise HTTPException(503, "Report storage is unavailable") from exc

    return StreamingResponse(
        iter([report_bytes]),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{report_uid}.pdf"',
            "Content-Length": str(len(report_bytes)),
        },
    )


# ── PDF generation ─────────────────────────────────────────────────────────────

def _generate_pdf(
    report_uid: str,
    report_type: str,
    generated_by: str,
    generated_at: datetime,
    case_obj,
    evidence_list: list,
    custody_chain: list,
    integrity_history: list,
    notes: str | None,
    output_path: str,
) -> None:
    """Render HTML template → WeasyPrint → PDF file."""
    try:
        from weasyprint import HTML
    except ImportError:
        # WeasyPrint not available (Windows without GTK) — write placeholder PDF
        _write_placeholder_pdf(output_path, report_uid, report_type, generated_by)
        return

    html = _render_html(
        report_uid, report_type, generated_by, generated_at,
        case_obj, evidence_list, custody_chain, integrity_history, notes,
    )
    HTML(string=html).write_pdf(output_path)


def _write_placeholder_pdf(path: str, uid: str, rtype: str, generated_by: str) -> None:
    """Write a minimal valid PDF when WeasyPrint is unavailable (dev on Windows)."""
    content = (
        b"%PDF-1.4\n"
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 << /Type /Font "
        b"/Subtype /Type1 /BaseFont /Helvetica >> >> >> >>\nendobj\n"
        b"4 0 obj\n<< /Length 44 >>\nstream\nBT /F1 12 Tf 72 720 Td "
        b"(PROVENANCE Report) Tj ET\nendstream\nendobj\n"
        b"xref\n0 5\n0000000000 65535 f \n"
        b"trailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n9\n%%EOF\n"
    )
    with open(path, "wb") as f:
        f.write(content)


def _render_html(
    report_uid, report_type, generated_by, generated_at,
    case_obj, evidence_list, custody_chain, integrity_history, notes,
) -> str:
    type_label = {
        "case_summary":    "Case Summary Report",
        "forensic":        "Full Forensic Report",
        "chain_of_custody": "Chain of Custody Report",
        "examination":     "Examination Report",
    }.get(report_type, "Forensic Report")

    ev_rows = ""
    for ev in evidence_list:
        ev_rows += f"""
        <tr>
            <td>{ev.original_filename}</td>
            <td style="font-family:Courier New;font-size:8pt;word-break:break-all">{ev.sha256_hash}</td>
            <td>{ev.integrity_status.upper()}</td>
            <td>{ev.collection_date}</td>
            <td>{ev.registered_by_user.username if ev.registered_by_user else '—'}</td>
        </tr>"""

    custody_rows = ""
    for ev in custody_chain:
        from_u = ev.from_custodian_user.username if ev.from_custodian_user else "?"
        to_u   = ev.to_custodian_user.username   if ev.to_custodian_user   else "?"
        custody_rows += f"""
        <tr>
            <td>{ev.initiated_at.strftime('%Y-%m-%d %H:%M:%S')}</td>
            <td>{from_u} → {to_u}</td>
            <td>{ev.transfer_reason}</td>
            <td>{ev.status.upper()}</td>
        </tr>"""

    integrity_rows = ""
    for c in integrity_history:
        by = c.performed_by_user.username if c.performed_by_user else "?"
        color = "#22C55E" if c.result == "pass" else "#EF4444"
        integrity_rows += f"""
        <tr>
            <td>{c.performed_at.strftime('%Y-%m-%d %H:%M:%S')}</td>
            <td style="font-family:Courier New;font-size:8pt">{c.calculated_hash[:32]}...</td>
            <td style="color:{color};font-weight:bold">{c.result.upper()}</td>
            <td>{by}</td>
        </tr>"""

    case_ref = case_obj.case_reference if case_obj else "N/A"
    case_title = case_obj.title if case_obj else "N/A"
    notes_section = f"<h2>Analyst Notes</h2><p>{notes}</p>" if notes else ""

    return f"""<!DOCTYPE html>
<html><head>
<style>
  @page {{ margin: 2cm; size: A4;
    @bottom-center {{ content: "PROVENANCE — Page " counter(page) " of " counter(pages) " — CONFIDENTIAL"; font-size: 8pt; color: #666; }}
  }}
  body {{ font-family: Arial, sans-serif; font-size: 10pt; color: #1a1a2e; }}
  .header {{ background: #0B1020; color: #00D1FF; padding: 20px; margin-bottom: 20px; }}
  .header h1 {{ margin: 0; font-size: 20pt; letter-spacing: 4px; }}
  .header p {{ margin: 4px 0; color: #94A3B8; font-size: 9pt; }}
  h2 {{ color: #173B63; border-bottom: 1px solid #173B63; padding-bottom: 4px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
  th {{ background: #173B63; color: white; padding: 6px 8px; text-align: left; font-size: 9pt; }}
  td {{ border: 1px solid #ddd; padding: 5px 8px; font-size: 9pt; }}
  tr:nth-child(even) {{ background: #f8f9fa; }}
  .meta {{ display: table; width: 100%; margin-bottom: 20px; }}
  .meta-row {{ display: table-row; }}
  .meta-label {{ display: table-cell; font-weight: bold; padding: 3px 10px 3px 0; width: 180px; color: #64748B; font-size: 9pt; }}
  .meta-value {{ display: table-cell; padding: 3px 0; font-size: 9pt; }}
  .verified {{ color: #22C55E; font-weight: bold; }}
  .compromised {{ color: #EF4444; font-weight: bold; }}
  .notice {{ background: #FFF3CD; border: 1px solid #FFC107; padding: 10px; margin-top: 20px; font-size: 8pt; }}
</style>
</head><body>
<div class="header">
  <h1>PROVENANCE</h1>
  <p>Digital Evidence Provenance &amp; Custody Management System</p>
  <p>{type_label}</p>
</div>

<h2>Report Information</h2>
<div class="meta">
  <div class="meta-row"><div class="meta-label">Report UID</div><div class="meta-value" style="font-family:Courier New">{report_uid}</div></div>
  <div class="meta-row"><div class="meta-label">Report Type</div><div class="meta-value">{type_label}</div></div>
  <div class="meta-row"><div class="meta-label">Generated By</div><div class="meta-value">{generated_by}</div></div>
  <div class="meta-row"><div class="meta-label">Generated At</div><div class="meta-value">{generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}</div></div>
  <div class="meta-row"><div class="meta-label">Case Reference</div><div class="meta-value">{case_ref}</div></div>
  <div class="meta-row"><div class="meta-label">Case Title</div><div class="meta-value">{case_title}</div></div>
</div>

{f'<h2>Evidence Items ({len(evidence_list)})</h2><table><tr><th>Filename</th><th>SHA-256 Baseline Hash</th><th>Integrity</th><th>Collected</th><th>Registered By</th></tr>{ev_rows}</table>' if evidence_list else ''}

{f'<h2>Chain of Custody</h2><table><tr><th>Timestamp</th><th>Transfer</th><th>Reason</th><th>Status</th></tr>{custody_rows}</table>' if custody_chain else ''}

{f'<h2>Integrity Verification History</h2><table><tr><th>Timestamp</th><th>Computed Hash</th><th>Result</th><th>Performed By</th></tr>{integrity_rows}</table>' if integrity_history else ''}

{notes_section}

<div class="notice">
  <strong>Chain of Custody Statement:</strong> This report was generated by the PROVENANCE 
  Digital Evidence Management System. All evidence items listed have been registered with 
  cryptographic SHA-256 fingerprints at intake. This report is a system-generated record 
  and does not constitute independent legal certification. Verification of authenticity 
  should be performed by a qualified forensic examiner.
</div>
</body></html>"""
