# SSO

Rocket Web signs users in only through an OpenID Connect (OIDC) provider configured by environment variables. Local sign-up and the e-mail/password form are off. All values below are placeholders (`idp.example.com`, `rocket.example.com`, `example.com`); real values go only in the server `.env`, never in the repository.

## Principles

- **Own client.** Rocket Web uses an OIDC client registered only for it. Never reuse the client of another application or unit: secret, redirect URI and revocation would be mixed.
- **MFA belongs to the provider.** The second factor is enforced by the identity provider (for example Entra ID Conditional Access). Rocket Web does not implement MFA.
- **Scopes:** `openid email profile`. The user's e-mail comes from the `email` claim; without it the login fails.
- **PKCE:** `OAUTH_CODE_CHALLENGE_METHOD=S256` (the only accepted value).
- **Redirect URI:** `<public URL>/oauth/oidc/callback` for the generic provider, `<public URL>/oauth/microsoft/callback` for the native Microsoft provider. It must match the provider entry exactly, scheme and trailing slash included.
- Authentication failures (invalid token, denied consent, domain outside the list) create no session and show an error message.

## Choose a provider

| Provider | Variables | When |
| --- | --- | --- |
| Generic OIDC (`oidc`), recommended | `OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET`, `OPENID_PROVIDER_URL` | Keycloak, Entra ID as OIDC, any provider with a discovery document |
| Microsoft (`microsoft`) | `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET`, `MICROSOFT_CLIENT_TENANT_ID` | Entra ID through the native upstream provider |

Each provider is registered only when its three variables are set.

## Steps

| # | Step | Owner |
| --- | --- | --- |
| 1 | Define the Rocket Web public URL and send the redirect URI to the provider admin. | Rocket Web maintainer |
| 2 | Create a confidential client with the authorization code flow only. Keycloak: OpenID Connect, *Client authentication* on, *Standard flow* on. Entra ID: new single-tenant app registration with the *Web* platform. | Provider admin |
| 3 | Register the exact redirect URI, without wildcards. Keycloak: also add the public URL to *Web origins*. | Provider admin |
| 4 | Allow `openid`, `email` and `profile` and check that the `email` claim is issued (Entra ID: Microsoft Graph delegated permissions, with admin consent if the policy requires it). | Provider admin |
| 5 | Apply the institution's MFA policy to the client. | Provider admin |
| 6 | Hand over, through a secure channel, the client ID, the client secret and the discovery URL (Entra ID: tenant ID). Record the secret expiry date. | Provider admin |
| 7 | Fill in the server `.env` (below). The secret never goes to Git, the image or logs. | Rocket Web maintainer |
| 8 | Recreate the app, sign in with a test account and check that the session has the right e-mail and role. | Rocket Web maintainer |
| 9 | Set `OAUTH_ALLOWED_DOMAINS` (for example `example.com`) or keep `*`. | Rocket Web maintainer |
| 10 | Renew the secret before it expires and update `.env`. | Provider admin and maintainer |

## Variables

Generic OIDC (Keycloak discovery URL shown; other providers publish their own):

```env
OAUTH_CLIENT_ID=rocket-web-client-id
OAUTH_CLIENT_SECRET=<secret from the provider admin>
OPENID_PROVIDER_URL=https://idp.example.com/realms/<realm>/.well-known/openid-configuration
OAUTH_PROVIDER_NAME=SSO
OAUTH_SCOPES="openid email profile"
OPENID_REDIRECT_URI=https://rocket.example.com/oauth/oidc/callback
OAUTH_ALLOWED_DOMAINS=example.com
```

Microsoft Entra ID (native provider):

```env
MICROSOFT_CLIENT_ID=<application-client-id>
MICROSOFT_CLIENT_SECRET=<secret from the provider admin>
MICROSOFT_CLIENT_TENANT_ID=<directory-tenant-id>
MICROSOFT_OAUTH_SCOPE="openid email profile"
MICROSOFT_REDIRECT_URI=https://rocket.example.com/oauth/microsoft/callback
OAUTH_ALLOWED_DOMAINS=example.com
```

## Roles

With `ENABLE_OAUTH_ROLE_MANAGEMENT=true` the role comes from the provider claim `OAUTH_ROLES_CLAIM` (default `roles`): a value in `OAUTH_ADMIN_ROLES` makes the user admin, a value in `OAUTH_ALLOWED_ROLES` makes them a user, and anyone else stays `pending` (no access). With role management off, new users get `DEFAULT_USER_ROLE` (`pending`) and an admin approves them in the panel.

The temporary Keycloak uses the roles `rocket-admin` and `rocket-user`. Moving to the institutional provider changes only `OPENID_PROVIDER_URL`, `OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET` and the role names (or turn role management off).

## Allowed e-mail domains

`OAUTH_ALLOWED_DOMAINS` is a comma-separated list; `*` accepts every domain. The e-mail is lower-cased and its domain (`email.split("@")[-1]`) must equal one of the entries exactly: no subdomain wildcard, so write entries in lower case without spaces. Admins can also edit the list in **Admin Panel > Settings > General**; the change applies to the next login.

Other upstream defaults stay as they are: `OAUTH_EMAIL_CLAIM=email`, `OAUTH_USERNAME_CLAIM=name`, `OAUTH_MERGE_ACCOUNTS_BY_EMAIL=false`. The user ID is stored as `<provider>@<sub>`.

## Troubleshooting

| Symptom | Cause |
| --- | --- |
| Redirect error at the provider | The registered redirect URI differs from `OPENID_REDIRECT_URI` or `MICROSOFT_REDIRECT_URI` |
| Login refused without a provider message | The e-mail domain is not in `OAUTH_ALLOWED_DOMAINS`, or the token has no `email` claim |
| User stays on "pending" | No role in `OAUTH_ALLOWED_ROLES` or `OAUTH_ADMIN_ROLES` |
| PKCE error | `OAUTH_CODE_CHALLENGE_METHOD` must be `S256` |
| Login stopped working one day | The client secret expired; create a new one and update `.env` |
