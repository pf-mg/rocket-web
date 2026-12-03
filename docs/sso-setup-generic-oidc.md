# Guia de SSO: provedor OIDC genérico

Este guia vale para qualquer provedor OpenID Connect (OIDC) que publique um documento de descoberta. Todos os valores são placeholders: `idp.example.com`, `rocket.example.com`, `example.com`. Substitua pelos valores reais somente no `.env` local, nunca no repositório.

Para Keycloak e Entra ID há guias específicos: [`sso-setup-keycloak.md`](sso-setup-keycloak.md) e [`sso-setup-entra-id.md`](sso-setup-entra-id.md).

## Requisitos do provedor

- Documento de descoberta em `https://idp.example.com/.well-known/openid-configuration` (o caminho exato varia por provedor).
- Fluxo "authorization code". PKCE com método `S256` é usado pelo Rocket.
- Escopos `openid`, `email` e `profile`, com a claim `email` no token ou no `userinfo`.
- Client confidencial (com segredo).

## Princípios

- **Client próprio.** O Rocket usa um client OIDC criado só para ele. Não reutilize o client de outra aplicação ou de outra unidade.
- **MFA é do provedor.** O segundo fator é aplicado pelo provedor, conforme a política da instituição. O Rocket não implementa MFA.

## Valores de exemplo

| Item | Valor de exemplo |
|---|---|
| URL pública do Rocket | `https://rocket.example.com` |
| Redirect_URI | `https://rocket.example.com/oauth/oidc/callback` |
| URL de descoberta | `https://idp.example.com/.well-known/openid-configuration` |
| Client ID | `rocket-web-client-id` |
| Domínio de e-mail permitido | `example.com` |

## Passos

| # | Passo | Responsável |
|---|---|---|
| 1 | Definir a URL pública do Rocket e informar a Redirect_URI ao administrador do provedor. | Mantenedor do Rocket |
| 2 | Registrar um client novo, confidencial, com fluxo "authorization code". | Administrador do provedor |
| 3 | Cadastrar a Redirect_URI exata `https://rocket.example.com/oauth/oidc/callback`, sem curingas. | Administrador do provedor |
| 4 | Liberar os escopos `openid email profile` para o client e conferir que a claim `email` é emitida. | Administrador do provedor |
| 5 | Se a instituição exige MFA, aplicar a política no provedor para este client. | Administrador do provedor |
| 6 | Entregar ao mantenedor, por canal seguro, o Client ID, o client secret e a URL de descoberta. | Administrador do provedor |
| 7 | Preencher o `.env` local (abaixo). O segredo nunca vai para o Git, para a imagem ou para logs. | Mantenedor do Rocket |
| 8 | Subir o Rocket, entrar com uma conta de teste e confirmar que a sessão usa o e-mail correto. | Mantenedor do Rocket |
| 9 | Definir `OAUTH_ALLOWED_DOMAINS` (por exemplo `example.com`) ou deixar `*` para não restringir. | Mantenedor do Rocket |

## Variáveis do Rocket

```env
OAUTH_CLIENT_ID=rocket-web-client-id
OAUTH_CLIENT_SECRET=<segredo entregue pelo administrador>
OPENID_PROVIDER_URL=https://idp.example.com/.well-known/openid-configuration
OAUTH_PROVIDER_NAME=SSO
OAUTH_SCOPES="openid email profile"
OPENID_REDIRECT_URI=https://rocket.example.com/oauth/oidc/callback
OAUTH_CODE_CHALLENGE_METHOD=S256
OAUTH_ALLOWED_DOMAINS=example.com
ENABLE_OAUTH_SIGNUP=true
ENABLE_SIGNUP=false
ENABLE_LOGIN_FORM=false
```

## Problemas comuns

- **Erro de redirect:** a Redirect_URI registrada difere da `OPENID_REDIRECT_URI`. Elas precisam ser idênticas.
- **Login recusado:** o domínio do e-mail não está em `OAUTH_ALLOWED_DOMAINS`, ou o provedor não emite a claim `email`.
- **Erro de PKCE:** o único valor aceito em `OAUTH_CODE_CHALLENGE_METHOD` é `S256`.
