# Phase 8 Authentication Security

## Implementation

Administrator passwords are PBKDF2-SHA256 hashes; plaintext passwords are never stored. Session tokens are cryptographically random opaque values; only SHA-256 digests are persisted. Tokens expire and logout revokes them.

## Controls

- Generic invalid-login response.
- Five failed-login limit within 15 minutes.
- Server-side enforcement on every administrative route.
- Active-account and role checks.
- Session expiry and revocation.
- Loopback-only database URLs.
- No passwords or tokens in API response bodies, logs or screenshots.

## Provisioning

Use `python scripts/provision_admin.py` with the loopback test/development database configured. It obtains the username and password interactively and never stores the password in source or Git.

## Limitation

This is a local academic prototype. Production MFA, hardened secret management, durable distributed rate limiting and a formal security review remain outside Phase 8.
