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

Requisitos: Node 22 ou 24 e `uv`. Na primeira execução o script cria o ambiente Python 3.14 em `.venv` (na raiz do repositório, fora do Git) e instala as dependências. Use `pwsh scripts/dev.ps1 -Install` para reinstalar depois de mudar `backend/requirements.txt` ou `package.json`.

A voz (conversão de áudio) usa o `ffmpeg`. Na imagem ele já vem instalado; para testar voz no desenvolvimento, instale o `ffmpeg` na máquina e deixe-o no `PATH`.

## Quando construir a imagem

Só quando for publicar ou validar o pacote final: acrescente `app` em `COMPOSE_PROFILES` (pare o `dev.ps1` antes, porque os dois usam a porta 17100) e rode `docker compose up -d --build`.

## Produção

`COMPOSE_PROFILES=app,https`, sem `keycloak`.

## Usar o Keycloak local a partir de outro servidor

Para um piloto em outro servidor autenticar no Keycloak desta máquina:

1. No `.env` local: `KEYCLOAK_BIND=0.0.0.0` e `KEYCLOAK_PUBLIC_URL=http://<ip-desta-maquina>:<KEYCLOAK_PORT>`. Depois rode `docker compose up -d keycloak`.
2. Libere a porta `KEYCLOAK_PORT` no firewall só para a faixa de rede necessária. O navegador de cada usuário é redirecionado ao Keycloak, então quem for logar também precisa alcançar esta máquina.
3. No client `rocket-web` do realm, acrescente `http://<servidor>:<porta>/oauth/oidc/callback` em *Valid redirect URIs* e a origem em *Web origins*.
4. No `.env` do servidor: `OPENID_PROVIDER_URL=http://<ip-desta-maquina>:<KEYCLOAK_PORT>/realms/rocket/.well-known/openid-configuration` e `OPENID_REDIRECT_URI` com o endereço do servidor.

Se o IP desta máquina mudar, atualize `KEYCLOAK_PUBLIC_URL` aqui e `OPENID_PROVIDER_URL` no servidor.
