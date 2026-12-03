# Verificação das variáveis de ambiente na Base_Version

Registro da conferência de cada variável de `web/.env.example` contra o código
da Base_Version (Open WebUI v0.6.5). Todos os caminhos são relativos a
`web/backend/open_webui/`.

## Variáveis de SSO

| Variável | Padrão no código | Onde é lida/usada | Observação |
| --- | --- | --- | --- |
| `OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET`, `OPENID_PROVIDER_URL` | vazio | `config.py` (registro do provedor `oidc`) | O provedor OIDC só é registrado se as três estiverem preenchidas. |
| `OAUTH_PROVIDER_NAME` | `SSO` | `config.py` | Texto do botão de login. |
| `OAUTH_SCOPES` | `openid email profile` | `config.py`, `client_kwargs["scope"]` | O escopo `email` é o que traz o e-mail. |
| `OPENID_REDIRECT_URI` | vazio | `config.py` | Deve coincidir com a Redirect_URI do provedor (`/oauth/oidc/callback`). |
| `OAUTH_CODE_CHALLENGE_METHOD` | `None` (sem PKCE) | `config.py` | Só `S256` é aceito; outro valor levanta exceção no registro. O exemplo fixa `S256`. |
| `OAUTH_ALLOWED_DOMAINS` | `*` | `config.py`; checado em `utils/oauth.py` | Lista separada por vírgula. `*` libera todos. |
| `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET`, `MICROSOFT_CLIENT_TENANT_ID` | vazio | `config.py` | Provedor `microsoft` só é registrado com as três. |
| `MICROSOFT_OAUTH_SCOPE` | `openid email profile` | `config.py` | |
| `MICROSOFT_REDIRECT_URI` | vazio | `config.py` | |
| `ENABLE_OAUTH_SIGNUP` | `False` | `config.py`; `utils/oauth.py` | Sem ele, usuário novo do SSO é rejeitado. O exemplo liga. |

## Claims, escopos e e-mail

- **E-mail:** `utils/oauth.py` lê o e-mail em `userinfo` pelo claim definido em
  `OAUTH_EMAIL_CLAIM` (padrão `email`). Se o `id_token` não traz o claim, chama
  `client.userinfo`. Sem e-mail, o login falha. Por isso `OAUTH_SCOPES` precisa
  conter `email` e o exemplo usa `openid email profile`.
- **Normalização:** o e-mail é convertido para minúsculas antes da checagem de
  domínio. A comparação é de igualdade exata do domínio (`email.split("@")[-1]`)
  contra cada item de `OAUTH_ALLOWED_DOMAINS`, sem curinga de subdomínio e sem
  normalizar caixa dos itens da lista. Os domínios da lista devem ser escritos
  em minúsculas e sem espaços (a lista é cortada por vírgula e aparada).
- **Identificador do usuário:** o `sub` do provedor, gravado como
  `<provedor>@<sub>`.
- **Outros claims (não definidos no exemplo, ficam no padrão):**
  `OAUTH_USERNAME_CLAIM=name`, `OAUTH_ROLES_CLAIM=roles`, grupos `groups`.
  O gerenciamento de papéis e grupos fica desligado.
- **Mesclagem por e-mail:** `OAUTH_MERGE_ACCOUNTS_BY_EMAIL` é `False` por
  padrão e não é alterada no exemplo.

## Acesso e identidade

| Variável | Padrão no código | Observação |
| --- | --- | --- |
| `ENABLE_SIGNUP` | `True` (com `WEBUI_AUTH` ligado) | `config.py`. O exemplo desliga. |
| `ENABLE_LOGIN_FORM` | `True` | `config.py`. O exemplo desliga. `routers/auths.py` só aceita cadastro por formulário se `ENABLE_SIGNUP` e `ENABLE_LOGIN_FORM` estiverem ligados. |
| `ENABLE_API_KEY` | `True` | `config.py`. |
| `WEBUI_NAME` | `Open WebUI` | `env.py`. **Atenção:** qualquer valor diferente de `Open WebUI` recebe o sufixo ` (Open WebUI)`. Com `WEBUI_NAME=Rocket` o nome vira `Rocket (Open WebUI)` na Base_Version. A remoção do sufixo é uma mudança de código à parte e deve ser registrada em `web/CHANGELOG.rocket.md`. |

## Variáveis que não existem na Base_Version

- `ENABLE_IP_ALLOWLIST` e `IP_ALLOWLIST_RANGES` não existem no código v0.6.5.
  São introduzidas pelo Rocket Web (middleware da tarefa 5.3, em
  `backend/open_webui/utils/rocket_ip_allowlist.py`, registrado em `main.py`).
  Veja `web/docs/ip-allowlist.md`.

## Telemetria

`SCARF_NO_ANALYTICS=true`, `DO_NOT_TRACK=true` e `ANONYMIZED_TELEMETRY=false`
permanecem como no upstream.

## Segredos

O `.env.example` contém apenas placeholders (`idp.example.com`,
`example.com`, `troque-este-segredo`). O `web/.gitignore` exclui `.env` e
`.env.*`, exceto `.env.example`.

## Rota de validação de chave e `API_KEY_ALLOWED_ENDPOINTS`

`GET /api/v1/rocket/key-status` (Key_Validation_Endpoint) é uma adição própria do Rocket Web.
Ela valida a chave por conta própria (cabeçalho `Authorization: Bearer sk-...`, sem cookies) e
não passa por `get_current_user`; por isso a restrição `ENABLE_API_KEY_ENDPOINT_RESTRICTIONS`
não a bloqueia e não é preciso listá-la em `API_KEY_ALLOWED_ENDPOINTS`. Quem ativar
`ENABLE_API_KEY_ENDPOINT_RESTRICTIONS=true` deve saber que as demais rotas só aceitam chave de API
se estiverem em `API_KEY_ALLOWED_ENDPOINTS`; se o administrador quiser listar esta rota ali
mesmo assim, o valor é `/api/v1/rocket/key-status`. Com `ENABLE_API_KEY=false`, a rota responde 401.
