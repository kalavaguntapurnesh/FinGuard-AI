"""Dry-run-first retention command; deletion requires an explicit opt-in."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core.config import get_settings
from backend.app.core.database import DatabaseRuntime
from backend.app.services.retention_service import cleanup_expired_records


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Delete records beyond the configured retention period.",
    )
    args = parser.parse_args()
    settings = get_settings()
    if not settings.database_enabled or not settings.database_url:
        raise SystemExit("Database persistence must be enabled for retention checks.")
    parsed = urlparse(settings.database_url)
    if parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise SystemExit("Retention operations are restricted to loopback databases.")
    if args.apply and not settings.allow_retention_deletion:
        raise SystemExit(
            "Deletion requires --apply and ALLOW_RETENTION_DELETION=true."
        )

    cutoff = datetime.now(timezone.utc) - timedelta(
        days=settings.data_retention_days
    )
    runtime = DatabaseRuntime(settings)
    try:
        with runtime.session_factory.begin() as session:
            counts = cleanup_expired_records(
                session, cutoff=cutoff, apply=args.apply
            )
    finally:
        runtime.dispose()
    print(
        json.dumps(
            {
                "mode": "apply" if args.apply else "dry_run",
                "retention_days": settings.data_retention_days,
                "cutoff_utc": cutoff.isoformat(),
                "counts": counts,
                "database_host": parsed.hostname,
                "database_name": parsed.path.lstrip("/"),
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
