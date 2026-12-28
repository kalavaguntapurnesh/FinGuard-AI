from pathlib import Path

from ml.risk_engine.threat_categories import FinancialThreatCategoriser


ROOT = Path(__file__).resolve().parents[2]


def categoriser():
    return FinancialThreatCategoriser(
        ROOT / "configs" / "financial_threat_categories.yaml"
    )


def test_single_category_mapping():
    result = categoriser().categorise(
        [{"id": "CREDENTIAL_REQUEST"}],
        [{"id": "DO_NOT_SHARE_SECRETS"}],
    )
    assert [item["id"] for item in result["observed_categories"]] == [
        "CREDENTIAL_OTP_THEFT"
    ]
    assert result["no_observed_category"] is None


def test_multiple_category_mapping_is_deterministic_and_deduplicated():
    result = categoriser().categorise(
        [
            {"id": "INSTITUTION_CLAIM"},
            {"id": "CREDENTIAL_REQUEST"},
            {"id": "CREDENTIAL_REQUEST"},
            {"id": "UPFRONT_FEE_OR_REFUND"},
        ],
        [
            {"id": "VERIFY_OFFICIAL_CHANNEL"},
            {"id": "DO_NOT_SHARE_SECRETS"},
            {"id": "DO_NOT_PAY_OR_TRANSFER"},
        ],
    )
    assert [item["id"] for item in result["observed_categories"]] == [
        "BANK_IMPERSONATION",
        "CREDENTIAL_OTP_THEFT",
        "PAYMENT_MONEY_TRANSFER",
        "REFUND_COMPENSATION",
    ]


def test_no_supported_indicator_returns_no_observed_category():
    result = categoriser().categorise(
        [{"id": "UNKNOWN_INDICATOR"}],
        [],
    )
    assert result["observed_categories"] == []
    assert result["no_observed_category"]["id"] == "NO_OBSERVED_CATEGORY"


def test_legitimate_otp_warning_does_not_create_credential_category():
    result = categoriser().categorise(
        [
            {"id": "LEGITIMATE_OTP_WARNING"},
            {"id": "CREDENTIAL_REQUEST"},
        ],
        [{"id": "DO_NOT_SHARE_SECRETS"}],
    )
    assert result["observed_categories"] == []
    assert result["no_observed_category"]["id"] == "NO_OBSERVED_CATEGORY"


def test_legitimate_transaction_notice_does_not_create_transaction_category():
    result = categoriser().categorise(
        [
            {"id": "LEGITIMATE_TRANSACTION_NOTICE"},
            {"id": "TRANSACTION_NOTICE"},
        ],
        [{"id": "CHECK_ACCOUNT_ACTIVITY"}],
    )
    assert result["observed_categories"] == []


def test_low_and_insufficient_risk_do_not_assert_categories():
    for risk_level in ("LOW_OBSERVED_RISK", "INSUFFICIENT_EVIDENCE"):
        result = categoriser().categorise(
            [{"id": "INSTITUTION_CLAIM"}],
            [],
            risk_level,
        )
        assert result["observed_categories"] == []
        assert result["no_observed_category"]["id"] == "NO_OBSERVED_CATEGORY"


def test_category_result_is_deterministic_across_indicator_order():
    left = categoriser().categorise(
        [{"id": "CREDENTIAL_REQUEST"}, {"id": "INSTITUTION_CLAIM"}],
        [],
    )
    right = categoriser().categorise(
        [{"id": "INSTITUTION_CLAIM"}, {"id": "CREDENTIAL_REQUEST"}],
        [],
    )
    assert left == right
