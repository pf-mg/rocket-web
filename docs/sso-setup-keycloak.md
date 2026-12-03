# Guia de SSO: Keycloak

Este guia descreve como registrar o Rocket em um Keycloak e configurar as variáveis do Rocket. Todos os valores são placeholders: `idp.example.com`, `rocket.example.com`, `example.com`. Substitua pelos valores reais somente no `.env` local, nunca no repositório.

## Princípios

- **Client próprio.** O Rocket usa um client OIDC criado só para ele. Não reutilize o client de outra aplicação ou de outra unidade: o segredo, o Redirect_URI e a revogação ficariam misturados.
- **MFA é do provedor.** O segundo fator é aplicado pelo Keycloak (ou pelo provedor que ele federa), conforme a política da instituição. O Rocket não implementa MFA.
- **Escopos:** `openid email profile`.

## Valores de exemplo

| Item | Valor de exemplo |
|---|---|
| URL pública do Rocket | `https://rocket.example.com` |
| Redirect_URI | `https://rocket.example.com/oauth/oidc/callback` |
| URL de descoberta | `https://idp.example.com/realms/<realm>/.well-known/openid-configuration` |
| Client ID | `rocket-web-client-id` |
| Domínio de e-mail permitido | `example.com` |

## Passos

| # | Passo | Responsável |
|---|---|---|
| 1 | Definir a URL pública do Rocket e informar a Redirect_URI ao administrador do Keycloak. | Mantenedor do Rocket |
| 2 | Criar o client no realm: tipo OpenID Connect, Client ID próprio, "Client authentication" ligado (client confidencial), fluxo "Standard flow" ligado, os demais fluxos desligados. | Administrador do Keycloak |
| 3 | Cadastrar a Redirect_URI exata (`https://rocket.example.com/oauth/oidc/callback`) em "Valid redirect URIs". Sem curingas. Cadastrar a URL pública em "Web origins". | Administrador do Keycloak |
| 4 | Conferir que o client entrega os escopos `openid`, `email` e `profile` e que o token traz a claim `email`. | Administrador do Keycloak |
| 5 | Se a instituição exige MFA, configurar a política de autenticação (fluxo de autenticação do realm ou provedor federado). | Administrador do Keycloak |
| 6 | Entregar ao mantenedor, por canal seguro, o Client ID, o client secret (aba "Credentials") e a URL de descoberta. | Administrador do Keycloak |
| 7 | Preencher o `.env` local (abaixo). O segredo nunca vai para o Git, para a imagem ou para logs. | Mantenedor do Rocket |
| 8 | Subir o Rocket, entrar com uma conta de teste e confirmar que a sessão usa o e-mail correto. | Mantenedor do Rocket |
| 9 | Definir `OAUTH_ALLOWED_DOMAINS` (por exemplo `example.com`) ou deixar `*` para não restringir. | Mantenedor do Rocket |

## Variáveis do Rocket

```env
OAUTH_CLIENT_ID=rocket-web-client-id
OAUTH_CLIENT_SECRET=<segredo entregue pelo administrador>
OPENID_PROVIDER_URL=https://idp.example.com/realms/<realm>/.well-known/openid-configuration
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

- **Erro de redirect no Keycloak:** a Redirect_URI cadastrada difere da `OPENID_REDIRECT_URI`. Elas precisam ser idênticas, inclusive o esquema (`https`) e a barra final.
- **Login recusado sem mensagem do provedor:** o domínio do e-mail não está em `OAUTH_ALLOWED_DOMAINS`, ou o token não traz `email`.
- **PKCE:** o único valor aceito em `OAUTH_CODE_CHALLENGE_METHOD` é `S256`.
