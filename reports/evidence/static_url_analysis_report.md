# Static URL Analysis Report

The URL extractor uses offline Python parsing and IP-address validation. It reports URL presence/count/length, HTTPS presence, IP hosts, punycode, subdomain depth, unusual host characters, user-information components, non-standard ports and malformed URL indicators.

The implementation does not resolve DNS, make HTTP requests, follow redirects, visit sites or query external reputation services. Bare and malformed values are handled without raising parser exceptions. URL text and active links are not returned as evidence.

Structural indicators are not proof of maliciousness. HTTPS, hyphens, punycode and subdomain depth have legitimate uses and do not establish fraud or identity.
