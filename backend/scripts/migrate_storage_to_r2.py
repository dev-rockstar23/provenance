"""Copy existing local evidence and reports to R2 and update database references."""
import asyncio

from sqlalchemy import select

from app.config import settings
from app.db import AsyncSessionLocal
from app.models.evidence import Evidence
from app.models.report import Report
from app.services.object_storage import is_r2_reference, store_file


async def migrate_storage() -> tuple[int, int]:
    if settings.STORAGE_BACKEND != "r2":
        raise RuntimeError("Set STORAGE_BACKEND=r2 before running this migration")

    evidence_migrated = 0
    reports_migrated = 0
    async with AsyncSessionLocal() as session:
        evidence_rows = (await session.scalars(select(Evidence))).all()
        report_rows = (await session.scalars(select(Report))).all()

        for evidence in evidence_rows:
            if is_r2_reference(evidence.storage_path):
                continue
            evidence.storage_path = await store_file(
                evidence.storage_path, f"evidence/{evidence.evidence_uid}"
            )
            evidence_migrated += 1

        for report in report_rows:
            if is_r2_reference(report.storage_path):
                continue
            report.storage_path = await store_file(
                report.storage_path, f"reports/{report.report_uid}.pdf"
            )
            reports_migrated += 1

        await session.commit()

    return evidence_migrated, reports_migrated


if __name__ == "__main__":
    evidence_count, report_count = asyncio.run(migrate_storage())
    print(
        f"Updated {evidence_count} evidence file(s) and "
        f"{report_count} report file(s); original local files were retained."
    )
