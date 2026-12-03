# SSO local de teste com Keycloak

Enquanto o provedor OIDC real da instituição não está disponível, o Rocket Web é testado contra um Keycloak local. Para o Rocket Web ele se comporta como o Microsoft Entra ID: o mesmo fluxo de login, o mesmo retorno de e-mail e de papel.

**Uso apenas local.** Keycloak em modo dev, HTTP, sem TLS. Não use em produção.

## Subir o ambiente

1. Copie `.env.local.example` para `.env` e troque os valores (ou use o `.env` já gerado). O `.env` está no `.gitignore`.
2. `docker compose -f docker-compose.local.yml --env-file .env up --build`
3. Rocket Web: http://localhost:3000. Console do Keycloak: http://localhost:8081 (realm `master`, usuário e senha `KEYCLOAK_ADMIN_*` do `.env`).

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

O navegador acessa o Keycloak em `localhost:8081`. O Rocket Web acessa por `keycloak:8080`, dentro da rede do compose. `KC_HOSTNAME_BACKCHANNEL_DYNAMIC=true` faz o Keycloak anunciar o `issuer` com `localhost:8081` e os endpoints de servidor com o host usado na chamada.

## Trocar pelo provedor real

Mude três variáveis do Rocket Web: `OPENID_PROVIDER_URL`, `OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET`. Ajuste também `OAUTH_ROLES_CLAIM` e os nomes de papéis, ou desligue `ENABLE_OAUTH_ROLE_MANAGEMENT`. Passos completos em `sso-setup-entra-id.md`.