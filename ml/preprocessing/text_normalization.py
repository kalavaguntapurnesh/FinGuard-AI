"""Deterministic text normalization and privacy redaction helpers."""

from __future__ import annotations

import re
import unicodedata

URL_PATTERN = re.compile(r"(?i)\b(?:https?://|www\.)[^\s<>]+")
EMAIL_PATTERN = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
PHONE_PATTERN = re.compile(
    r"(?<!\w)(?:\+?(\d{1,3})[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)\d{3,4}[\s.-]?\d{3,6}(?!\w)"
)
SPACE_PATTERN = re.compile(r"\s+")


def normalize_unicode(value: object) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value))
    return text.replace("\ufeff", "").replace("\x00", "")


def normalize_for_deduplication(value: object) -> str:
    text = normalize_unicode(value).casefold()
    text = URL_PATTERN.sub(" <url> ", text)
    text = EMAIL_PATTERN.sub(" <email> ", text)
    text = PHONE_PATTERN.sub(" <phone> ", text)
    text = re.sub(r"[^\w]+", " ", text)
    return SPACE_PATTERN.sub(" ", text).strip()


def normalize_text(value: object) -> str:
    text = normalize_unicode(value)
    return SPACE_PATTERN.sub(" ", text).strip()


def redact_sensitive_text(value: object) -> str:
    text = normalize_unicode(value)
    text = URL_PATTERN.sub("<URL>", text)
    text = EMAIL_PATTERN.sub("<EMAIL>", text)
    text = PHONE_PATTERN.sub("<PHONE>", text)
    return SPACE_PATTERN.sub(" ", text).strip()
