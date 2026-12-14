# Operations

How to build, deploy and maintain Rocket Web. The whole platform (Rocket Web, Pleiades, Rocket Desktop, Keycloak) is described in the Pleiades repository, `docs/architecture.md`. Values in angle brackets are placeholders.

## Compose profiles

One `docker-compose.yaml` serves development and production. Everything comes from `.env` (template: `.env.example`, where `[production]` marks each value to change on the server).

| Profile | Service (container) | Purpose |
| --- | --- | --- |
| always | `postgres` (`rocket-web-postgres`) | Postgres 19 with pgvector; users, chats, settings and vectors. Published on 127.0.0.1 only |
| `app` | `app` (`rocket-web`) | Backend and frontend in one container (port 8080, published on `127.0.0.1:ROCKET_WEB_PORT`) |
| `proxy` | `proxy` (`rocket-web-proxy`) | Caddy on `ROCKET_WEB_BIND:80` and `:443`, the only public entry |
| `keycloak` | `keycloak` (`rocket-web-keycloak`) | Temporary OIDC provider until the institutional one is available |

Production uses `COMPOSE_PROFILES=app,proxy`; the pilot server also runs `keycloak` for now. Development uses `keycloak` only (see [development.md](development.md)).

## Proxy and TLS

`ROCKET_WEB_TLS` selects the Caddy mode:

| `ROCKET_WEB_TLS` | `ROCKET_WEB_SITE` | Result |
| --- | --- | --- |
| `off` | `http://` | Plain HTTP on port 80, no HSTS |
| `internal` | name or IP | HTTPS with the Caddy local CA; port 80 redirects |
| `acme` | DNS name (plus `ROCKET_WEB_ACME_EMAIL`) | HTTPS with a public certificate; port 80 redirects |

`WEBUI_URL` and `OPENID_REDIRECT_URI` must use the same scheme and address as the chosen mode. Application security headers (CSP, `X-Frame-Options` and others) pass through Caddy unchanged.

## Main variables

| Variable | Purpose | Template default |
| --- | --- | --- |
| `WEBUI_URL` | Public URL; also the only CORS origin | `http://localhost:17100` |
| `WEBUI_SECRET_KEY` | Signs sessions; long and random | `change-me` |
| `ENABLE_PERSISTENT_CONFIG` | `true`: admin panel edits persist; `false`: `.env` always wins | `false` (`true` in production) |
| `DEFAULT_USER_ROLE` | Role for users without a provider role | `pending` |
| `DEFAULT_LOCALE` | Initial interface language; users can switch | `pt-BR` |
| `POSTGRES_*` | Database user, name and password (letters and digits only, it goes into the URL) | `rocket` |
| `OAUTH_*`, `OPENID_*`, `MICROSOFT_*` | SSO (see [sso.md](sso.md)) | Keycloak values |
| `ENABLE_IP_ALLOWLIST`, `IP_ALLOWLIST_RANGES` | Optional IP restriction on the SSO callback | `false` |
| `OPENAI_API_BASE_URL`, `OPENAI_API_KEY` | Pleiades gateway (OpenAI-compatible) | empty |
| `ENABLE_FORWARD_USER_INFO_HEADERS`, `DEFAULT_MODELS`, `BYPASS_MODEL_ACCESS_CONTROL` | Pleiades integration | `false`, empty, `false` |
| `ROCKET_ORG_BRANDING_DIR` | Optional organization branding folder (see [org-branding.md](org-branding.md)) | `./org-branding` |
| `CONTENT_SECURITY_POLICY`, `PERMISSIONS_POLICY`, `XFRAME_OPTIONS`, `REFERRER_POLICY` | HTTP security headers; safe defaults in the compose file | commented out |

Sign-up and the e-mail/password form are always off (`ENABLE_SIGNUP=false`, `ENABLE_LOGIN_FORM=false`); users enter only through SSO. Personal API keys are on (`ENABLE_API_KEY=true`). Telemetry is off (`SCARF_NO_ANALYTICS`, `DO_NOT_TRACK`, `ANONYMIZED_TELEMETRY`).

`WEBUI_NAME` is fixed to `Rocket`. Upstream v0.6.5 appends ` (Open WebUI)` to any other name; the fork removes that suffix and keeps the "Powered by Open WebUI" credit in the interface instead.

## Connect to Pleiades

Rocket Web calls the Pleiades gateway with one service key and forwards the signed-in user's e-mail. The values for both sides are in the Pleiades repository, `docs/operations.md` ("Connect Rocket Web"). In short: `OPENAI_API_BASE_URL=http://<SERVER_HOST>:4000/v1`, `OPENAI_API_KEY=<service key>`, `ENABLE_FORWARD_USER_INFO_HEADERS=true`, `DEFAULT_MODELS=auto`, `BYPASS_MODEL_ACCESS_CONTROL=true`.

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
docker compose logs app | grep -Ei "error|org-branding:"
```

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
