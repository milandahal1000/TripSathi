# Account authentication API

All routes are under `/api/v1/auth`. Local accounts use
Argon2id hashes, short-lived bearer tokens,
immediate logout revocation and per-client rate limit.

## Register with email and/or phone

`POST /register` accepts at least one login identifier. Phone numbers must be
international E.164 strings, including the `+` and country code. Email and
phone identifiers are unique; callers can supply both for one account.

```json
{
  "display_name": "Milan Dahal",
  "email": "milan@example.com",
  "phone_number": "+9779800000000",
  "password": "Example#42"
}
```

To make a phone-only account, omit `email`. New passwords must contain 8–128
characters, including at least one uppercase letter, one decimal digit and one
punctuation mark or symbol (for example, `!` or `#`). Spaces are allowed inside
a password. Only punctuation and symbols satisfy the special-character requirement.
There is no SMS verification provider in this
project configuration, so the API does not claim that a submitted phone number
has been verified. Do not use phone number alone to recover an account.

## Login with either identifier

`POST /login` accepts `identifier` as an email or E.164 phone number:

```json
{"identifier": "+9779800000000", "password": "Example#42"}
```

Existing travelers can continue signing in with the password they originally set.
For compatibility with the current frontend, the API also accepts the previous
`email` property. The `phone_number` property is accepted as an alias too. The
server returns the same generic 401 response for an unknown identifier, a
wrong password and a passwordless Google account.

## Google sign-in

The web client sends the Google Identity Services `credential` ID token to
`POST /google`:

```json
{"credential": "<Google-issued ID token>"}
```

Set `GOOGLE_CLIENT_ID` to the web OAuth client ID in `.env`. The same public
client ID is used by the browser. Google sign-in stays disabled when the value
is blank. No Google client secret is stored by this backend.

The API verifies the token signature using Google's rotating public keys and
checks its issuer, audience, expiry, issued-at time, subject and verified email.
Google's `sub` is stored as the stable federated identifier. First sign-in
creates a passwordless traveler account; later sign-ins resolve it by `sub`.
An existing password account is linked by email only for Gmail or a verified
Google Workspace identity. Other email collisions return 409 so an unrelated
Google identity cannot take over a password account.

Send the credential to the API over HTTPS outside local development. Google's
current server-verification guidance is documented at [Verify the Google ID
token on your server](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token).

## Responses

`/login` and `/google` return the normal TripSathi bearer-token response. Use
`GET /me` to read the account and `POST /logout` to revoke all outstanding
tokens. `UserRead.email` and `UserRead.phone_number` are nullable because a
phone-only or Google-only account does not necessarily have both identifiers.

## Account settings

Send the bearer token on every request. Each operation uses the account ID
from the session. Callers cannot supply a target user or change account roles.

- `GET /me` includes `has_password`, `google_linked` and nullable `travel_preferences`.
- `PUT /me` replaces `display_name`, `email` and `phone_number`. Send null for
  an unused contact and retain at least one. Changing either contact requires
  `current_password`. Google-linked email is read-only. Passwordless accounts can
  change their display name and preferences.
- `PUT /me/preferences` takes `travel_preferences` with the same fields as a
  recommendation request. Pass null to clear saved defaults.
- `PUT /me/password` requires `current_password` and a different `password`
  meeting registration rules. A 204 response revokes all existing sessions.
