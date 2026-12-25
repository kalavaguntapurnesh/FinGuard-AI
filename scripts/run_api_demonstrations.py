"""Execute fictional local API examples and save response-only evidence."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import create_app


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "backend" / "examples" / "api_demonstration_cases.json"
OUTPUT = ROOT / "reports" / "phase5" / "api_demonstrations.json"


def main() -> None:
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    results = []
    with TestClient(create_app()) as client:
        for case in cases:
            response = client.post(
                "/api/v1/analyse", json={"message": case["message"]}
            )
            results.append(
                {
                    "case_id": case["id"],
                    "http_status": response.status_code,
                    "response": response.json(),
                }
            )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(
            {
                "evidence_type": "functional demonstration; not an evaluation",
                "request_text_saved": False,
                "cases": results,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    if any(result["http_status"] != 200 for result in results):
        raise SystemExit("One or more fictional API demonstrations failed.")
    print(f"Saved {len(results)} response-only demonstration results.")


if __name__ == "__main__":
    main()
