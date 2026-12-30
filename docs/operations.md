# Operations

How to build, deploy and maintain Rocket Web. The whole platform (Rocket Web, Pleiades, Rocket Desktop, Keycloak) is described in the Pleiades repository, `docs/architecture.md`. Values in angle brackets are placeholders.

## Compose profiles

One `docker-compose.yaml` serves development and production. Everything comes from `.env` (template: `.env.example`, where `[production]` marks each value to change on the server).

| Profile | Service (container) | Purpose |
| --- | --- | --- |
| always | `postgres` (`rocket-web-postgres`) | Postgres 19 with pgvector; users, chats, settings and vectors. Published on 127.0.0.1 only |
| `app` | `app` (`rocket-web`) | Backend and frontend in one container (port 8080, published on `127.0.0.1:ROCKET_WEB_PORT`) |
| `proxy` | `proxy` (`rocket-web-proxy`) | Caddy on `ROCKET_WEB_BIND:80`, `:443` and, in `files` mode, `:KEYCLOAK_HTTPS_PORT` (Keycloak), the only public entry |
| `keycloak` | `keycloak` (`rocket-web-keycloak`) | Temporary OIDC provider until the institutional one is available |

Production uses `COMPOSE_PROFILES=app,proxy`; the pilot server also runs `keycloak` for now. Development uses `keycloak` only (see [development.md](development.md)).

## Proxy and TLS

`ROCKET_WEB_TLS` selects the Caddy mode. Every network connection of the platform is TLS; clear text exists only in Development_Mode, on loopback.

| `ROCKET_WEB_TLS` | `ROCKET_WEB_SITE` | Result |
| --- | --- | --- |
| `files` (default) | name or IP present in the certificate | HTTPS with the platform certificate from the TLS directory, TLS 1.2 and 1.3 only, HSTS for one year. Port 80 answers only a `308` redirect to `https://`. Keycloak is served on `KEYCLOAK_HTTPS_PORT` with the same certificate |
| `off` | `http://` | Plain HTTP on port 80, no HSTS. Development only: `ROCKET_WEB_BIND` must be loopback |
| `internal` | name or IP | HTTPS with the Caddy local CA; port 80 redirects |
| `acme` | DNS name (plus `ROCKET_WEB_ACME_EMAIL`) | HTTPS with a public certificate; port 80 redirects |

`WEBUI_URL` and `OPENID_REDIRECT_URI` must use the same scheme and address as the chosen mode. Application security headers (CSP, `X-Frame-Options` and others) pass through Caddy unchanged.

### Platform certificate (`files` mode)

The certificate comes from the Platform_CA created with `scripts/platform-ca.py` in the Pleiades repository (see its `docs/operations.md`). The same TLS directory serves both stacks on the server.

1. On the administrator machine, issue the server certificate with every name and address users and services use, for example `--dns rocket-web.example.test --dns keycloak.example.test --ip 192.0.2.10`, then `deploy` it. The server ends up with `server.crt`, `server.key`, `trust-bundle.pem` and `platform-ca.crt` in `/etc/rocket-platform/tls`.
2. In `.env`: `ROCKET_WEB_TLS=files`, `ROCKET_WEB_SITE=<name or IP in the certificate>`, `WEBUI_URL=https://<name>`, `OPENID_REDIRECT_URI=https://<name>/oauth/oidc/callback`, `KEYCLOAK_PUBLIC_URL=https://<keycloak name>:8443` and `OPENID_PROVIDER_URL=<KEYCLOAK_PUBLIC_URL>/realms/rocket/.well-known/openid-configuration`.
3. Start or recreate the proxy and the app: `docker compose up -d --no-build proxy app keycloak`.
4. After a certificate swap (renewal, institutional certificate), copy the new files and run `docker compose restart proxy`; the app only needs a restart when `trust-bundle.pem` changed.

The container mounts the TLS directory read-only in `proxy` (certificate and key) and in `app` (Trust_Bundle and platform certificate). The key file must be readable by the proxy user (`root:65532`, mode `0640`).

| Variable | Purpose | Template default |
| --- | --- | --- |
| `ROCKET_WEB_TLS` | Proxy mode (`files`, `internal`, `acme`, `off`) | `files` |
| `ROCKET_WEB_SITE` | Name or IP served by the proxy | `rocket-web.example.test` |
| `ROCKET_WEB_TLS_DIR` | Host folder mounted read-only at `/etc/rocket-platform/tls` in `proxy` and `app` | `/etc/rocket-platform/tls` |
| `ROCKET_WEB_TRUST_BUNDLE` | Roots the backend trusts besides the system roots | `/etc/rocket-platform/tls/trust-bundle.pem` |
| `ROCKET_PLATFORM_CA_FILE` | Public platform certificate offered on the sign-in screen | `/etc/rocket-platform/tls/platform-ca.crt` |
| `KEYCLOAK_HTTPS_PORT` | Public HTTPS port of Keycloak on the proxy | `8443` |
| `KEYCLOAK_PUBLIC_URL` | Public Keycloak URL (`KC_HOSTNAME`), HTTPS in production | `https://keycloak.example.test:8443` |
| `ROCKET_WEB_SERVICE_NAMES` | Docker service names the backend may call in clear text, comma separated | `keycloak,app,postgres,proxy` |

### Start checks and trust

`backend/start.py` runs before the app and refuses to start (exit code 2, one line `Refusing to start: <SETTING>: <reason>`) when:

- `ROCKET_WEB_TLS=off` and `ROCKET_WEB_BIND` is not a loopback address;
- `WEBUI_URL`, `OPENID_PROVIDER_URL`, `OPENAI_API_BASE_URL` or an entry of `OPENAI_API_BASE_URLS` is `http://` or `ws://` to a host that is not `localhost`, a loopback address or a name in `ROCKET_WEB_SERVICE_NAMES`;
- `ROCKET_WEB_TRUST_BUNDLE` is set and the file is missing or holds no PEM certificate.

When `WEBUI_URL` is HTTPS it forces `WEBUI_SESSION_COOKIE_SECURE=true` and `WEBUI_AUTH_COOKIE_SECURE=true`. With `ROCKET_WEB_TRUST_BUNDLE` set it writes `rocket-ca-bundle.pem` (system roots plus the Trust_Bundle) in the data volume and exports `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE` and `CURL_CA_BUNDLE` before the app imports its HTTP clients, so Keycloak (OIDC), Pleiades (chat) and every other outgoing call verify against it. Public endpoints keep working because the system roots stay in the bundle.

### Certificate download on the sign-in screen

When `ROCKET_PLATFORM_CA_FILE` points to a readable file, `GET /api/v1/rocket/platform-ca.crt` serves the public certificate (no sign-in needed; only `CERTIFICATE` blocks are sent, never a key) and the sign-in screen shows "Install the platform certificate" with Windows, macOS and Linux steps. The route answers `404` when the setting is unset or the file is missing, larger than 256 KiB or corrupt, and the screen then hides the section.

### Development_Mode limits

Development_Mode is `ROCKET_WEB_TLS=off` with `ROCKET_WEB_BIND=127.0.0.1`, `WEBUI_URL=http://localhost:17100` and Keycloak at `http://localhost:17103`. It is accepted only because every address is loopback or a Docker service name. Do not publish it: any non-loopback bind, or a clear-text URL to another host, stops the start. The production template defaults to `files`.

## Main variables

| Variable | Purpose | Template default |
| --- | --- | --- |
| `WEBUI_URL` | Public URL; also the only CORS origin | `https://rocket-web.example.test` |
| `WEBUI_SECRET_KEY` | Signs sessions; long and random | `change-me` |
| `ENABLE_PERSISTENT_CONFIG` | `true`: admin panel edits persist; `false`: `.env` always wins | `false` (`true` in production) |
| `DEFAULT_USER_ROLE` | Role for users without a provider role | `pending` |
| `DEFAULT_LOCALE` | Not used by the interface: it starts in the browser language (`en-US` fallback) | `pt-BR` |
| `POSTGRES_*` | Database user, name and password (letters and digits only, it goes into the URL) | `rocket` |
| `OAUTH_*`, `OPENID_*`, `MICROSOFT_*` | SSO (see [sso.md](sso.md)) | Keycloak values |
| `ENABLE_IP_ALLOWLIST`, `IP_ALLOWLIST_RANGES` | Optional IP restriction on the SSO callback | `false` |
| `OPENAI_API_BASE_URL`, `OPENAI_API_KEY` | Pleiades gateway (OpenAI-compatible) | `https://pleiades.example.test:4000/v1`, empty |
| `ENABLE_FORWARD_USER_INFO_HEADERS`, `DEFAULT_MODELS`, `BYPASS_MODEL_ACCESS_CONTROL` | Pleiades integration | `false`, empty, `false` |
| `ROCKET_ORG_BRANDING_DIR` | Optional organization branding folder (see [org-branding.md](org-branding.md)) | `./org-branding` |
| `CONTENT_SECURITY_POLICY`, `PERMISSIONS_POLICY`, `XFRAME_OPTIONS`, `REFERRER_POLICY` | HTTP security headers; safe defaults in the compose file | commented out |

Sign-up and the e-mail/password form are always off (`ENABLE_SIGNUP=false`, `ENABLE_LOGIN_FORM=false`); users enter only through SSO. Personal API keys are on (`ENABLE_API_KEY=true`). Telemetry is off (`SCARF_NO_ANALYTICS`, `DO_NOT_TRACK`, `ANONYMIZED_TELEMETRY`).

`WEBUI_NAME` is fixed to `Rocket`. Upstream v0.6.5 appends ` (Open WebUI)` to any other name; the fork removes that suffix and keeps the "Powered by Open WebUI" credit in the interface instead.

## Connect to Pleiades

Rocket Web calls the Pleiades gateway with one service key and forwards the signed-in user's e-mail. The values for both sides are in the Pleiades repository, `docs/operations.md` ("Connect Rocket Web"). In short: `OPENAI_API_BASE_URL=https://<SERVER_NAME>:4000/v1` (verified against the Trust_Bundle; `http://` is accepted only for loopback and Docker services), `OPENAI_API_KEY=<service key>`, `ENABLE_FORWARD_USER_INFO_HEADERS=true`, `DEFAULT_MODELS=auto`, `BYPASS_MODEL_ACCESS_CONTROL=true`.

Pleiades validates the personal keys used by Rocket Desktop through `GET /api/v1/rocket/key-status` ([key-contract.md](key-contract.md)).

## Build the image

`scripts/build-image.sh` builds the image on the maintainer machine. There is no registry push; the compose file uses the local tag in `image`.

1. Runs `provenance-check.py`, `license-check.py` and `neutrality-scan.sh`; any failure aborts the build.
2. Computes the tag `rocket-web:<version>` (`scripts/image_tag.py`; version from `ROCKET_WEB_VERSION` or `VERSION`).
3. Runs `docker build` with `ROCKET_WEB_VERSION` and `BASE_VERSION` as the only build arguments (no secrets).
4. Scans the image with `trivy image --severity HIGH,CRITICAL --scanners vuln` when Trivy is installed. The report goes to `.audit-reports/image-scan-<version>.txt` (git-ignored). Findings do not abort the build; they go through the security process ([security.md](security.md)). `SKIP_IMAGE_SCAN=1` skips the scan.
5. Prints tag, image ID and scan result. Without a push there is no `RepoDigest`; the record uses the local image ID (`docker image inspect --format '{{.Id}}'`).

Only official images are used:

| Image | Source | Use |
| --- | --- | --- |
| `node:24-alpine` | Docker Official Image | Frontend build stage (not in the final image) |
| `dhi.io/python:3.14-dev` | Docker Hardened Images (free) | Python dependencies and pandoc |
| `dhi.io/python:3.14` | Docker Hardened Images | Final image: no shell, package manager, compilers or ffmpeg (audio uses PyAV) |
| `postgres:19-trixie` | Docker Official Image | Base of `rocket-web-postgres` (`deploy/postgres/Dockerfile`) with pgvector from the PostgreSQL repository |
| `caddy:2.11.9` | Docker Official Image | Proxy |
| `dhi.io/keycloak:26` | Docker Hardened Images | Temporary Keycloak |

Log in to the DHI registry once on the build machine: `docker login dhi.io`. The image exposes port 8080, keeps the upstream data volume (`/app/backend/data`), runs as a non-root user and has telemetry off.

## Deploy to the server

The server needs neither the DHI login nor a build. Export, copy and load the images:

```bash
docker save rocket-web:1.0.0 rocket-web-postgres:1.0.0 | gzip -1 > images.tar.gz
# on the server
gunzip -c images.tar.gz | docker load
docker compose up -d --no-build
```

To update only the application, load the new `rocket-web` image and recreate that service: `docker compose up -d --no-build app`. The volumes (`rocket-web-data`, `postgres-data`, `keycloak-dhi-data`, `caddy-data`) are kept.

Check after each deploy:

```bash
docker compose ps
curl -s http://127.0.0.1:17100/health          # {"status":true}
curl -s --cacert platform-ca.crt https://<SERVER_NAME>/health
docker compose logs app | grep -Ei "error|org-branding:"
```

## Export the identity map (Pleiades cutover)

Pleiades keys quota by user id. Its migration tool needs a map from lowercase e-mail to user id. The command reads only the `id` and `email` columns of `user` (no key, hash or password) and prints JSON on stdout. Run it once, in the maintenance window, inside the running application container:

```bash
docker compose exec -T app python -m open_webui.utils.rocket_identity_export > identity-map.json
```

Exit codes: `0` map written, `1` two users share the same lowercase e-mail (nothing is written; fix the duplicate first), `2` database error. The file lists every user e-mail, so keep it out of the repository and delete it after the cutover.

Before the upgrade that includes migration `a1c4e7d90b21` (key hashing), take a database backup. That migration cannot be reversed without it (see `docs/key-contract.md`).

## AI models: manual installation only

Rocket Web never downloads models, neither at build time nor at start-up. The image and the compose file set:

| Variable | Value | Effect |
| --- | --- | --- |
| `OFFLINE_MODE` | `true` | No HuggingFace lookups; local files only |
| `HF_HUB_OFFLINE`, `TRANSFORMERS_OFFLINE` | `1` | `huggingface_hub` and `transformers` stay off the network |
| `RAG_EMBEDDING_MODEL_AUTO_UPDATE`, `RAG_RERANKING_MODEL_AUTO_UPDATE` | `false` | No model update at start-up |
| `WHISPER_MODEL_AUTO_UPDATE` | `false` | No speech model download |

`start.sh` does not install Playwright browsers or NLTK data. The only bundled support file is the `tiktoken` `cl100k_base` tokenizer in `/opt/tiktoken` (read-only), used only when the admin picks the token text splitter.

| Model | Feature | Without it |
| --- | --- | --- |
| Embedding (`sentence-transformers/all-MiniLM-L6-v2`) | Document search (RAG): chat attachments, knowledge bases, web search summaries | Document search is unavailable until the admin configures an embedding engine |
| Reranking (none by default) | Reorders RAG results | Nothing changes |
| Whisper `base` | Local speech-to-text | Local transcription is unavailable |

Chat with the Pleiades models depends on none of them. To add one, either configure an OpenAI-compatible embedding engine in **Admin Panel > Settings > Documents** (nothing is downloaded), or copy a model by hand from an authorized machine:

```bash
huggingface-cli download sentence-transformers/all-MiniLM-L6-v2 --cache-dir ./embedding-models
docker cp ./embedding-models/. rocket-web:/app/backend/data/cache/embedding/models/
docker restart rocket-web
```

Whisper uses `/app/backend/data/cache/whisper/models/`. Check the model license before copying it. To confirm nothing was downloaded: `docker logs rocket-web 2>&1 | grep -Ei "fetching|downloading|huggingface"` must print nothing.

## Optional IP allowlist

`ENABLE_IP_ALLOWLIST=true` with `IP_ALLOWLIST_RANGES=<CIDR>,<CIDR>` (IPv4 and IPv6) restricts the SSO callback (`/oauth/*/callback`); no other route is affected. The default is off.

- An address outside the ranges gets `403` before `oauth.py`; no session is created.
- Fail closed: a missing or invalid address, an empty list or an invalid range with the feature on returns `403` and logs an error.
- The setting is read at start-up; restart to apply changes.
- The middleware uses the connection address and does not trust `X-Forwarded-For` by itself. Behind a proxy, start uvicorn with `--proxy-headers` and `--forwarded-allow-ips=<proxy IP>`.

The restriction can live in Caddy instead:

```
@callback path /oauth/*/callback
@blocked not remote_ip 192.0.2.0/24 198.51.100.0/24
handle @callback {
    respond @blocked 403
    reverse_proxy app:8080
}
```

The decision logic is in the pure functions `parse_ranges`, `is_ip_allowed` and `should_block` (`backend/open_webui/utils/rocket_ip_allowlist.py`).

## Fork and base version

Rocket Web is a fork of Open WebUI **v0.6.5** (commit `07d8460126a686de9a99e2662d06106e22c3f6b6`, BSD-3-Clause).

- From v0.6.6 on, Open WebUI adds a branding clause that limits renaming and logo changes to 50 users in a rolling 30-day window ([license page](https://docs.openwebui.com/license/)). Rocket Web serves more users, so no code from v0.6.6 or later is used.
- No merge, cherry-pick, rebase or manual copy of any later commit. Later fixes, security included, are re-implemented from the problem description (Own_Fix) and recorded in `CHANGELOG.rocket.md`.
- `scripts/provenance-check.py` fails if `package.json` (`rocketWeb.baseVersion`) or `NOTICE` declares a version `>= 0.6.6`. `scripts/license-check.py` checks the upstream copyright line.
- BSD-3-Clause duties: `LICENSE` unchanged, `NOTICE` with origin and modifications, "Powered by Open WebUI" credit in the interface, and the Open WebUI name never used to endorse Rocket.
- `package.json` holds `version` (Rocket Web) and `rocketWeb.baseVersion` (0.6.5). `/api/version` and `/api/config` return both; the About screen shows both.
- `scripts/import-base-version.sh` imports the base from `UPSTREAM_REPO_URL` and checks that the tag resolves to the commit above.
