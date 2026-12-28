"""Print aggregate usage numbers from the database (Markdown or CSV).

Only aggregates: active students (hashed ids), lessons, chunks, questions,
citations, abstention rate, latency, estimated cost. Never personal data.

Usage:
  python scripts/usage_report.py --from 2026-12-01 --to 2026-12-28
  python scripts/usage_report.py --format csv --database-url sqlite:///demo.db
"""

import argparse
import asyncio
import csv
import io
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


async def main_async(args) -> dict:
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from sqlalchemy.orm import sessionmaker

    if args.database_url:
        dsn = args.database_url
    else:
        from src.Helpers.config import get_settings

        s = get_settings()
        dsn = (
            f"postgresql+asyncpg://{s.POSTGRES_USERNAME}:{s.POSTGRES_PASSWORD}"
            f"@{s.POSTGRES_HOST}:{s.POSTGRES_PORT}/{s.POSTGRES_MAIN_DATABASE}"
        )
    engine = create_async_engine(dsn)
    session_local = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    from src.Models.services.usage_metrics_service import usage_aggregates

    start = (
        datetime.fromisoformat(args.from_date).replace(tzinfo=timezone.utc)
        if args.from_date
        else None
    )
    end = (
        datetime.fromisoformat(args.to_date).replace(tzinfo=timezone.utc) if args.to_date else None
    )
    async with session_local() as session:
        return await usage_aggregates(session, start=start, end=end)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--from", dest="from_date", default=None)
    parser.add_argument("--to", dest="to_date", default=None)
    parser.add_argument("--format", choices=["markdown", "csv"], default="markdown")
    parser.add_argument(
        "--database-url", default=None, help="SQLAlchemy async URL (default: app settings Postgres)"
    )
    args = parser.parse_args()
    data = asyncio.run(main_async(args))
    if args.format == "csv":
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(["metric", "value"])
        writer.writerows(data.items())
        print(out.getvalue(), end="")
    else:
        print("| Metric | Value |")
        print("|---|---|")
        for key, value in data.items():
            print(f"| {key} | {value} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
