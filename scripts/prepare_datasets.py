"""Prepare privacy-preserving Phase 2C datasets and frozen historical splits."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.preprocessing.dataset_validation import validate_columns
from ml.preprocessing.deduplication import (
    find_near_duplicate_groups,
    near_duplicate_candidate_pairs,
    unified_duplicate_groups,
)
from ml.preprocessing.split_dataset import group_aware_split
from ml.preprocessing.text_normalization import (
    normalize_text,
    normalize_for_deduplication,
    redact_sensitive_text,
)
from ml.preprocessing.url_features import extract_url_features

UCI_PATH = ROOT / "data/raw/uci_sms_spam/SMSSpamCollection"
IMC_PATH = ROOT / "data/raw/smishing_imc25/final_dataset_output.csv"
PROCESSED = ROOT / "data/processed"
MANIFEST = ROOT / "data/manifests"
SYNTHETIC = ROOT / "data/synthetic"


def digest(value: object) -> str:
    normalized = normalize_for_deduplication(value)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest() if normalized else ""


def read_uci(path: Path) -> tuple[pd.DataFrame, int, int, int]:
    records: list[dict[str, object]] = []
    quarantined_conflicts = 0
    exact_duplicate_removed = 0
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        for line_number, line in enumerate(source, start=1):
            row = line.rstrip("\r\n")
            if "\t" not in row:
                continue
            label, text = row.split("\t", 1)
            normalized_label = label.strip().casefold()
            if normalized_label not in {"ham", "spam"} or not normalize_text(text):
                continue
            exact_hash = digest(text)
            record_id = f"uci-{line_number:04d}-{exact_hash[:12]}"
            url_features = extract_url_features(text)
            records.append({
                "record_id": record_id,
                "source_label": normalized_label,
                "label": 0 if normalized_label == "ham" else 1,
                "redacted_text": redact_sensitive_text(text),
                "exact_hash": exact_hash,
                **url_features,
            })

    frame = pd.DataFrame(records)
    exact_hash_to_indexes: dict[str, list[int]] = {}
    for index, row in frame.iterrows():
        exact_hash_to_indexes.setdefault(str(row["exact_hash"]), []).append(index)

    quarantine_indexes: set[int] = set()
    for indexes in exact_hash_to_indexes.values():
        if len(indexes) < 2:
            continue
        labels = {int(frame.iloc[index]["label"]) for index in indexes}
        if len(labels) > 1:
            quarantined_conflicts += len(indexes)
            quarantine_indexes.update(indexes)
        else:
            exact_duplicate_removed += len(indexes) - 1
            for index in indexes[1:]:
                quarantine_indexes.add(index)

    frame = frame.drop(index=list(quarantine_indexes)).reset_index(drop=True)
    original_count = sum(1 for _ in path.open("r", encoding="utf-8-sig", newline=""))
    return frame, original_count, quarantined_conflicts, exact_duplicate_removed


def deduplicate_imc25(
    frame: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, object], pd.DataFrame]:
    assignments, stats = unified_duplicate_groups(
        frame["redacted_text"].tolist(), threshold=92
    )
    frame = frame.copy()
    frame["duplicate_group_id"] = [assignments[index] for index in range(len(frame))]

    invalid_indexes = set(
        frame.index[
            frame["text"].fillna("").str.strip().eq("")
            | frame["scam_type"].fillna("").str.strip().eq("")
        ]
    )
    invalid_removed = len(invalid_indexes)
    valid = frame.drop(index=list(invalid_indexes)).copy()
    quarantine_indexes: set[int] = set()
    conflict_groups = 0
    for group_id, members in valid.groupby("duplicate_group_id", sort=False).groups.items():
        category_values = {
            str(valid.loc[index, "scam_type"]).strip().casefold()
            for index in members
        }
        if len(category_values) > 1:
            conflict_groups += 1
            quarantine_indexes.update(members)

    conflict_records = len(quarantine_indexes)
    conflict_group_ids = sorted(
        set(valid.loc[list(quarantine_indexes), "duplicate_group_id"])
    )
    eligible = valid.drop(index=list(quarantine_indexes))
    exact_removed = 0
    near_removed = 0
    retained_indexes: list[int] = []
    for _, members in eligible.groupby("duplicate_group_id", sort=False).groups.items():
        exact_groups: dict[str, list[int]] = {}
        for index in members:
            exact_groups.setdefault(str(eligible.loc[index, "text_normalized_hash"]), []).append(index)
        exact_removed += sum(len(indexes) - 1 for indexes in exact_groups.values())
        exact_representatives = [indexes[0] for indexes in exact_groups.values()]
        near_removed += max(0, len(exact_representatives) - 1)
        retained_indexes.append(exact_representatives[0])

    final = eligible.loc[retained_indexes].reset_index(drop=True)
    stats = {
        "invalid_or_empty_records_removed": invalid_removed,
        "conflict_groups": conflict_groups,
        "conflict_records_quarantined": conflict_records,
        "exact_duplicate_records_removed": exact_removed,
        "near_duplicate_records_removed": near_removed,
        "conflict_group_ids": conflict_group_ids,
    }
    return final, stats, frame


def find_cross_overlap(
    historical_texts: list[str],
    contemporary_texts: list[str],
    threshold: int = 92,
) -> tuple[list[int], int, int]:
    exact_historical = {normalize_for_deduplication(text) for text in historical_texts}
    exact_indexes: set[int] = set()
    near_indexes: set[int] = set()
    for offset, text in enumerate(contemporary_texts):
        if normalize_for_deduplication(text) in exact_historical:
            exact_indexes.add(offset)

    combined = list(historical_texts) + list(contemporary_texts)
    historical_count = len(historical_texts)
    normalized = [normalize_for_deduplication(text) for text in combined]
    for left, right in near_duplicate_candidate_pairs(combined):
        if left >= historical_count or right < historical_count:
            continue
        offset = right - historical_count
        if offset in exact_indexes:
            continue
        if fuzz.ratio(normalized[left], normalized[right]) >= threshold:
            near_indexes.add(offset)

    excluded = sorted(exact_indexes | near_indexes)
    return excluded, len(exact_indexes), len(near_indexes)


def duplicate_accounting_for_subset(
    frame: pd.DataFrame,
    conflict_group_ids: set[str],
) -> dict[str, int]:
    invalid_mask = (
        frame["text"].fillna("").str.strip().eq("")
        | frame["scam_type"].fillna("").str.strip().eq("")
    )
    invalid_count = int(invalid_mask.sum())
    valid = frame.loc[~invalid_mask]
    conflict_mask = valid["duplicate_group_id"].isin(conflict_group_ids)
    conflict_count = int(conflict_mask.sum())
    eligible = valid.loc[~conflict_mask]
    exact_removed = near_removed = 0
    for _, members in eligible.groupby("duplicate_group_id", sort=False):
        counts = members["text_normalized_hash"].value_counts()
        exact_removed += int((counts - 1).clip(lower=0).sum())
        near_removed += max(0, int(counts.size) - 1)
    return {
        "initial": len(frame),
        "invalid_or_empty_removed": invalid_count,
        "category_conflict_quarantined": conflict_count,
        "exact_duplicate_records_removed": exact_removed,
        "near_duplicate_records_removed": near_removed,
    }


REALISTIC_SCENARIOS = {
    "bank-impersonation": [
        ("NORTHSTAR Bank: review a new payee added to your account in the Northstar app.", ["bank impersonation"], "Open the official app and review activity directly.", "medium"),
        ("Northstar Security: confirm this sign-in from Example City within 10 minutes.", ["bank impersonation", "urgency"], "Do not reply; verify the sign-in in the official app.", "high"),
        ("We could not verify a new device on your example bank account. Reply YES now.", ["bank impersonation", "reply request"], "Never confirm a device by SMS reply.", "high"),
        ("NORTHSTAR: Your card shows an overseas charge of GBP 0.01. Check https://reserved.example/northstar.", ["card alert", "suspicious URL"], "Ignore the link and use the card issuer app.", "high"),
        ("A payee named Fictional Supplier is awaiting approval. Text APPROVE to continue.", ["payment pressure", "SMS approval"], "Do not approve by text; inspect the official app.", "high"),
        ("Northstar Fraud Desk: call 00000 000 000 to stop an unknown payment.", ["fake support", "phone request"], "Use the number printed on the card rather than an SMS number.", "high"),
        ("Your Example Bank profile is locked. Scan the QR in this message.", ["bank impersonation", "QR code"], "Do not scan unsolicited QR codes; visit the official app.", "high"),
        ("A card ending 0000 was used for GBP 499. Respond BLOCK to freeze it.", ["transaction alert", "reply request"], "Confirm activity only inside the official app.", "high"),
        ("Northstar asks you to renew mobile banking security for account FX-0001.", ["bank impersonation", "account reference"], "No bank should request renewal through an unknown link.", "medium"),
        ("Message from Example Bank: You must switch to the secure mobile wallet today.", ["bank impersonation", "urgency"], "Do not switch wallets through an unsolicited message.", "medium"),
    ],
    "credential-request": [
        ("Example Bank will never ask for your PIN. Send it here to reverse a charge.", ["PIN request", "credential theft"], "Do not send a PIN or password.", "high"),
        ("Send the six-digit code just received by SMS to verify your Example Bank account.", ["OTP request"], "Do not share an SMS verification code.", "high"),
        ("To unblock FX-0001, enter your password at http://reserved.example/login.", ["password request", "suspicious URL"], "Do not enter credentials; open the official app.", "high"),
        ("Reply with your full card number and expiry date to resolve a pending transfer.", ["card credential request"], "Do not disclose card details through SMS.", "high"),
        ("A support agent needs your security question answers. Reply before 5 PM.", ["security answers", "urgency"], "Never provide security answers over SMS.", "high"),
        ("Example Bank: confirm account password for the login attempt in progress.", ["password request"], "Bank staff should not request passwords in this way.", "high"),
        ("Forward the screen that shows your one-time passcode to continue.", ["OTP request", "screen capture"], "Do not forward verification codes or screens.", "high"),
        ("A transfer is blocked; send CVV and postcode to verify FX-0001.", ["CVV request", "address data"], "Never share CVV or postcode by reply.", "high"),
        ("Complete verification with your internet-banking username and memorable word.", ["credential request"], "Do not disclose usernames or memorable words.", "high"),
        ("Example Bank Security asks you to choose a new PIN in this chat.", ["PIN request"], "Use the official app or branch process instead.", "high"),
    ],
    "fake-suspension": [
        ("Example Bank account FX-0001 is suspended. Reactivate at https://reserved.example/reactivate.", ["account suspension", "suspicious URL"], "Use the official app without following the link.", "high"),
        ("Your mobile banking will close in 30 minutes unless you confirm.", ["fake closure", "urgency"], "Verify the account status independently.", "high"),
        ("Northstar has paused online payments after a policy breach. Restore now.", ["fake suspension", "policy threat"], "Do not act until official account status is verified.", "high"),
        ("Card 0000 is frozen due to a fake identification check. Upload ID today.", ["card suspension", "document request"], "Do not upload identity documents from an SMS link.", "high"),
        ("Access ends tonight for account FX-0001. Reply UNLOCK to continue.", ["account suspension", "reply request"], "Do not reply; open the bank app.", "high"),
        ("Example Bank: suspicious security review. Resubmit details in 15 minutes.", ["suspicious review", "time pressure"], "Pause and verify through a trusted channel.", "medium"),
        ("Your payee list was restricted. Restore it using reserved.example/restore.", ["restricted payees", "URL"], "Ignore the URL and review payees in the official app.", "high"),
        ("Northstar: failed verification limits transfers. Finish before midnight.", ["verification threat", "urgency"], "Check transfer limits through official support.", "high"),
        ("Example account is at risk of permanent closure. Click the attached file.", ["closure threat", "attachment"], "Do not open attachments; delete the message.", "high"),
        ("We paused your account because a login used Example City. Secure now.", ["login scare", "urgency"], "Confirm login activity in official account security.", "medium"),
    ],
    "fake-transaction": [
        ("Example Bank alert: payment of GBP 870 to FICT-SUPPLIER. Reply N if not yours.", ["transaction alert", "reply request"], "Check the official app and report any error there.", "medium"),
        ("Card 0000 spent GBP 240 in Example City. Text STOP to block.", ["card transaction", "reply request"], "Do not reply; block or review in the official app.", "medium"),
        ("Northstar: two transfers of GBP 0.01 failed. Authorise review with a code.", ["failed transfer", "code request"], "Do not share a code; verify the transfer independently.", "high"),
        ("A refund of GBP 300 is pending but needs a fee of GBP 10.", ["refund scam", "payment request"], "Do not pay fees for an unverified refund.", "high"),
        ("Example Bank sent a bill for FX-0001. Click https://reserved.example/bill.", ["fake bill", "URL"], "Open the official app instead of the link.", "high"),
        ("Your cash withdrawal for GBP 600 was approved. Cancel now by SMS.", ["withdrawal alert", "urgent action"], "Verify with the bank using a trusted number.", "medium"),
        ("A cheque for FICT-ACCOUNT was deposited. Confirm by scanning a QR.", ["cheque scam", "QR"], "Do not scan unsolicited QR codes.", "high"),
        ("Northstar: transfer has been declined. Renew billing data immediately.", ["declined transfer", "credential request"], "Ignore billing requests delivered by SMS.", "high"),
        ("Example Bank: payment awaiting release. Pay reserved.example/release.", ["payment release", "URL"], "Do not pay to release a bank payment.", "high"),
        ("Card purchase at Fictional Shop 0001; text YES to approve.", ["purchase approval", "SMS approval"], "Approve only after reviewing the official app.", "medium"),
    ],
    "payment-request": [
        ("Example Legal Team: transfer GBP 500 to account FX-0001 to settle today.", ["payment request", "urgency"], "Verify the requester through an independent channel.", "high"),
        ("Northstar Support: make a temporary GBP 20 payment to verify your refund.", ["fee payment", "refund"], "No legitimate refund process should require a bank transfer.", "high"),
        ("A relative in Example City needs GBP 1,000 sent through card details.", ["impersonation", "payment request"], "Call the relative using a known number.", "high"),
        ("Pay a fictitious invoice to sort code 00-00-00 account 00000000.", ["invoice scam", "bank details"], "Confirm invoice details independently.", "high"),
        ("Example Bank says fees are due before a transfer can be released.", ["advance fee", "payment pressure"], "Do not pay advance fees.", "high"),
        ("Send GBP 25 to Example Charity at reserved.example/donate.", ["payment request", "URL"], "Verify the charity before donating.", "medium"),
        ("Urgent: purchase Example Gift cards to preserve your account.", ["gift card payment", "urgency"], "Do not buy gift cards for account security.", "high"),
        ("Estate confirmation requires a GBP 100 courier payment first.", ["advance fee", "impersonation"], "Treat the request as unverified and stop.", "high"),
        ("Transfer a refundable deposit to FX-0001 to secure the service.", ["deposit request", "refund claim"], "Verify the provider independently.", "medium"),
        ("Example Collector: settle this fictitious invoice by 3 PM.", ["invoice", "deadline"], "Do not act until the invoice is independently confirmed.", "high"),
    ],
    "social-engineering": [
        ("I am your Example Bank manager. We can fix this if you act in secret now.", ["impersonation", "secrecy"], "Never make an account decision in secret.", "high"),
        ("If you ignore this, a fictitious case will be filed against FX-0001.", ["fear", "threat"], "Seek independent official advice.", "high"),
        ("Only loyal customers are exempt from the security fee. Keep this private.", ["loyalty bait", "secrecy"], "Do not follow private-payment instructions.", "high"),
        ("Help us test the new transfer system and keep the GBP 20 reward.", ["money mule bait"], "Do not receive or forward funds for strangers.", "high"),
        ("Tell nobody at the bank what is happening; criminals may be listening.", ["social engineering", "isolation"], "Speak directly with the bank through a trusted number.", "high"),
        ("A senior officer is waiting. Respond within 60 seconds.", ["authority", "urgency"], "Pause and independently verify the authority.", "high"),
        ("Your family will lose access unless you verify account FX-0001.", ["fear", "family pressure"], "Do not let fear bypass independent verification.", "high"),
        ("Act now or the fictitious fraud protection order becomes permanent.", ["threat", "urgency"], "Verify any protection order through official channels.", "high"),
        ("This offer is private and cannot be discussed with relatives.", ["secrecy", "isolation"], "Treat privacy requests as a warning.", "high"),
        ("You are personally responsible unless you transfer the fee today.", ["intimidation", "payment"], "Do not make pressured payments.", "high"),
    ],
    "suspicious-url": [
        ("Northstar reset: https://login.reserved.example.invalid/FX-0001.", ["suspicious URL", "punycode-like host"], "Do not visit it; use the official app.", "high"),
        ("Review a card alert at http://192.0.2.10/example.", ["IP-address host", "HTTP"], "Do not open IP-address links in SMS.", "high"),
        ("Example Bank asks you to visit xn--exmpl-cta.example.example.", ["punycode indicator"], "Do not visit unfamiliar encoded domains.", "high"),
        ("Secure account at reserved.example/payee/0001.", ["shortened-style URL", "reserved domain"], "Open the official app instead.", "medium"),
        ("Use https://reserved.example-login.example/verify for account FX-0001.", ["look-alike subdomain"], "Verify the domain independently.", "high"),
        ("Tap 123.456.789.000.example to avoid card suspension.", ["malformed IP-like text"], "Do not follow malformed or unexpected hosts.", "high"),
        ("Example alert: https://reserved.example/a?account=0001&code=none.", ["suspicious query URL"], "Do not submit data through the link.", "high"),
        ("Northstar: PDF invoice at https://reserved.example/FICT.pdf.", ["file link"], "Do not download unsolicited bank files.", "medium"),
        ("Account update: reserved.example@evil.example.invalid.", ["URL-like misleading text"], "Use the official app and ignore the text.", "high"),
        ("Verify now: https://reserved.example:8443/security.", ["nonstandard port", "HTTPS"], "Do not visit unexpected ports.", "medium"),
    ],
    "benign-notification": [
        ("Northstar Example Bank: your monthly statement is ready in the official app.", ["routine notification"], "Open the app directly if you want to view it.", "low"),
        ("Example Bank: a scheduled card payment completed. No action is needed.", ["routine transaction"], "No action is required.", "low"),
        ("Your direct debit was paid to Fictional Electricity. View details in-app.", ["routine payment"], "Review details only in the official app.", "low"),
        ("Northstar: a statement copy was requested at a branch. Ignore if not you.", ["branch activity"], "Use official channels to confirm branch requests.", "low"),
        ("Example card ending 0000 expires soon. Renew in person or in the app.", ["card expiry"], "Follow the card issuer's official renewal process.", "low"),
        ("A new contactless limit is available from the official Example Bank app.", ["account setting"], "No action is needed unless you choose to change it.", "low"),
        ("Northstar: a mobile cheque image was accepted. The deposit will appear later.", ["deposit notification"], "No action is needed.", "low"),
        ("Example Bank reminder: update preference settings in the app.", ["preference reminder"], "Ignore if no preference change is wanted.", "low"),
        ("Your Example savings account statement is available after 06:00.", ["scheduled statement"], "Use the official app or website.", "low"),
        ("Northstar: a planned maintenance window begins at midnight. SMS support is unaffected.", ["maintenance notice"], "No security action is required.", "low"),
    ],
    "ambiguous": [
        ("Example notice 0001: please check account activity when convenient.", ["insufficient evidence"], "Verify through the official app before acting.", "insufficient"),
        ("A message mentions FX-0001 but gives no source or request.", ["insufficient evidence"], "Do not respond; seek independent verification.", "insufficient"),
        ("Northstar: there may be an issue. We cannot identify the account from this text.", ["insufficient evidence"], "Use the official app to determine whether there is an alert.", "insufficient"),
        ("Example Bank: a payment changed but no amount or merchant is included.", ["missing transaction details"], "Do not infer fraud or legitimacy; inspect official records.", "insufficient"),
        ("Security reminder about an account that does not belong to this phone.", ["sender mismatch", "insufficient evidence"], "Do not interact; report the message if appropriate.", "insufficient"),
        ("You received a link but no explanatory context.", ["missing context", "URL"], "Do not open it without independent verification.", "insufficient"),
        ("A card is mentioned, but the message contains no bank name or action.", ["missing identity"], "No action until the source is verified.", "insufficient"),
        ("FX-0001 is referenced; please call an unknown number.", ["unknown support number"], "Use a known official number instead.", "insufficient"),
        ("This fictional account notice could be routine or urgent.", ["ambiguous purpose"], "Verify through an official channel.", "insufficient"),
        ("An update is available for Example Bank, but no reason is supplied.", ["missing context"], "Check official app notifications directly.", "insufficient"),
    ],
    "legitimate-urgent": [
        ("Northstar Fraud: a real card alert must be checked in the official app. No link is included.", ["urgent security notice", "no credential request"], "Open the app you already use and verify the alert.", "low"),
        ("Example Bank: your card was temporarily blocked after an in-app decline. Review in-app.", ["card block", "official app"], "Use the official app; never send a code.", "low"),
        ("If you did not attempt this transfer, decline it in the official Example Bank app.", ["legitimate transfer check"], "Use the app to decline or confirm.", "low"),
        ("Northstar: confirm a new payee inside the app within 30 minutes.", ["payee confirmation", "urgency"], "Confirm only if you initiated the payee.", "low"),
        ("Example Bank requested a quick security review after you signed in.", ["security review"], "Verify after opening the app yourself.", "low"),
        ("A high-value purchase requires approval in the official app. Contact the bank if unexpected.", ["purchase approval"], "Approve only after reviewing the purchase.", "low"),
        ("Northstar: a transfer token is displayed in-app. Do not share it.", ["transfer token", "no sharing"], "Never share the token; complete only in-app.", "low"),
        ("Example Bank: your card payment is held. Review it in the app today.", ["held payment"], "Inspect the transaction in the official app.", "medium"),
        ("Urgent: unusual access was detected. Reset the password using the app.", ["unusual access", "official app"], "Reset through the official app, not an SMS link.", "low"),
        ("Northstar: confirm whether you authorised a new device in the security settings.", ["device confirmation"], "Use official device-management settings.", "low"),
    ],
}


def create_synthetic_scenarios() -> tuple[pd.DataFrame, int, int]:
    SYNTHETIC.mkdir(parents=True, exist_ok=True)
    development_categories = set(list(REALISTIC_SCENARIOS)[:6])
    rows: list[dict[str, object]] = []
    category_sequence = list(REALISTIC_SCENARIOS)
    for category_index, category in enumerate(category_sequence):
        for variant, (message, indicators, protective, risk) in enumerate(REALISTIC_SCENARIOS[category]):
            family_number = 1 if variant < 5 else 2
            template_family = f"{category}-family-{family_number}"
            partition = "development" if category in development_categories else "test"
            rows.append({
                "scenario_id": f"FIN-SYN-{category_index:02d}-{variant:02d}",
                "synthetic_message": message,
                "scenario_category": category,
                "template_family": template_family,
                "synthetic_partition": partition,
                "expected_indicators": "|".join(indicators),
                "expected_protective_behaviour": protective,
                "expected_risk_behaviour": risk,
                "scenario_rationale": "Controlled fictional SMS; authored expectation pending human review.",
                "review_status": "authored_pending_human_review",
                "is_synthetic": True,
            })

    frame = pd.DataFrame(rows)
    frame.to_csv(SYNTHETIC / "financial_scenarios.csv", index=False)
    counts = frame["synthetic_partition"].value_counts().to_dict()
    return frame, int(counts.get("development", 0)), int(counts.get("test", 0))


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    MANIFEST.mkdir(parents=True, exist_ok=True)

    uci, uci_original, conflict_count, exact_removed = read_uci(UCI_PATH)
    uci_assignments, uci_stats = unified_duplicate_groups(
        uci["redacted_text"].tolist(), threshold=92
    )
    uci["duplicate_group_id"] = [
        uci_assignments[index] for index in range(len(uci))
    ]

    imc = pd.read_csv(IMC_PATH, dtype="string", keep_default_na=False)
    missing_columns = validate_columns(imc.columns, {"text", "language", "scam_type"})
    if missing_columns:
        raise ValueError(f"Unexpected IMC25 schema; missing: {missing_columns}")

    imc["text_normalized_hash"] = imc["text"].map(digest)
    imc["redacted_text"] = imc["text"].map(redact_sensitive_text)
    imc["language_source_metadata"] = imc["language"]

    english_source = imc.loc[
        imc["language"].eq("English") & imc["text"].str.strip().ne("")
    ].copy()
    english, english_accounting, annotated_english_source = deduplicate_imc25(
        english_source
    )
    english_banking_source = english.loc[english["scam_type"].eq("banking")].copy()
    banking_accounting = duplicate_accounting_for_subset(
        annotated_english_source.loc[
            annotated_english_source["scam_type"].str.strip().str.casefold().eq("banking")
        ],
        set(english_accounting["conflict_group_ids"]),
    )
    cross_excluded, exact_cross_count, near_cross_count = find_cross_overlap(
        uci["redacted_text"].tolist(),
        english["redacted_text"].tolist(),
    )
    excluded_banking_count = int(
        english.iloc[cross_excluded]["scam_type"].str.strip().str.casefold().eq("banking").sum()
    )
    excluded_contemporary_indexes = set(cross_excluded)
    english = english.drop(index=list(excluded_contemporary_indexes)).reset_index(drop=True)
    english_banking = english.loc[
        english["scam_type"].eq("banking")
    ].copy()
    assignments = group_aware_split(
        uci["record_id"].tolist(),
        uci["label"].tolist(),
        uci["duplicate_group_id"].tolist(),
        seed=42,
    )
    uci["split"] = uci["record_id"].map(assignments)
    uci.to_csv(PROCESSED / "uci_sms_spam_processed.csv", index=False)
    for split_name in ("train", "validation", "test"):
        uci.loc[uci["split"].eq(split_name), [
            "record_id", "source_label", "label", "redacted_text",
            "duplicate_group_id", "url_count", "url_total_length",
            "https_url_count", "ip_host_indicator", "punycode_indicator",
            "subdomain_count", "unusual_host_indicator",
        ]].to_csv(PROCESSED / f"uci_sms_spam_{split_name}.csv", index=False)

    english_export = english[[
        "text_normalized_hash", "redacted_text", "language_source_metadata",
        "scam_type", "duplicate_group_id",
    ]]
    english_banking_export = english_banking[[
        "text_normalized_hash", "redacted_text", "language_source_metadata",
        "scam_type", "duplicate_group_id",
    ]]
    english_export.to_csv(PROCESSED / "imc25_english_external.csv", index=False)
    english_banking_export.to_csv(PROCESSED / "imc25_english_banking_external.csv", index=False)

    synthetic, development_count, test_count = create_synthetic_scenarios()
    synthetic_cross_excluded, synthetic_exact_count, synthetic_near_count = find_cross_overlap(
        synthetic.loc[synthetic["synthetic_partition"].eq("development"), "synthetic_message"].tolist(),
        synthetic.loc[synthetic["synthetic_partition"].eq("test"), "synthetic_message"].tolist(),
    )

    split_names = ("train", "validation", "test")
    test_path = PROCESSED / "uci_sms_spam_test.csv"
    test_bytes = test_path.read_bytes()
    previous_manifest = MANIFEST / "uci_sms_split_manifest.json"
    history_path = MANIFEST / "uci_sms_phase2b_test_history.json"
    history = json.loads(history_path.read_text(encoding="utf-8"))
    previous_checksum = history["sha256"]
    previous_md5 = history["cache_md5"]
    previous_distribution = {
        **history["class_distribution"],
        "total": history["records"],
    }

    split_manifest = {
        "dataset": "uci_sms_spam_collection",
        "dataset_version": "uci-2026-12-24-phase2c",
        "seed": 42,
        "proportions": {"train": 0.70, "validation": 0.15, "test": 0.15},
        "previous_frozen_test_sha256": previous_checksum,
        "previous_frozen_test_md5": previous_md5,
        "previous_frozen_test_distribution": previous_distribution,
        "frozen_test_sha256": hashlib.sha256(test_bytes).hexdigest(),
        "processing_config": {
            "unicode": "NFKC",
            "duplicate_grouping": "unified exact/near union-find connected components",
            "near_duplicate_candidates": "prefix20+length, suffix20+length, character-4-gram, length difference",
            "near_duplicate_threshold": 92,
            "privacy": "URL, email and phone placeholders; structural URL features only",
        },
        "record_split_assignments": assignments,
        "duplicate_group_assignments": dict(zip(uci["record_id"], uci["duplicate_group_id"])),
    }
    previous_manifest.write_text(json.dumps(split_manifest, indent=2, sort_keys=True), encoding="utf-8")

    report = {
        "uci_original_count": uci_original,
        "uci_exact_conflict_quarantined": conflict_count,
        "uci_exact_duplicate_records_removed": exact_removed,
        "uci_valid_count": len(uci),
        "uci_duplicate_components": uci_stats["duplicate_components"],
        "uci_near_duplicate_groups": uci_stats["near_duplicate_groups"],
        "uci_class_distribution": uci["source_label"].value_counts().to_dict(),
        "imc_original_count": len(imc),
        "imc_english_source_count": len(english_source),
        "imc_english_accounting": {
            "initial_english_records": len(english_source),
            "invalid_or_empty_records_removed": english_accounting[
                "invalid_or_empty_records_removed"
            ],
            "exact_duplicate_records_removed": english_accounting[
                "exact_duplicate_records_removed"
            ],
            "near_duplicate_records_removed": english_accounting[
                "near_duplicate_records_removed"
            ],
            "category_conflict_records_quarantined": english_accounting[
                "conflict_records_quarantined"
            ],
            "category_conflict_groups": english_accounting["conflict_groups"],
            "cross_dataset_overlap_exclusions": exact_cross_count + near_cross_count,
            "other_eligibility_exclusions": 0,
            "final_english_records": len(english),
        },
        "imc_english_final_count": len(english),
        "imc_english_banking_source_count": banking_accounting["initial"],
        "imc_english_banking_accounting": {
            "initial_english_banking_records": banking_accounting["initial"],
            "invalid_or_empty_records_removed": banking_accounting[
                "invalid_or_empty_removed"
            ],
            "exact_duplicate_records_removed": banking_accounting[
                "exact_duplicate_records_removed"
            ],
            "near_duplicate_records_removed": banking_accounting[
                "near_duplicate_records_removed"
            ],
            "category_conflict_records_quarantined": banking_accounting[
                "category_conflict_quarantined"
            ],
            "cross_dataset_overlap_exclusions": excluded_banking_count,
            "other_eligibility_exclusions": 0,
            "final_english_banking_records": len(english_banking),
            "subset_of_final_english": set(english_banking["duplicate_group_id"]).issubset(
                set(english["duplicate_group_id"])
            ),
        },
        "imc_english_banking_final_count": len(english_banking),
        "cross_exact_overlap_records": exact_cross_count,
        "cross_near_overlap_records": near_cross_count,
        "cross_total_records_excluded": exact_cross_count + near_cross_count,
        "split_sizes": uci["split"].value_counts().to_dict(),
        "split_class_distribution": {
            split: uci.loc[uci["split"].eq(split), "source_label"].value_counts().to_dict()
            for split in split_names
        },
        "synthetic_total": len(synthetic),
        "synthetic_development": development_count,
        "synthetic_test": test_count,
        "synthetic_exact_overlap_records": synthetic_exact_count,
        "synthetic_near_overlap_records": synthetic_near_count,
        "synthetic_overlap_records_excluded": len(synthetic_cross_excluded),
    }
    (MANIFEST / "phase2c_processing_summary.json").write_text(
        json.dumps(report, indent=2, sort_keys=True), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
