import socket
import urllib.request

from ml.preprocessing.url_features import extract_url_features


def test_static_url_features_do_not_make_network_requests(monkeypatch):
    def fail_network(*args, **kwargs):
        raise AssertionError("URL analysis attempted a network operation.")

    monkeypatch.setattr(socket, "getaddrinfo", fail_network)
    monkeypatch.setattr(socket, "create_connection", fail_network)
    monkeypatch.setattr(urllib.request, "urlopen", fail_network)

    features = extract_url_features(
        "Review https://203.0.113.9/a and http://xn--bcher-kva.example/a."
    )

    assert features["url_count"] == 2
    assert features["https_url_count"] == 1
    assert features["ip_host_indicator"] == 1
    assert features["punycode_indicator"] == 1
    assert all(isinstance(value, int) for value in features.values())
    assert not any(isinstance(value, str) for value in features.values())


def test_structural_url_flags_cover_subdomains_userinfo_ports_and_malformed_urls():
    features = extract_url_features(
        "https://user@a.b.c.d.example:8443/path and https://[::1"
    )

    assert features["url_count"] == 2
    assert features["subdomain_count"] >= 3
    assert features["userinfo_indicator"] == 1
    assert features["nonstandard_port_indicator"] == 1
    assert features["malformed_url_indicator"] == 1


def test_no_url_returns_zeroed_structural_features():
    features = extract_url_features("A plain bank notification without a link.")

    assert features["url_present"] == 0
    assert features["url_count"] == 0
    assert features["url_total_length"] == 0
    assert features["ip_host_indicator"] == 0


def test_reserved_bare_example_domain_is_detected_without_retaining_it():
    features = extract_url_features("Visit reserved.example/restore for details.")

    assert features["url_present"] == 1
    assert features["url_count"] == 1
    assert all(isinstance(value, int) for value in features.values())
