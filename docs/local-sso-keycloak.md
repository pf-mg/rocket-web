# SSO local de teste com Keycloak

Enquanto o provedor OIDC real da instituição não está disponível, o Rocket Web é testado contra um Keycloak local. Para o Rocket Web ele se comporta como o Microsoft Entra ID: o mesmo fluxo de login, o mesmo retorno de e-mail e de papel.

**Uso apenas local.** Keycloak em modo dev, HTTP, sem TLS. Não use em produção.

## Subir o ambiente

1. Copie `.env.example` para `.env` e troque as senhas e segredos (ou use o `.env` já gerado). O `.env` está no `.gitignore`. Os valores padrão do modelo já são os de desenvolvimento, com `COMPOSE_PROFILES=keycloak`.
2. `docker compose up -d --build`
3. Rocket Web: http://localhost:17100 (`ROCKET_WEB_PORT`). Console do Keycloak: http://localhost:17103 (`KEYCLOAK_PORT`), realm `master`, usuário e senha `KEYCLOAK_ADMIN_*` do `.env`.

Para trocar uma porta, mude a variável no `.env` e rode `docker compose up -d` de novo. As URLs de retorno do Keycloak usam `${ROCKET_WEB_PORT}`, mas o realm só é importado na primeira subida: depois de trocar `ROCKET_WEB_PORT`, rode `docker compose down` e `docker volume rm rocket-web_keycloak-data` para reimportar.

## Usuários

Todos são criados na importação do realm `rocket` (`local/keycloak/rocket-realm.json`). As senhas ficam no `.env`, nas variáveis `ROCKET_PASSWORD_*`.

| Usuário | E-mail | Papel no Keycloak | Papel no Rocket Web |
| --- | --- | --- | --- |
| administrador | administrador@example.com | `rocket-admin` | administrador |
| usuario1 a usuario4 | usuario1@example.com a usuario4@example.com | `rocket-user` | usuário |

## Como o papel é decidido

O papel vem do provedor, nunca da ordem de login. O ambiente liga `ENABLE_OAUTH_ROLE_MANAGEMENT` e lê a claim `roles`. Quem tem `rocket-admin` entra como administrador, quem tem `rocket-user` entra como usuário, e quem não tem nenhum dos dois fica `pending`.

O Open WebUI original promove o primeiro usuário a administrador. O fork desativa essa regra quando o gerenciamento de papéis está ligado (ver `CHANGELOG.rocket.md`).

## Rede e URLs

O navegador acessa o Keycloak em `localhost:<KEYCLOAK_PORT>`. O Rocket Web acessa por `keycloak:8080`, dentro da rede do compose. `KC_HOSTNAME_BACKCHANNEL_DYNAMIC=true` faz o Keycloak anunciar o `issuer` com `localhost:8081` e os endpoints de servidor com o host usado na chamada.

## Trocar pelo provedor real

Mude três variáveis do Rocket Web: `OPENID_PROVIDER_URL`, `OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET`. Ajuste também `OAUTH_ROLES_CLAIM` e os nomes de papéis, ou desligue `ENABLE_OAUTH_ROLE_MANAGEMENT`. Passos completos em `sso-setup-entra-id.md`.

## Produção

O mesmo `docker-compose.yaml` e o mesmo modelo `.env.example` servem para produção. No `.env` do servidor: `COMPOSE_PROFILES=app,proxy`, `ROCKET_WEB_BIND` com o IP da interface interna, `ROCKET_WEB_TLS` e `ROCKET_WEB_SITE` (ver `docs/desenvolvimento-local.md`), `WEBUI_URL` e `OPENID_REDIRECT_URI` com o domínio, os dados do provedor real e `ENABLE_PERSISTENT_CONFIG=true`. As linhas marcadas com `[producao]` no `.env.example` indicam cada troca.
