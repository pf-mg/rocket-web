# Desenvolvimento com recarregamento automático

No desenvolvimento local, o Rocket Web roda com recarregamento automático (hot reload): as mudanças no código aparecem na hora, sem reconstruir a imagem.

## Como ligar

No `.env`:

```
COMPOSE_PROFILES=keycloak,hotreload
ROCKET_WEB_RELOAD=true
ROCKET_WEB_DEV_PORT=17102
OPENID_REDIRECT_URI=
```

Depois: `docker compose up -d`. Abra **http://localhost:17102**.

- **Frontend (Svelte):** o servidor de desenvolvimento do Vite (`frontend-dev`) atualiza a página sozinho, sem recarregar, alguns segundos depois de salvar o arquivo.
- **Backend (Python):** o `rocket-web` roda o código da pasta `backend/` montada no contêiner e reinicia sozinho a cada alteração.
- A primeira subida instala os pacotes do frontend e a primeira abertura da página demora (o Vite compila sob demanda). Depois fica rápido.
- A porta 17100 continua servindo o frontend da imagem, como em produção.

## Quando reconstruir a imagem

Só para publicar em servidor ou para validar o pacote final: `docker compose up -d --build`. Mudanças em `Dockerfile`, `backend/requirements.txt`, `package.json` ou `backend/start.sh` também exigem reconstruir.

## Produção

`ROCKET_WEB_RELOAD=false` e sem o perfil `hotreload` em `COMPOSE_PROFILES`.