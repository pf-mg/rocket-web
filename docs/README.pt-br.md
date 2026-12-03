# Rocket (web)

O Rocket é a interface web de chat e o portal de autenticação e de chaves de API pessoais do ecossistema Rocket. Este diretório (`web/`) contém o código dela. Internamente o projeto se chama Rocket_Web; na interface aparece somente "Rocket".

Powered by Open WebUI. O código parte de um fork do [Open WebUI](https://github.com/open-webui/open-webui) na tag `v0.6.5` (licença BSD-3-Clause). O texto original do README upstream continua em [`../README.md`](../README.md), abaixo do aviso inicial.

> Todos os valores deste documento são placeholders reservados (`idp.example.com`, `rocket.example.com`, `example.com`). Nenhum valor institucional entra no repositório.

## Índice

1. [Decisão de fork](#1-decisão-de-fork)
2. [Convenção de idioma](#2-convenção-de-idioma)
3. [Estrutura](#3-estrutura)
4. [Build](#4-build)
5. [Variáveis de ambiente](#5-variáveis-de-ambiente)
6. [SSO](#6-sso)
7. [Chave de API pessoal](#7-chave-de-api-pessoal)
8. [Manutenção de segurança](#8-manutenção-de-segurança)
9. [Lista local de termos institucionais](#9-lista-local-de-termos-institucionais)
10. [Perguntas em aberto](#10-perguntas-em-aberto)

## 1. Decisão de fork

- **Decisão:** o Rocket_Web é um fork (não um overlay) do Open WebUI na tag `v0.6.5`, importado para `web/`. Isso substitui o modelo anterior de overlay sobre a imagem oficial e os modos de branding `full|credit-only|upstream`.
- **Motivo:** a partir da `v0.6.6` o Open WebUI passa a ter uma cláusula de branding que restringe a troca de nome e logo a no máximo 50 usuários em uma janela de 30 dias. Esperam-se mais de 50 usuários. A `v0.6.5` e as anteriores seguem a BSD-3-Clause sem essa restrição. Fonte: <https://docs.openwebui.com/license/>.
- **Proibições:** nenhum código de versão `>= v0.6.6` e nenhum backport (cherry-pick) de commits posteriores à `v0.6.5`. Correções posteriores, inclusive de segurança, são reimplementadas de forma independente a partir da descrição do problema. O `scripts/provenance-check.py` falha se algum manifesto ou o `NOTICE` declarar versão `>= 0.6.6`.
- **Obrigações da BSD-3-Clause atendidas:** `web/LICENSE` inalterada, `web/NOTICE` com origem e modificações, crédito "Powered by Open WebUI" na interface, e nenhum uso do nome "Open WebUI" ou de seus contribuidores para endossar o Rocket. O `scripts/license-check.py` verifica a presença da linha de copyright upstream.
- **Branch de trabalho:** `rocket-web`.
- **Registro das modificações:** [`../CHANGELOG.rocket.md`](../CHANGELOG.rocket.md). Procedência: [`base-version.md`](base-version.md).
- **Mais detalhes:** a decisão também consta em `docs/DECISIONS.md` na raiz do repositório.

## 2. Convenção de idioma

Documentação e textos exibidos ao usuário ficam em pt-BR. Identificadores, comentários de código, mensagens de log de scripts e mensagens de commit ficam em inglês, alinhados ao código existente e ao upstream.

## 3. Estrutura

```
web/
├── LICENSE, NOTICE            licença BSD-3-Clause e atribuição ao upstream
├── CHANGELOG.rocket.md        modificações sobre a Base_Version
├── backend/                   backend FastAPI (upstream + adições próprias)
│   └── open_webui/routers/rocket_key.py   rota de validação de chave
├── src/, static/              frontend Svelte e ativos de marca
├── Dockerfile                 derivado do upstream, com rótulos de versão
├── scripts/                   build, verificações e auditorias
├── tests/                     unit, property e fixtures
└── docs/                      documentação (este arquivo, guias de SSO, contratos)
```

Documentos relacionados em `web/docs/`:

| Documento | Conteúdo |
|---|---|
| [`key-contract.md`](key-contract.md) | contrato de validação de chave usado pelo Pleiades |
| [`build-image.md`](build-image.md) | build local da imagem |
| [`version-record.md`](version-record.md) | versões testadas em conjunto e resultado das varreduras |
| [`dependency-exceptions.md`](dependency-exceptions.md) | exceções do Dependency_Audit |
| [`ip-allowlist.md`](ip-allowlist.md) | restrição opcional por IP |
| [`env-verification.md`](env-verification.md) | verificação das variáveis no código da Base_Version |
| `security-advisory-review.md` | levantamento de advisories posteriores à Base_Version |

Os arquivos `web/docs/*.md` que já existiam (por exemplo `CONTRIBUTING.md`, `SECURITY.md`, `apache.md`) vêm do upstream.

## 4. Build

A imagem é construída localmente na máquina do mantenedor, sem registry. A Stack usa a Local_Image_Tag no campo `image` do serviço.

```bash
web/scripts/build-image.sh
```

O script, em ordem:

1. roda `provenance-check.py`, `license-check.py` e `neutrality-scan.sh`; qualquer falha aborta o build;
2. calcula a tag `rocket-web:<versão>-owui0.6.5` (versão de `ROCKET_WEB_VERSION` ou de `web/VERSION`);
3. executa `docker build` com `ROCKET_WEB_VERSION` e `BASE_VERSION` como únicos `--build-arg` (nenhum segredo);
4. varre a imagem em busca de vulnerabilidades (`trivy`, quando instalado);
5. registra tag, digest e resultado em [`version-record.md`](version-record.md).

Detalhes: [`build-image.md`](build-image.md). A imagem expõe a porta 8080, mantém o volume de dados do upstream, roda como usuário não-root e vem com a telemetria desligada.

Para auditar dependências: `web/scripts/dependency-audit.sh` (`pip audit` e `npm audit`; relatório em `web/.audit-reports/`, fora do Git). Achados `high` ou `critical` sem exceção documentada em `dependency-exceptions.md` retornam código não-zero.

## 5. Variáveis de ambiente

Copie `web/.env.example` para `.env` e preencha. O `.env` real nunca vai para o Git. Todo valor institucional (domínio, URL, IP, realm, tenant, client ID, segredo, nome da instituição) vem de variável de ambiente em tempo de execução.

| Variável | Para que serve | Padrão no exemplo |
|---|---|---|
| `WEBUI_NAME` | nome exibido na interface | `Rocket` |
| `ENABLE_SIGNUP` | cadastro local | `false` |
| `ENABLE_LOGIN_FORM` | formulário de e-mail e senha | `false` |
| `ENABLE_OAUTH_SIGNUP` | cria a conta no primeiro login por SSO | `true` |
| `ENABLE_API_KEY` | chaves de API pessoais | `true` |
| `OAUTH_CLIENT_ID` | client ID do Rocket no provedor | placeholder |
| `OAUTH_CLIENT_SECRET` | segredo do client; só no `.env` local | placeholder |
| `OPENID_PROVIDER_URL` | URL de descoberta OIDC (`.well-known/openid-configuration`) | `https://idp.example.com/...` |
| `OAUTH_PROVIDER_NAME` | texto do botão de login | `SSO` |
| `OAUTH_SCOPES` | escopos pedidos | `openid email profile` |
| `OPENID_REDIRECT_URI` | Redirect_URI registrada no provedor | `https://rocket.example.com/oauth/oidc/callback` |
| `OAUTH_CODE_CHALLENGE_METHOD` | PKCE; único valor aceito é `S256` | `S256` |
| `OAUTH_ALLOWED_DOMAINS` | domínios de e-mail autorizados, separados por vírgula; `*` libera todos | `*` |
| `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET`, `MICROSOFT_CLIENT_TENANT_ID` | alternativa: provedor Microsoft nativo | vazio |
| `MICROSOFT_OAUTH_SCOPE`, `MICROSOFT_REDIRECT_URI` | escopos e retorno do fluxo Microsoft | `openid email profile`, `.../oauth/microsoft/callback` |
| `ENABLE_IP_ALLOWLIST`, `IP_ALLOWLIST_RANGES` | restrição opcional por IP no retorno do SSO | `false`, faixas CIDR de documentação |
| `OLLAMA_BASE_URL`, `OPENAI_API_BASE_URL`, `OPENAI_API_KEY` | backend de modelos (LiteLLM/Pleiades) | vazio ou local |
| `SCARF_NO_ANALYTICS`, `DO_NOT_TRACK`, `ANONYMIZED_TELEMETRY` | telemetria desligada | `true`, `true`, `false` |

O padrão de acesso é sem restrição de domínio e sem restrição de IP. Para restringir domínios, preencha `OAUTH_ALLOWED_DOMAINS` (por exemplo `example.com`) ou edite pelo painel de administração do Rocket. A restrição por IP pode ser aplicada no proxy reverso ou na rede, em vez do middleware opcional (ver [`ip-allowlist.md`](ip-allowlist.md)). O Pleiades pode ter sua própria allowlist como defesa em profundidade; isso é assunto da spec do Pleiades.

## 6. SSO

O Rocket entra somente por SSO, com um provedor OpenID Connect (OIDC) configurado só por variáveis de ambiente. O cadastro local fica desligado.

- **Provedor genérico (`oidc`):** funciona com Keycloak ou qualquer provedor OIDC. É o caminho recomendado.
- **Provedor Microsoft (`microsoft`):** suporte nativo do Entra ID, como alternativa.
- **MFA:** é aplicado pelo provedor de identidade, conforme a política da instituição. O Rocket não implementa segundo fator.
- **Client próprio:** o Rocket precisa de um OIDC_Client registrado só para ele, pelos administradores do provedor. Não se reutiliza o client de outra aplicação ou de outra unidade.
- **Redirect_URI:** `<URL pública>/oauth/oidc/callback` (genérico) ou `<URL pública>/oauth/microsoft/callback` (Microsoft).
- **Escopos:** `openid email profile`. O e-mail do usuário vem do escopo `email`.

Guias passo a passo, com o responsável por cada passo:

- [`sso-setup-keycloak.md`](sso-setup-keycloak.md)
- [`sso-setup-entra-id.md`](sso-setup-entra-id.md)
- [`sso-setup-generic-oidc.md`](sso-setup-generic-oidc.md)

Falhas de autenticação (token inválido, consentimento negado, domínio fora da lista) não criam sessão e mostram mensagem de erro.

## 7. Chave de API pessoal

1. Entre no Rocket por SSO.
2. Abra Configurações, Conta, Chaves de API.
3. Gere a chave (formato `sk-` seguido de identificador aleatório) e copie-a.
4. Cole a chave no Rocket_Desktop.

Cada usuário tem uma chave por vez; gerar uma nova substitui a anterior, e apagar a chave a invalida. O Pleiades valida a chave em `GET /api/v1/rocket/key-status`. O contrato completo está em [`key-contract.md`](key-contract.md).

## 8. Manutenção de segurança

**Risco:** a Base_Version `v0.6.5` é de abril de 2025. Vulnerabilidades corrigidas depois no upstream não estão neste fork e precisam ser avaliadas e corrigidas de forma própria.

Processo (Security_Maintenance_Process):

- **Fontes monitoradas:** avisos de segurança e notas de versão do Open WebUI, e o GitHub Advisory Database.
- **Levantamento:** `security-advisory-review.md` lista os advisories posteriores à Base_Version, com severidade, componente, aplicabilidade e status. Deve estar completo antes da primeira implantação para usuários.
- **Correção:** item aplicável exige Own_Fix, escrito sem copiar código de versão proibida, ou controle compensatório com responsável e prazo. Cada Own_Fix registra identificador do advisory, descrição, abordagem e o teste que o comprova.
- **Dependências:** `scripts/dependency-audit.sh` periodicamente e a cada build.
- **Imagem:** varredura da imagem no build, resultado no Version_Record.
- **Frequência, responsável e prazo por severidade:** definidos em `security-advisory-review.md`; o responsável e a frequência ainda são pergunta em aberto (seção 10).
- **Registro:** cada imagem construída entra em [`version-record.md`](version-record.md).

## 9. Lista local de termos institucionais

O Neutrality_Scan procura no repositório termos da instituição (nome, sigla, domínio, URL, IP, hostname, realm, tenant ID, client ID, e-mail institucional) e padrões de segredo. A lista de termos fica fora do Git. O repositório não traz nenhum termo real.

Para criar a lista:

1. Crie um arquivo de texto fora do repositório, por exemplo `~/.neutrality/terms.txt`.
2. Escreva um termo por linha, como texto literal (sem expressão regular). A comparação ignora maiúsculas e acentos. Linhas vazias e linhas iniciadas por `#` são ignoradas. Use `neutrality-terms.example.txt` (na raiz do repositório) como modelo de formato.
3. Aponte a variável de ambiente para o arquivo:

   ```bash
   export NEUTRALITY_TERMS_FILE="$HOME/.neutrality/terms.txt"
   ```

4. Rode `web/scripts/neutrality-scan.sh`. A saída mostra apenas `arquivo:linha regra`, nunca o termo encontrado. Código de saída `0` significa limpo; `1`, achados ou lista inválida; `2`, erro de configuração.

Sem a lista, o scanner roda só os padrões genéricos de segredo e avisa que a checagem de termos foi pulada. Nunca coloque a lista, nem uma cópia dela, dentro do repositório; o `.gitignore` exclui `neutrality-terms.txt` e os `.env` reais.

## 10. Perguntas em aberto

- O Rocket se integra ao Keycloak da instituição (novo OIDC_Client no realm institucional) ou diretamente ao Entra ID?
- Quem cria o OIDC_Client?
- Qual é a URL pública do Rocket e, portanto, a Redirect_URI?
- Os nomes exatos das variáveis OIDC foram verificados na Base_Version (ver [`env-verification.md`](env-verification.md)); confirmar se algo mudou na prática.
- `GET /api/v1/users/user/status` não existe na Base_Version; o Rocket usa a rota própria `GET /api/v1/rocket/key-status`. Confirmar que o Pleiades adota essa rota.
- A edição de `Allowed_Domains` no painel exige adição própria na Base_Version (rota administrativa do Rocket). Confirmar o comportamento final no painel.
- A IP_Allowlist fica no Rocket (middleware opcional) ou no proxy reverso?
- Quem é o responsável e qual é a frequência do Security_Maintenance_Process?
- Qual é o tempo máximo de vida do cache de validação de chave no Pleiades?
