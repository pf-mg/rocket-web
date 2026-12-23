# Personal API key contract

How Pleiades validates a user's personal API key issued by Rocket Web and identifies the user by e-mail to apply per-person quotas. Host names and URLs are placeholders.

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

- `email` is the identity Pleiades uses for the quota.
- `role` is `user` or `admin`.
- `key` times are Unix seconds. `expires_at` is `null` when the key does not expire. The admin setting `API_KEY_DEFAULT_EXPIRY_DAYS` (0 to 3650, 0 for no expiry) sets the expiry of newly created keys.

Failure: HTTP `401` with a generic body (`{"detail": "invalid key"}`) that never tells the reason. Treat every `401` as an invalid key. It is returned when:

- the `Authorization` header is missing or not `Bearer`;
- the key does not start with `sk-`;
- the key was never issued, was deleted, was replaced or has expired;
- the owner was removed or is `pending` (inactive);
- `ENABLE_API_KEY` is off.

Network errors and `5xx` answers do not mean an invalid key. Pleiades denies the request in that case and does not cache the failure.

## Key format

`sk-` followed by 32 random hexadecimal characters (a UUID without hyphens). Consumers (Pleiades and Rocket Desktop) must treat the key as an **opaque string**: do not parse it or depend on its length.

## Revocation and rotation

- Each user has **one key at a time** (unique `api_key_hash` column). Generating a new key **replaces** the old one, without history.
- The user deletes or regenerates the key in **Settings > Account > API keys**.
- From then on the endpoint rejects the old key with `401`: the lookup goes to the database on every call.
- Pleiades caches only successful validations, by hash, for `PLEIADES_KEY_CACHE_SECONDS` (default 60). A revoked key can therefore keep working for up to that long. A `401` is never cached as a success.
- A removed user's row (and key) is deleted; a `pending` user gets `401` even if the key still exists.

## Key storage and migration

The database stores only the SHA-256 hash (`api_key_hash`, unique index), a display hint (`sk-…` plus the last four characters) and the creation, expiry and last-use times. The plaintext key is shown once, when it is created.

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
