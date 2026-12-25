"""Run three fictional, offline examples through the Phase 4 service."""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.inference.predictor import SmsSpamPredictor
from ml.risk_engine.analysis_service import AnalysisService

EXAMPLES = [
    {
        "example_id": "fictional-link-and-code-request",
        "message": (
            "Fictional Meridian Bank: your account will be locked today. "
            "Verify at https://account-check.example/review and reply with "
            "your sample one-time code."
        ),
    },
    {
        "example_id": "fictional-transaction-notice",
        "message": (
            "Fictional Meridian Bank: a purchase was declined. Review activity "
            "in the official app you opened yourself."
        ),
    },
    {
        "example_id": "fictional-secret-payment-pressure",
        "message": (
            "Fictional Meridian Bank: transfer the sample funds to our protection "
            "account now and keep this request secret."
        ),
    },
    {
        "example_id": "legitimate-looking-transaction-notification",
        "message": (
            "Fictional Meridian Bank: a purchase of GBP 12.34 was approved. "
            "Review it in the official app; do not reply to this message."
        ),
    },
    {
        "example_id": "legitimate-otp-warning",
        "message": (
            "Fictional Meridian Bank: we sent a one-time code for a sign-in you "
            "started. Never share this code. If you did not start it, use the official app."
        ),
    },
    {
        "example_id": "ambiguous-short-message",
        "message": "Example Bank: account alert.",
    },
    {
        "example_id": "malformed-url-input",
        "message": (
            "Fictional Meridian Bank: review account status at https://[::1"
        ),
    },
]


def main() -> None:
    predictor = SmsSpamPredictor.load()
    service = AnalysisService(predictor, ROOT)
    output = []
    for example in EXAMPLES:
        output.append(
            {
                "example_id": example["example_id"],
                "message": example["message"],
                "analysis": service.analyse(example["message"]),
            }
        )
    target = ROOT / "reports" / "phase4" / "phase4_demo_examples.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(output, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"Wrote fictional demonstration output: {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
