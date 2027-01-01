<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0B0C0E,55:2A2410,100:D4AF37&height=200&section=header&text=Rocket%20Web&fontSize=60&fontColor=F5F1E8&animation=fadeIn&fontAlignY=36&desc=AI%20chat%20and%20personal%20API%20keys%20for%20the%20Rocket%20platform&descAlignY=58&descSize=18" alt="Rocket Web" width="100%" />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="brand/assets/logo-dark.svg" />
  <img src="brand/assets/logo-light.svg" alt="Rocket logo" height="72" />
</picture>

<br /><br />

<img src="https://img.shields.io/badge/version-1.0.0-D4AF37?style=for-the-badge" alt="Version 1.0.0" />
<img src="https://img.shields.io/badge/Open%20WebUI-v0.6.5%20fork-0B0C0E?style=for-the-badge" alt="Open WebUI v0.6.5 fork" />
<img src="https://img.shields.io/badge/Svelte-5-FF3E00?style=for-the-badge&logo=svelte&logoColor=white" alt="Svelte 5" />
<img src="https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.14" />
<br />
<img src="https://img.shields.io/badge/PostgreSQL-19%20%2B%20pgvector-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL 19 with pgvector" />
<img src="https://img.shields.io/badge/Docker-Hardened%20Images-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker Hardened Images" />
<img src="https://img.shields.io/badge/sign--in-SSO%20only-3FD0E0?style=for-the-badge" alt="SSO only" />

<br /><br />

**[Access](#-access)** ·
**[How it works](#-how-it-works)** ·
**[Structure](#-repository-structure)** ·
**[Quick start](#-quick-start)** ·
**[Docs](#-documentation)**

</div>

---

Rocket Web is the web chat of the Rocket platform. Users sign in with single sign-on, chat with the models served by **Pleiades**, attach documents, and create the personal API key that **Rocket Desktop** uses. The interface speaks English (US), Portuguese (Brazil), Spanish (Spain) and Simplified Chinese, and opens in the language of the browser (English when none of the four matches).

It is a fork of [Open WebUI](https://github.com/open-webui/open-webui) v0.6.5 (BSD-3-Clause), hardened and trimmed for an institutional deployment: no local accounts, no code execution, no tools, no model downloads, no telemetry.

## 🚪 Access

| What | Address | Who |
|---|---|---|
| 💬 Rocket Web | `http://<SERVER_HOST>` | Every user, through single sign-on |
| ⚙️ Admin panel | `http://<SERVER_HOST>/admin` | Rocket Web admins (role from the identity provider) |
| 🔑 Personal API key | **Settings > Account > API keys** | Users of Rocket Desktop |
| 🛡️ Pleiades panel | `https://<SERVER_HOST>:4443/ui` | Pleiades admins |

Sign in, open a chat and pick a model; `auto` lets Pleiades choose one for each request. To use Rocket Desktop, generate a key (`sk-…`) in the account settings and paste it into the app. Each user has one key at a time; generating a new one replaces the old.

## 🧭 How it works

```mermaid
flowchart LR
    U(["👤 User · browser"]) -- "HTTP 80/443" --> PX
    subgraph RW["Rocket Web (Docker Compose)"]
        PX["🔀 Caddy proxy"] --> APP["💬 rocket-web<br/>FastAPI backend + Svelte frontend"]
        APP <--> DB[("🐘 PostgreSQL 19<br/>+ pgvector")]
    end
    APP -- "OIDC sign-in" --> IDP["🔐 Identity provider<br/>(temporary Keycloak today)"]
    APP -- "chat · service key + e-mail" --> PL["⚙️ Pleiades gateway"]
    PL -- "validate personal key" --> APP
    RD["💻 Rocket Desktop"] -- "personal key" --> PL
```

- **One container** serves the backend (FastAPI) and the built frontend (Svelte 5); Postgres holds users, chats, settings and document vectors.
- **SSO only.** Roles come from the provider (`rocket-admin`, `rocket-user`). The institutional provider replaces the temporary Keycloak by changing environment variables only.
- **Pleiades** serves every model. Rocket Web forwards the signed-in user's e-mail so Pleiades can apply per-person quotas, and Pleiades calls `GET /api/v1/rocket/key-status` to validate Rocket Desktop keys.
- **Security:** all 87 upstream advisories that apply to v0.6.5 are fixed or closed by removing the feature; strict CSP, sanitized content, safe outbound requests ([docs/security.md](docs/security.md)).

The full platform (Pleiades, Rocket Web, Rocket Desktop, identity providers and every container) is described in the Pleiades repository, `docs/architecture.md`.

## 🗂️ Repository structure

```text
rocket-web/
├── backend/   🐍 FastAPI backend (upstream + rocket_* modules: key-status, ACL, safe fetch, branding)
├── src/       🎨 Svelte 5 frontend, i18n catalogs in src/lib/i18n/locales/ (four languages)
├── static/    🖼️ Static files and Rocket brand assets
├── brand/     🚀 Brand sources: logos, icons, tokens, fonts
├── deploy/    🐳 Caddyfile and the Postgres + pgvector image
├── local/     🔐 Keycloak realm for the temporary SSO
├── scripts/   🛠️ Dev launcher, image build, provenance, license, neutrality and dependency checks
├── tests/     ✅ Unit, property, frontend and end-to-end tests
└── docs/      📚 Documentation
```

## 🚀 Quick start

**Development** (frontend and backend on the machine, hot reload; Postgres and Keycloak in containers):

```powershell
Copy-Item .env.example .env      # replace every change-me value; never commit it
docker compose up -d
pwsh scripts/dev.ps1             # http://localhost:17100
```

**Production** (`COMPOSE_PROFILES=app,proxy` in `.env`):

```bash
scripts/build-image.sh           # local build with provenance, license and neutrality checks
docker compose up -d --no-build
```

**Checks**

```powershell
.venv\Scripts\python.exe -m pytest tests --ignore=tests/e2e -q
npm run test:frontend; npm run check; npm run lint:frontend
bash scripts/neutrality-scan.sh
```

## 📚 Documentation

| Document | Contents |
|---|---|
| [Development](docs/development.md) | Local setup, test SSO with Keycloak, checks and end-to-end tests, conventions |
| [Operations](docs/operations.md) | Compose profiles, TLS, variables, Pleiades connection, image build and deploy, offline models, IP allowlist, fork policy |
| [SSO](docs/sso.md) | Register Rocket Web at an OIDC provider or Entra ID, roles, allowed domains |
| [Security](docs/security.md) | Security model, maintenance process, scans, neutrality and the advisory record |
| [Languages and theme](docs/languages-and-theme.md) | The four languages, how the first one is chosen, the light and dark switch, the Auto label, the logo, translation review |
| [Key contract](docs/key-contract.md) | How Pleiades validates personal API keys |
| [Organization branding](docs/org-branding.md) | Optional logos, name, colors and photos of the organization |
| [Dependency exceptions](docs/dependency-exceptions.md) | Accepted audit findings (none today) |
| [To do](docs/TODO.md) | Open work |
| [Changes](CHANGELOG.rocket.md) | Changes on top of Open WebUI v0.6.5 |

## 📄 License

Based on Open WebUI v0.6.5 under the BSD-3-Clause license ([LICENSE](LICENSE), unchanged). Origin and modifications are in [NOTICE](NOTICE) and [CHANGELOG.rocket.md](CHANGELOG.rocket.md). Powered by Open WebUI; the Open WebUI name is not used to endorse Rocket.

<div align="center">
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:D4AF37,45:2A2410,100:0B0C0E&height=110&section=footer" alt="" width="100%" />
</div>
