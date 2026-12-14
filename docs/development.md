# Development

During development the Rocket Web frontend and backend run directly on the machine, from the repository, with hot reload. Only the infrastructure runs in containers.

| Part | Where it runs | Port (`.env`) |
| --- | --- | --- |
| Frontend (Vite) | machine | `ROCKET_WEB_PORT` = 17100 |
| Backend (FastAPI, `--reload`) | machine, 127.0.0.1 only | `ROCKET_WEB_BACKEND_PORT` = 17101 |
| Postgres 19 + pgvector | container, published on 127.0.0.1 only | `POSTGRES_PORT` = 17102 |
| Keycloak (test SSO) | container | `KEYCLOAK_PORT` = 17103 |

One Postgres database holds everything: users, chats, settings and the document vectors (pgvector). Development and the image use the same schema.

## Run

1. Copy `.env.example` to `.env` and replace every `change-me` value. `.env` is git-ignored. The template defaults are the development values (`COMPOSE_PROFILES=keycloak`).
2. `docker compose up -d`
3. `pwsh scripts/dev.ps1`
4. Open <http://localhost:17100>. `Ctrl+C` stops frontend and backend.

Requirements: Node 22.17 or later (Node 24, the image version, is recommended) and `uv`. On the first run the script creates a Python 3.14 environment in `.venv` and installs the dependencies. Run `pwsh scripts/dev.ps1 -Install` after changing `backend/requirements.txt` or `package.json`.

Always use `localhost`, not `127.0.0.1`: the session cookie and the Keycloak redirect use that name.

## Test SSO with Keycloak

Until the institutional OIDC provider is available, Rocket Web signs in against a Keycloak that behaves like Microsoft Entra ID for the application: same login flow, same e-mail and role claims. Keycloak runs in dev mode over HTTP; it is a temporary provider, not a production identity service.

- Console: `http://localhost:<KEYCLOAK_PORT>`, realm `master`, user and password from `KEYCLOAK_ADMIN_*`.
- The realm `rocket` is imported from `local/keycloak/rocket-realm.json` on the first start only. Passwords come from the `ROCKET_PASSWORD_*` variables.

| User | E-mail | Keycloak role | Rocket role |
| --- | --- | --- | --- |
| `administrador` | `administrador@example.com` | `rocket-admin` | admin |
| `usuario1` to `usuario4` | `usuario1@example.com` to `usuario4@example.com` | `rocket-user` | user |

The role always comes from the provider, never from the login order. With `ENABLE_OAUTH_ROLE_MANAGEMENT=true` the `roles` claim decides: `rocket-admin` becomes admin, `rocket-user` becomes user, anyone else stays `pending`. Upstream Open WebUI promotes the first user to admin; the fork disables that rule while role management is on.

The browser reaches Keycloak at `localhost:<KEYCLOAK_PORT>`; the backend reaches it at `keycloak:8080` inside the compose network. `KC_HOSTNAME_BACKCHANNEL_DYNAMIC=true` makes Keycloak announce the public issuer and answer server-side calls on the host used in the request.

To change `ROCKET_WEB_PORT` after the first import, remove the Keycloak volume (`docker compose down` and `docker volume rm rocket-web_keycloak-dhi-data`) so the realm is imported again with the new redirect URIs.

### Use this Keycloak from another server

1. In the local `.env`: `KEYCLOAK_BIND=0.0.0.0` and `KEYCLOAK_PUBLIC_URL=http://<this-machine>:<KEYCLOAK_PORT>`, then `docker compose up -d keycloak`.
2. Open `KEYCLOAK_PORT` in the firewall only for the network range that needs it. Every user's browser is redirected to Keycloak, so users must reach this machine.
3. In the `rocket-web` client of the realm, add `http://<server>:<port>/oauth/oidc/callback` to *Valid redirect URIs* and the origin to *Web origins*.
4. In the server `.env`: `OPENID_PROVIDER_URL=http://<this-machine>:<KEYCLOAK_PORT>/realms/rocket/.well-known/openid-configuration` and `OPENID_REDIRECT_URI` with the server address.

The pilot server now runs its own copy of this Keycloak (see [operations.md](operations.md)).

## Checks

The frontend uses Svelte 5, SvelteKit 3 and Vite 8.

| Check | Command |
| --- | --- |
| Install frontend dependencies (from `package-lock.json`) | `npm ci` |
| Static build in `build/` (also writes `build/csp-hashes.json`) | `npm run build` |
| Types and Svelte compiler (`svelte-check`, goal: 0 errors) | `npm run check` |
| Frontend lint (ESLint, goal: 0 errors) | `npm run lint:frontend` |
| Frontend tests | `npm run test:frontend` |
| No legacy Svelte 4 syntax | `npm run inventory:svelte:check` |
| Neutrality and secrets | `bash scripts/neutrality-scan.sh` |
| Python tests | `.venv\Scripts\python.exe -m pytest tests --ignore=tests/e2e -q` |

Python tests need `backend/requirements.txt` and `backend/requirements-dev.txt` in `.venv` (`dev.ps1` installs the first one). The system `python` does not have the backend dependencies.

### End-to-end tests (Playwright)

1. Install Chromium in `.venv`: `.venv\Scripts\python.exe -m playwright install chromium`. Without Playwright the tests are skipped with a message.
2. Against the running stack, set `ROCKET_E2E_BASE_URL=http://localhost:17100`.
3. `test_e2e_org_branding.py`, `test_e2e_rocket_behaviors.py` and `test_e2e_keys.py` start their own isolated containers and need the built image (`ROCKET_WEB_IMAGE`, `ROCKET_WEB_E2E_IMAGE`). `ROCKET_WEB_E2E_STRICT=1` turns a skip into a failure.
4. Example: `.venv\Scripts\python.exe -m pytest tests/e2e/test_e2e_csp.py -q`.

The CSP and security-header tests are only meaningful against the image: the Vite dev server does not send the final CSP or the `build/` hashes. After changing the frontend, the backend or the `Dockerfile`, rebuild with `docker compose --profile app build app` before running them.

## Build the image locally

Only to publish or validate the final package: stop `dev.ps1` (both use port 17100), add `app` to `COMPOSE_PROFILES` and run `docker compose up -d --build`. The full build script and the transfer to the server are in [operations.md](operations.md).

## Conventions

- Code, comments, file names, logs, commit messages and documentation are in English.
- The interface is multi-language with pt-BR as the default (`DEFAULT_LOCALE`). New user-facing text goes through `$i18n.t(...)` with the English text as the key, and its pt-BR translation in `src/lib/i18n/locales/pt-BR/translation.json`.
- Every institutional value (domain, URL, IP, realm, tenant, client ID, secret, institution name) comes from environment variables at run time. The repository holds only reserved placeholders (`example.com`, `idp.example.com`, `rocket.example.com`). See [security.md](security.md#neutrality-scan).
