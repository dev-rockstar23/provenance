"""Copy existing local evidence and reports to Supabase Storage."""
import asyncio

from sqlalchemy import select

from app.config import settings
from app.db import AsyncSessionLocal
from app.models.evidence import Evidence
from app.models.report import Report
from app.services.object_storage import (
    is_r2_reference,
    is_supabase_reference,
    store_file,
)


async def migrate_storage() -> tuple[int, int]:
    if settings.STORAGE_BACKEND != "supabase":
        raise RuntimeError("Set STORAGE_BACKEND=supabase before running this migration")

    evidence_migrated = 0
    reports_migrated = 0
    async with AsyncSessionLocal() as session:
        evidence_rows = (await session.scalars(select(Evidence))).all()
        report_rows = (await session.scalars(select(Report))).all()

        if any(is_r2_reference(item.storage_path) for item in evidence_rows + report_rows):
            raise RuntimeError(
                "R2 references must be downloaded before migrating to Supabase Storage"
            )

        for evidence in evidence_rows:
            if is_supabase_reference(evidence.storage_path):
                continue
            evidence.storage_path = await store_file(
                evidence.storage_path, f"evidence/{evidence.evidence_uid}"
            )
            evidence_migrated += 1

        for report in report_rows:
            if is_supabase_reference(report.storage_path):
                continue
            report.storage_path = await store_file(
                report.storage_path, f"reports/{report.report_uid}.pdf"
            )
            reports_migrated += 1

        await session.commit()

    return evidence_migrated, reports_migrated


if __name__ == "__main__":
    evidence_count, reports_count = asyncio.run(migrate_storage())
    print(
        f"Updated {evidence_count} evidence file(s) and "
        f"{reports_count} report file(s); original local files were retained."
    )
