# Desenvolvimento local com recarregamento automático

Em desenvolvimento, o Rocket Web (frontend e backend) roda direto na máquina, a partir do código do repositório, com recarregamento automático (hot reload): as mudanças aparecem na hora, sem construir imagem. Só a infraestrutura fica em contêiner.

| Parte | Onde roda | Porta |
| --- | --- | --- |
| Rocket Web (frontend, Vite) | máquina | `ROCKET_WEB_PORT` (17100) |
| Backend (FastAPI, `--reload`) | máquina, só em 127.0.0.1 | `ROCKET_WEB_BACKEND_PORT` (17104) |
| Keycloak | contêiner | `KEYCLOAK_PORT` (17101) |
| Postgres + pgvector | contêiner, publicado só em 127.0.0.1 (perfil `devdb`) | `POSTGRES_DEV_PORT` (17103) |

## Como rodar

1. No `.env`: `COMPOSE_PROFILES=keycloak,devdb`.
2. `docker compose up -d`
3. `pwsh scripts/dev.ps1`
4. Abra http://localhost:17100. `Ctrl+C` encerra frontend e backend.

Na primeira execução o script cria o ambiente Python 3.11 em `.venv` (com `uv`), instala as dependências e, se o Node da máquina não for o 22, baixa uma cópia portátil verificada por SHA-256 em `.tools/node22`. As duas pastas ficam fora do Git. Use `pwsh scripts/dev.ps1 -Install` para reinstalar depois de mudar `backend/requirements.txt` ou `package.json`.

O banco de usuários e conversas do desenvolvimento fica em `backend/data/` (fora do Git), separado do banco da imagem.

## Quando construir a imagem

Só quando for publicar ou validar o pacote final: acrescente `app` em `COMPOSE_PROFILES` (pare o `dev.ps1` antes, porque os dois usam a porta 17100) e rode `docker compose up -d --build`.

## Produção

`COMPOSE_PROFILES=app,https`, sem `keycloak` e sem `devdb`.