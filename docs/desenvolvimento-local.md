# Desenvolvimento local com recarregamento automático

Em desenvolvimento, o Rocket Web (frontend e backend) roda direto na máquina, a partir do código do repositório, com recarregamento automático (hot reload): as mudanças aparecem na hora, sem construir imagem. Só a infraestrutura fica em contêiner.

| Parte | Onde roda | Porta (`.env`) |
| --- | --- | --- |
| Rocket Web (frontend, Vite) | máquina | `ROCKET_WEB_PORT` = 17100 |
| Backend (FastAPI, `--reload`) | máquina, só em 127.0.0.1 | `ROCKET_WEB_BACKEND_PORT` = 17101 |
| Postgres + pgvector | contêiner, publicado só em 127.0.0.1 | `POSTGRES_PORT` = 17102 |
| Keycloak | contêiner | `KEYCLOAK_PORT` = 17103 |

O Postgres guarda tudo: o banco principal do Rocket Web (usuários, conversas, configurações) e o banco vetorial dos documentos (pgvector). O mesmo banco serve ao desenvolvimento e à imagem.

## Como rodar

1. No `.env`: `COMPOSE_PROFILES=keycloak`.
2. `docker compose up -d`
3. `pwsh scripts/dev.ps1`
4. Abra http://localhost:17100. `Ctrl+C` encerra frontend e backend.

Requisitos: Node 22.17 ou superior (recomendado o Node 24, o mesmo da imagem) e `uv`. Na primeira execução o script cria o ambiente Python 3.14 em `.venv` (na raiz do repositório, fora do Git) e instala as dependências. Use `pwsh scripts/dev.ps1 -Install` para reinstalar depois de mudar `backend/requirements.txt` ou `package.json`.

A voz (conversão de áudio) usa o `ffmpeg`. Na imagem ele já vem instalado; para testar voz no desenvolvimento, instale o `ffmpeg` na máquina e deixe-o no `PATH`.

## Pré-requisitos de build e verificações

O frontend usa Svelte 5, SvelteKit 3 e Vite 8. O SvelteKit 3 exige Node 22.17 ou superior (`engines.node` é `>=22.17.0 <25`). A imagem constrói com `node:24-alpine`, então o Node 24 é o recomendado.

| Passo | Comando |
| --- | --- |
| Instalar as dependências do frontend (usa o `package-lock.json`) | `npm ci` |
| Gerar o build estático em `build/` (também grava `build/csp-hashes.json`) | `npm run build` |
| Tipos e compilador do Svelte (`svelte-check`, meta: 0 erros) | `npm run check` |
| Lint do frontend (ESLint, meta: 0 erros) | `npm run lint:frontend` |
| Testes do frontend | `npm run test:frontend` |
| Nenhuma sintaxe legada do Svelte 4 | `npm run inventory:svelte:check` |
| Neutralidade e segredos | `node scripts/check-neutrality.mjs` |

Testes Python: crie o ambiente com `uv` e instale `backend/requirements.txt` e `backend/requirements-dev.txt` na `.venv` (o `dev.ps1` faz o primeiro; o segundo é à parte). Depois rode `.venv\Scripts\python.exe -m pytest tests/unit tests/property -q`. O `python` do sistema não tem as dependências do backend.

Testes de ponta a ponta (`tests/e2e/`, Playwright):

1. Instale o Playwright e o Chromium na `.venv`: `.venv\Scripts\python.exe -m playwright install chromium`. Sem o Playwright, os testes são pulados com uma mensagem.
2. Contra a pilha em execução, defina `ROCKET_E2E_BASE_URL=http://localhost:17100`. Use sempre `localhost`, e não `127.0.0.1`: o cookie de sessão e o redirecionamento do SSO do Keycloak usam esse nome.
3. Os testes `test_e2e_org_branding.py`, `test_e2e_rocket_behaviors.py` e `test_e2e_keys.py` sobem os próprios contêineres isolados e precisam da imagem construída (`ROCKET_WEB_IMAGE` e `ROCKET_WEB_E2E_IMAGE`). `ROCKET_WEB_E2E_STRICT=1` transforma um pulo em falha.
4. Execute, por exemplo: `.venv\Scripts\python.exe -m pytest tests/e2e/test_e2e_csp.py -q`.

Recarga a quente ou imagem reconstruída: com `scripts/dev.ps1`, o Vite recarrega o frontend e o `uvicorn --reload` recarrega o backend, sem imagem. Os testes de CSP e de cabeçalhos só valem contra a imagem, porque o Vite de desenvolvimento não envia a CSP final nem os hashes do `build/`. Depois de mudar o frontend, o backend ou o `Dockerfile`, reconstrua com `docker compose --profile app build app` antes de rodar esses testes.

## Quando construir a imagem

Só quando for publicar ou validar o pacote final: acrescente `app` em `COMPOSE_PROFILES` (pare o `dev.ps1` antes, porque os dois usam a porta 17100) e rode `docker compose up -d --build`.

## Produção

`COMPOSE_PROFILES=app,proxy`, sem `keycloak`. A entrada é o proxy Caddy nas portas `ROCKET_WEB_HTTP_PORT` (padrão 80) e `ROCKET_WEB_HTTPS_PORT` (padrão 443), publicadas em `ROCKET_WEB_BIND`. A porta 17100 da aplicação fica só em 127.0.0.1 (diagnóstico). `ROCKET_WEB_TLS` escolhe o modo:

| `ROCKET_WEB_TLS` | `ROCKET_WEB_SITE` | Resultado |
| --- | --- | --- |
| `off` | `http://` | HTTP puro na porta 80, sem HSTS |
| `internal` | nome ou IP | HTTPS com a CA local do Caddy; a porta 80 redireciona |
| `acme` | nome DNS (mais `ROCKET_WEB_ACME_EMAIL`) | HTTPS com certificado público; a porta 80 redireciona |

`WEBUI_URL` e `OPENID_REDIRECT_URI` devem usar o mesmo esquema e endereço do modo escolhido.

## Usar o Keycloak local a partir de outro servidor

Para um piloto em outro servidor autenticar no Keycloak desta máquina:

1. No `.env` local: `KEYCLOAK_BIND=0.0.0.0` e `KEYCLOAK_PUBLIC_URL=http://<ip-desta-maquina>:<KEYCLOAK_PORT>`. Depois rode `docker compose up -d keycloak`.
2. Libere a porta `KEYCLOAK_PORT` no firewall só para a faixa de rede necessária. O navegador de cada usuário é redirecionado ao Keycloak, então quem for logar também precisa alcançar esta máquina.
3. No client `rocket-web` do realm, acrescente `http://<servidor>:<porta>/oauth/oidc/callback` em *Valid redirect URIs* e a origem em *Web origins*.
4. No `.env` do servidor: `OPENID_PROVIDER_URL=http://<ip-desta-maquina>:<KEYCLOAK_PORT>/realms/rocket/.well-known/openid-configuration` e `OPENID_REDIRECT_URI` com o endereço do servidor.

Se o IP desta máquina mudar, atualize `KEYCLOAK_PUBLIC_URL` aqui e `OPENID_PROVIDER_URL` no servidor.
