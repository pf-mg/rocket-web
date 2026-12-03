# Guia de SSO: Microsoft Entra ID

Este guia descreve como registrar o Rocket diretamente no Microsoft Entra ID (antigo Azure AD), usando o provedor Microsoft nativo da Base_Version. Todos os valores são placeholders: `rocket.example.com`, `example.com`. Substitua pelos valores reais somente no `.env` local, nunca no repositório.

Se o Entra ID fica atrás de um Keycloak, use o guia [`sso-setup-keycloak.md`](sso-setup-keycloak.md). Se preferir tratar o Entra ID como um provedor OIDC genérico, use [`sso-setup-generic-oidc.md`](sso-setup-generic-oidc.md).

## Princípios

- **Aplicativo próprio.** O Rocket usa um registro de aplicativo criado só para ele. Não reutilize o registro de outra aplicação ou de outra unidade.
- **MFA é do provedor.** O segundo fator (por exemplo Microsoft Authenticator) é aplicado pelo Entra ID, por política de Acesso Condicional da instituição. O Rocket não implementa MFA.
- **Escopos:** `openid email profile`.

## Valores de exemplo

| Item | Valor de exemplo |
|---|---|
| URL pública do Rocket | `https://rocket.example.com` |
| Redirect_URI | `https://rocket.example.com/oauth/microsoft/callback` |
| Application (client) ID | `<application-client-id>` |
| Directory (tenant) ID | `<directory-tenant-id>` |
| Domínio de e-mail permitido | `example.com` |

## Passos

| # | Passo | Responsável |
|---|---|---|
| 1 | Definir a URL pública do Rocket e informar a Redirect_URI ao administrador do Entra ID. | Mantenedor do Rocket |
| 2 | Criar um registro de aplicativo novo, de um único locatário (single tenant). | Administrador do Entra ID |
| 3 | Em "Autenticação", adicionar a plataforma "Web" com a Redirect_URI exata `https://rocket.example.com/oauth/microsoft/callback`. | Administrador do Entra ID |
| 4 | Em "Permissões de API", conferir as permissões delegadas do Microsoft Graph `openid`, `email` e `profile`, e conceder o consentimento do administrador se a política exigir. | Administrador do Entra ID |
| 5 | Em "Certificados e segredos", criar um segredo de cliente e anotar o valor (aparece uma única vez), com prazo de validade e data de renovação registrados. | Administrador do Entra ID |
| 6 | Se a instituição exige MFA, aplicar a política de Acesso Condicional ao aplicativo. | Administrador do Entra ID |
| 7 | Entregar ao mantenedor, por canal seguro, o Application (client) ID, o Directory (tenant) ID e o segredo. | Administrador do Entra ID |
| 8 | Preencher o `.env` local (abaixo). O segredo nunca vai para o Git, para a imagem ou para logs. | Mantenedor do Rocket |
| 9 | Subir o Rocket, entrar com uma conta de teste e confirmar que a sessão usa o e-mail correto. | Mantenedor do Rocket |
| 10 | Definir `OAUTH_ALLOWED_DOMAINS` (por exemplo `example.com`) ou deixar `*` para não restringir. | Mantenedor do Rocket |
| 11 | Renovar o segredo antes do vencimento e atualizar o `.env`. | Administrador do Entra ID e mantenedor do Rocket |

## Variáveis do Rocket

```env
MICROSOFT_CLIENT_ID=<application-client-id>
MICROSOFT_CLIENT_SECRET=<segredo entregue pelo administrador>
MICROSOFT_CLIENT_TENANT_ID=<directory-tenant-id>
MICROSOFT_OAUTH_SCOPE="openid email profile"
MICROSOFT_REDIRECT_URI=https://rocket.example.com/oauth/microsoft/callback
OAUTH_ALLOWED_DOMAINS=example.com
ENABLE_OAUTH_SIGNUP=true
ENABLE_SIGNUP=false
ENABLE_LOGIN_FORM=false
```

O provedor Microsoft só é registrado quando `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET` e `MICROSOFT_CLIENT_TENANT_ID` estão preenchidos.

## Problemas comuns

- **Erro `redirect_uri` no login:** a Redirect_URI do aplicativo difere da `MICROSOFT_REDIRECT_URI`.
- **Login recusado:** o domínio do e-mail não está em `OAUTH_ALLOWED_DOMAINS`, ou a conta não tem e-mail preenchido no diretório.
- **Segredo expirado:** o login falha após a data de vencimento do segredo; gere outro e atualize o `.env`.
