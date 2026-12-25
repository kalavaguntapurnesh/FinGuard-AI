"""Run fictional persistence/feedback examples and save token-free evidence."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient

from backend.app.core.config import get_settings
from backend.app.main import create_app


OUTPUT = PROJECT_ROOT / "reports" / "phase6" / "database_demonstrations.json"
CASES = [
    {
        "case_id": "fictional-account-notice",
        "message": (
            "Fictional Northstar Credit Union: review account activity in the "
            "official app. This is a made-up demonstration."
        ),
    },
    {
        "case_id": "fictional-link-warning",
        "message": (
            "Fictional Example Bank: unexpected activity notice at "
            "https://reserved.example/phase6-demo; never enter a real password."
        ),
    },
]


def main() -> None:
    settings = get_settings()
    parsed = urlparse(settings.database_url or "")
    database_name = parsed.path.lstrip("/")
    if (
        not settings.database_enabled
        or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
        or database_name.endswith("_test")
    ):
        raise SystemExit(
            "Demonstrations require the configured loopback development database, "
            "not a *_test database."
        )

    results = []
    with TestClient(create_app(settings=settings)) as client:
        readiness = client.get("/ready")
        if readiness.status_code != 200:
            raise SystemExit("Development database/API is not ready.")
        for case in CASES:
            response = client.post(
                "/api/v1/analyse", json={"message": case["message"]}
            )
            if response.status_code != 200:
                raise SystemExit(
                    f"Fictional analysis failed for case {case['case_id']}."
                )
            body = response.json()
            capability = body.pop("feedback_capability", None)
            if body["persistence_status"] != "stored" or not capability:
                raise SystemExit(
                    f"Analysis metadata was not stored for {case['case_id']}."
                )
            feedback = client.post(
                "/api/v1/feedback",
                json={
                    "analysis_id": body["analysis_id"],
                    "capability_token": capability,
                    "feedback_type": "unsure",
                    "perceived_risk": body["financial_risk"]["risk_level"],
                    "consent": True,
                },
            )
            capability = None
            if feedback.status_code != 202:
                raise SystemExit(
                    f"Structured feedback failed for case {case['case_id']}."
                )
            results.append(
                {
                    "case_id": case["case_id"],
                    "analysis_http_status": response.status_code,
                    "analysis_response": body,
                    "feedback_http_status": feedback.status_code,
                    "feedback_response": feedback.json(),
                }
            )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(
            {
                "evidence_type": (
                    "fictional PostgreSQL persistence/feedback demonstration; "
                    "not a model evaluation"
                ),
                "raw_message_saved": False,
                "feedback_capability_saved": False,
                "database_name": database_name,
                "cases": results,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    serialized_evidence = OUTPUT.read_text(encoding="utf-8")
    if any(
        case["message"] in serialized_evidence for case in CASES
    ) or any(
        private_value in serialized_evidence
        for private_value in ("capability_token", "reserved.example")
    ):
        OUTPUT.unlink()
        raise SystemExit("Demonstration evidence contains private input or a token.")
    print(f"Saved {len(results)} token-free fictional database demonstrations.")


if __name__ == "__main__":
    main()
