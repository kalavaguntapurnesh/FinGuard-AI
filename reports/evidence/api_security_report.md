# API Security and Privacy Report

## Controls exercised

- Analysis accepts JSON with a required non-blank string, rejects extra fields and enforces a 2,000-character limit; middleware caps bodies at 16,384 bytes.
- Oversized content, unsupported content types and malformed JSON return controlled 4xx responses with request IDs.
- Startup verifies exact model and risk configuration hashes. Missing/untrusted configured paths or mismatching hashes leave readiness unavailable; no fallback result is generated.
- CORS is restricted to configured local development origins, does not allow credentials, and preflight checks reject an unconfigured origin. CORS is not authentication.
- Responses carry `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` and `Cache-Control: no-store`.
- Application request logs contain timestamp, request ID, endpoint, status, duration and safe error category; they do not contain request bodies. A seeded OTP-like marker was absent from both the response and captured logs.
- The malformed-URL/Unicode integration case ran with DNS lookup, socket connection and `urllib` URL-open functions patched to fail if called. The API returned the static analysis response without network access.
- The response omits raw SMS text, active URLs and private character fragments.
- Concurrency is bounded locally; over-budget synchronous inference returns a controlled 503 only after the work completes. A running worker is not cancelled.

## Security boundary

The backend has no authentication, persistent storage, feedback/admin functions, rate limiting or external network dependency. The service defaults to loopback for local use and is not approved for public exposure. The tested no-network calls and log marker cover the specified fixtures; they are not a comprehensive penetration test, formal privacy review or proof of safety for all inputs. Frontend safe rendering and administrator access control remain future-phase requirements.
