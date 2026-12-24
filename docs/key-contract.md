# Personal API key contract

How Pleiades validates a user's personal API key issued by Rocket Web and identifies the user by the Rocket Web user id to apply per-person quotas. Host names and URLs are placeholders. The route and error contract on the Pleiades side, including the revocation route, is in `docs/rocket-api-contract.md` of the Pleiades repository.

## Endpoint

| Item | Value |
|---|---|
| Method | `GET` |
| Path | `/api/v1/rocket/key-status` |
| Required header | `Authorization: Bearer <key>` |
| Body | none |
| Source | Rocket Web addition (`backend/open_webui/routers/rocket_key.py`) |

The route accepts only the key in the `Authorization` header. It reads no cookies, accepts no browser session and sets no session cookie.

```bash
curl -sS -H "Authorization: Bearer <key>" http://<rocket-web-host>:8080/api/v1/rocket/key-status
```

Success: HTTP `200`.

```json
{
  "id": "<user-id>",
  "name": "<name>",
  "email": "user@example.com",
  "role": "user",
  "key": { "created_at": 1767000000, "expires_at": null, "last_used_at": 1767000600 }
}
```

- `id` is the Rocket Web `user.id` (a canonical UUID). It is the identity Pleiades uses for quota, usage and ownership. Pleiades answers `503 identity_unavailable` when `id` is missing or not a UUID.
- `email` is a label for reports. It can change (an admin can edit it) and never decides a quota.
- `role` is `user` or `admin`.
- `key` times are Unix seconds. `expires_at` is `null` when the key does not expire. The admin setting `API_KEY_DEFAULT_EXPIRY_DAYS` (0 to 3650, 0 for no expiry) sets the expiry of newly created keys.

Failure: HTTP `401` with a generic body (`{"detail": "invalid key"}`) that never tells the reason. Treat every `401` as an invalid key. It is returned when:

- the `Authorization` header is missing or not `Bearer`;
- the key does not start with `sk-`;
- the key was never issued, was deleted, was replaced or has expired (an expired key also triggers a revocation signal, see below);
- the owner was removed or is `pending` (inactive);
- `ENABLE_API_KEY` is off.

Network errors and `5xx` answers do not mean an invalid key. Pleiades denies the request in that case and does not cache the failure.

## Key format

`sk-` followed by 32 random hexadecimal characters (a UUID without hyphens). Consumers (Pleiades and Rocket Desktop) must treat the key as an **opaque string**: do not parse it or depend on its length.

## Revocation and rotation

- Each user has **one key at a time** (unique `api_key_hash` column). Generating a new key **replaces** the old one, without history.
- The user deletes or regenerates the key in **Settings > Account > API keys**. Both ask for a confirmation that says the current key stops working at once.
- From then on the endpoint rejects the old key with `401`: the lookup goes to the database on every call.
- A removed user's row (and key) is deleted; a `pending` user gets `401` even if the key still exists.

### Revocation signal

Pleiades caches only successful validations, by hash. To stop a revoked key inside that cache at once, Rocket Web sends the Revocation_Signal (`send_revocation` in `backend/open_webui/utils/rocket_revocation.py`):

```text
POST <gateway>/v1/pleiades/key-revocations
Authorization: Bearer <service key>
{"user_id": "<uuid>"}
```

- **When.** The key is regenerated or deleted, the key is found expired (at most once per 60 seconds per user, because every request that carries the key meets the expiry), the account becomes `pending`, or the user is removed.
- **Where to.** The gateway URL and the service key are the first entry of `OPENAI_API_BASE_URLS` and `OPENAI_API_KEYS`, the pair Rocket Web already uses to call Pleiades. The path is built from the base URL by dropping a trailing `/v1`. There is no separate setting. A clear-text `http://` URL is used only for a local or same-network host. TLS is verified against the platform Trust_Bundle.
- **Result.** Pleiades answers `204` and drops every cached validation of that user. Any other answer is logged.
- **Failure never blocks.** Delivery is best effort: it runs on a small worker pool with a 3-second timeout and no retry. If the gateway is down, the URL or key is not set, or the answer is not `204`, Rocket Web logs the failure with the user id only (never the key) and completes the key operation anyway.
- **Bound when the signal is lost.** Pleiades keeps a validation for at most `PLEIADES_KEY_CACHE_SECONDS` (default 30) and never past the key expiry, so a lost signal delays revocation by at most that time.
- **Requests already queued.** A request that was authenticated and queued before the signal is allowed to finish.

## Key storage and migration

The database stores only the SHA-256 hash (`api_key_hash`, unique index), a display hint (`sk-…` plus the last four characters) and the creation, expiry and last-use times (Unix seconds). The plaintext key is never stored and no route returns it again.

- **One-time display.** `POST /api/v1/auths/api_key` answers with the full key, the hint and the times once. `GET /api/v1/auths/api_key` answers with the hint and the times only (`404` when the user has no key). Settings > Account shows the key once with a warning, clears it from the page when the dialog closes, and afterwards shows the hint, the creation date, the expiry date and the last use. Rocket Web writes no key, hash or part of a key except the hint to any log, and no user response carries the key or the hash.
- **Lookup.** A presented key is hashed with SHA-256 and matched exactly against the unique index.
- **Expiry.** The admin setting `API_KEY_DEFAULT_EXPIRY_DAYS` (Admin Settings > General, 0 to 3650; also read from the environment of the same name for the first start) sets the expiry of a key at creation: creation time plus that many days, or none when it is 0. Changing it does not change keys that already exist. An expired key gets `401` on `key-status` and on every other route.
- **Last use.** A successful validation sets the last-use time, at most once per 60 seconds per user. A refused key records nothing.
- **Regenerate and delete.** Regenerating replaces hash, hint and times in one statement, so the old key stops at the same instant. Deleting clears the three fields. Each sends the Revocation_Signal.

Alembic migration `a1c4e7d90b21` converts existing keys once: it hashes every `api_key`, sets the creation time to the migration time, leaves the expiry empty, creates the unique index and drops the `api_key` column. Existing keys keep working, because the lookup compares the hash of the presented key. On PostgreSQL the migration runs in one transaction, so any failure leaves the plaintext column and the data as they were. SQLite cannot undo schema changes, so the migration validates every row before it changes anything.

**The migration cannot be reversed without a database backup**, because the plaintext key is dropped. `downgrade` raises an error on purpose. Take a database backup before upgrading; to go back, restore it.

## Network

Pleiades calls Rocket Web on the internal network (`PLEIADES_ROCKET_WEB_URL`). If a public reverse proxy exists and Pleiades uses the internal network, do not publish `/api/v1/rocket/key-status` on it.

## Endpoint restrictions for API keys

With `ENABLE_API_KEY_ENDPOINT_RESTRICTIONS=true`, the base accepts `sk-` keys only on the paths in `API_KEY_ALLOWED_ENDPOINTS`. The key-status route validates the key on its own (it does not use `get_current_user`), so the restriction does not block it. Keep it in the list anyway so the configuration matches real use:

```env
ENABLE_API_KEY=true
ENABLE_API_KEY_ENDPOINT_RESTRICTIONS=true
API_KEY_ALLOWED_ENDPOINTS=/api/v1/rocket/key-status,<other-paths>
```

## What Pleiades must not use

- `GET /api/v1/users/user/status` does not exist in v0.6.5 (`routers/users.py` has `/user/settings` and `/user/info` only).
- `GET /api/v1/auths/` is for browser sessions and sets a new JWT session cookie on each call. It is not a key validation contract.

## User steps: create the key and paste it into Rocket Desktop

1. Sign in to Rocket (`https://<rocket-web-url>`) with the institutional account (SSO).
2. Open the profile menu, then **Settings > Account**.
3. In **API keys**, generate the key. If the section is missing, the feature is off (`ENABLE_API_KEY`) or the account lacks permission; ask the admin.
4. Copy the key (it starts with `sk-`) and keep it like a password: whoever has it uses your quota.
5. In Rocket Desktop, open the managed inference provider settings, paste the key and save. Rocket Desktop sends it as `Authorization: Bearer <key>`.

Generating a new key stops the old one; update Rocket Desktop afterwards. Delete the key to revoke it, and generate a new one if it may have leaked. Never share or publish the key.
