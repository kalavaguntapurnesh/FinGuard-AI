"""Privacy-safe structural URL features; this module never accesses a URL."""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit

URL_PATTERN = re.compile(
    r"(?i)\b(?:https?://|www\.)[^\s<>{}]+|"
    r"(?<![\w@])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}"
    r"(?::\d+)?(?:/[^\s<>{}]*)?"
)
TRAILING_PUNCTUATION = ".,!?;:)]}'\""


def _host_features(value: str) -> dict[str, int]:
    candidate = value.rstrip(TRAILING_PUNCTUATION)
    if not re.match(r"(?i)^https?://", candidate):
        candidate = f"http://{candidate}"

    try:
        parsed = urlsplit(candidate)
        host = (parsed.hostname or "").casefold()
        port = parsed.port
    except ValueError:
        return {
            "ip_host_indicator": 0,
            "punycode_indicator": 0,
            "subdomain_count": 0,
            "unusual_host_indicator": 0,
            "userinfo_indicator": 0,
            "nonstandard_port_indicator": 0,
            "malformed_url_indicator": 1,
        }

    ip_host = 0
    if host:
        try:
            ipaddress.ip_address(host)
            ip_host = 1
        except ValueError:
            pass

    labels = [part for part in host.rstrip(".").split(".") if part]
    scheme = parsed.scheme.casefold()
    standard_port = 443 if scheme == "https" else 80
    return {
        "ip_host_indicator": ip_host,
        "punycode_indicator": int("xn--" in host),
        "subdomain_count": max(0, len(labels) - 2),
        "unusual_host_indicator": int(bool(re.search(r"[^a-z0-9.-]", host))),
        "userinfo_indicator": int(parsed.username is not None or parsed.password is not None),
        "nonstandard_port_indicator": int(port is not None and port != standard_port),
        "malformed_url_indicator": int(not bool(host)),
    }


def extract_url_features(value: object) -> dict[str, int]:
    """Return URL shape counts only; never retain, resolve, or request URLs."""
    text = "" if value is None else str(value)
    matches = [match.rstrip(TRAILING_PUNCTUATION) for match in URL_PATTERN.findall(text)]
    matches = [match for match in matches if match]
    hosts = [_host_features(match) for match in matches]
    https_count = sum(bool(re.match(r"(?i)^https://", match)) for match in matches)

    return {
        "url_present": int(bool(matches)),
        "url_count": len(matches),
        "url_total_length": sum(len(match) for match in matches),
        "url_max_length": max((len(match) for match in matches), default=0),
        "https_url_count": https_count,
        "https_scheme_indicator": int(https_count > 0),
        "ip_host_indicator": int(any(host["ip_host_indicator"] for host in hosts)),
        "punycode_indicator": int(any(host["punycode_indicator"] for host in hosts)),
        "subdomain_count": max((host["subdomain_count"] for host in hosts), default=0),
        "unusual_host_indicator": int(
            any(host["unusual_host_indicator"] for host in hosts)
        ),
        "userinfo_indicator": int(any(host["userinfo_indicator"] for host in hosts)),
        "nonstandard_port_indicator": int(
            any(host["nonstandard_port_indicator"] for host in hosts)
        ),
        "malformed_url_indicator": int(
            any(host["malformed_url_indicator"] for host in hosts)
        ),
    }
