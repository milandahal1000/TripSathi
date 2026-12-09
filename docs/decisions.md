# Implementation decisions

## AUTH-02 — Email, phone and Google sign-in (2026-12-09)

The student explicitly requested registration and login with email and/or
phone, plus Google sign-in. Local accounts keep password authentication; phone
numbers use E.164 format and may coexist with email on the same account. SMS
verification is deferred because no provider or verification workflow is
configured. The UI and API must not describe a phone number as verified.

Google Identity Services sends an ID token to the backend. The existing PyJWT
crypto dependency verifies its RS256 signature against Google's rotating JWKS
and checks OIDC claims against `GOOGLE_CLIENT_ID`. Google `sub` is the unique
federated ID. Verified Gmail and Workspace emails may link to a matching local
account; other collisions are rejected rather than auto-linked. First-time
Google sign-in creates a passwordless account.

The forward migration keeps existing email/password accounts intact. Downgrade
is rejected if phone or Google accounts exist, because reverting then would
discard a sign-in method or account.
