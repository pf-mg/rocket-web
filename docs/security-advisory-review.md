# Security_Advisory_Review

Levantamento dos CVEs e dos GitHub Security Advisories do Open WebUI publicados depois da Base_Version (v0.6.5), com severidade, componente afetado, aplicabilidade à v0.6.5 e status. Cobre os Requisitos 5.11, 9.1, 9.2, 9.7 e 9.8.

- Data da consulta: 2026-12-03 (UTC).
- Fonte primária: API pública de advisories do repositório, `https://api.github.com/repos/open-webui/open-webui/security-advisories` (advisories publicados, 167 no total, um deles, GHSA-39wr-r5vm-3jxj, é de 2024 e aparece na seção 5 só por completude). Cada linha das tabelas aponta para a página do advisory em `https://github.com/open-webui/open-webui/security/advisories/<GHSA>`.
- Este documento só descreve problemas. Nenhum código corrigido de versões posteriores foi copiado ou consultado para a escrita das correções (ver `base-version.md`). Os resumos são os títulos originais dos advisories, em inglês.
- **Condição de saída (Requisito 9.2):** a revisão precisa estar fechada antes do primeiro deploy da Rocket_Web_Image para usuários. Os 87 itens aplicáveis estão fechados (Corrigido ou Removido, com teste de regressão); falta nomear o Responsável de Segurança (ver "Estado atual" e "Pendências").

## 1. Resumo

| Classe | Quantidade | Crítica | Alta | Média | Baixa |
| --- | --- | --- | --- | --- | --- |
| Aplicável à v0.6.5 (pelo intervalo afetado) | 87 (67 Corrigido, 20 Removido, 0 pendente) | 1 | 43 | 41 | 2 |
| Intervalo inclui a v0.6.5, mas o componente não existe no fork | 13 | 0 | 5 | 7 | 1 |
| Fora do intervalo afetado | 67 | 0 | 23 | 40 | 4 |

Critério de aplicabilidade:

1. O intervalo `vulnerable_version_range` do advisory contém a v0.6.5. Intervalos em aberto (`<= X`) indicam que o advisory não fixa o início, então a v0.6.5 entra.
2. O componente citado existe em ``. Quando o arquivo ou recurso não existe no fork, o item vai para "componente ausente". Essa checagem foi feita pela existência dos caminhos citados no advisory e é uma triagem, não uma prova.
3. "Confirmado no código" significa que o trecho do advisory foi comparado com o arquivo correspondente em ``. Os demais itens aplicáveis são "aplicável pelo intervalo" e a confirmação por teste ocorre na tarefa 9.2.

Os intervalos vêm dos próprios advisories e podem estar imprecisos. A versão corrigida citada em cada advisory não foi usada como fonte de código.

## 2. Itens prioritários

### 2.1 GHSA-rq84-p6rr-vf89 (CVE-2026-70482): troca de token OAuth e verificação de audiência (Requisito 5.11)

Fonte: [advisory](https://github.com/open-webui/open-webui/security/advisories/GHSA-rq84-p6rr-vf89), severidade alta (CVSS 8.1), intervalo afetado `>= 0.8.0, < 0.11.0`.

**Problema descrito pelo advisory.** O endpoint `POST /api/v1/auths/oauth/{provider}/token/exchange` recebe um access token do provedor e o valida só com uma chamada ao `userinfo`. O `userinfo` informa que o token é válido, mas não para qual cliente OAuth ele foi emitido. Quem tiver um token emitido para qualquer outro cliente do mesmo provedor consegue uma sessão como o dono do token. O endpoint só existe com `ENABLE_OAUTH_TOKEN_EXCHANGE=True` (desligado por padrão). O advisory afirma que o callback OAuth padrão não é afetado.

**Avaliação contra a v0.6.5 e `authlib==1.4.1`.**

| Verificação | Evidência em `` | Resultado |
| --- | --- | --- |
| O endpoint de troca de token existe? | Busca por `token/exchange`, `token_exchange` e `ENABLE_OAUTH_TOKEN_EXCHANGE` em `backend/open_webui/**/*.py` não encontrou nada. As rotas OAuth de `routers/auths.py` e o callback `/oauth/{provider}/callback` (em `main.py`) não aceitam token do provedor entregue pelo chamador. | Ausente. O vetor descrito não existe. |
| Como o token é obtido no fluxo existente? | `utils/oauth.py`, `OAuthManager.handle_callback` (linha 235): `token = await client.authorize_access_token(request)`. É a troca de `code` por token com `client_id` e `client_secret` do Rocket Web, registrados em `config.py` (função `oidc_oauth_register`, linhas 614 a 637). | O token é obtido por Authorization Code, autenticado pelo segredo do cliente, e fica preso ao cliente do Rocket Web. |
| O `id_token` tem a audiência verificada? | `config.py` registra o cliente OIDC com `server_metadata_url=OPENID_PROVIDER_URL` e `client_id=OAUTH_CLIENT_ID`. O `authorize_access_token` do `authlib` 1.4.1 (`authlib.integrations.starlette_client`) lê o `id_token`, carrega o JWKS da discovery e chama `parse_id_token`, que valida assinatura, `iss`, `aud` (deve conter o `client_id` configurado), `exp`, `iat`, `nonce` e `at_hash`. Nada em `oauth.py` desliga isso: não há `claims_options` customizado, `verify=False` ou `leeway` alterado. | Audiência verificada pela biblioteca, com a ressalva abaixo. |
| Há caminho que usa token sem o `id_token`? | Se o provedor não devolver `id_token`, o `authlib` não valida audiência. Nesse caso `handle_callback` cai para `client.userinfo(token=token)`. O token ainda vem da troca autenticada por segredo, então não há injeção por chamador externo. | Risco residual baixo. A configuração do Rocket Web exige o escopo `openid` (ver guias de SSO). |
| PKCE | `config.py` aplica `code_challenge_method=S256` quando `OAUTH_CODE_CHALLENGE_METHOD` está definido. | Reduz o risco de interceptação do `code`. |

**Pontos que o `authlib` não cobre e que o Rocket Web precisa cuidar:**

- O `authlib` 1.4.1 valida o `aud` do `id_token`, mas o `OAuthManager` usa `token.get("userinfo")` e depois `client.userinfo(...)`. As claims `sub` e `email` não passam por nenhuma checagem extra de emissor. A defesa depende de `OPENID_PROVIDER_URL` apontar para o emissor correto. Registrar essa URL como dado de implantação e conferi-la no guia de SSO.
- Provedores multi-tenant (Microsoft Entra ID no endpoint `common`) têm `iss` variável. O guia de Entra ID deve exigir o `tenant_id` específico.
- O `authlib==1.4.1` tem advisories próprios. Eles entram no Dependency_Audit (seção 7), não neste levantamento do Open WebUI.

**Conclusão:** GHSA-rq84-p6rr-vf89 **não se aplica** à v0.6.5. O endpoint vulnerável não existe e o fluxo `authorize_access_token` existente valida a audiência do `id_token` por meio do `authlib`. A condição passa a ser invariante do fork: o Rocket Web **não deve** adicionar endpoint de troca de token do provedor. Se um dia adicionar, deve verificar para qual cliente o token foi emitido. Isso fica como regra de revisão de código do Security_Maintenance_Process.

Itens correlatos do mesmo grupo de OAuth:

- [GHSA-4qg5-cxx4-g927](https://github.com/open-webui/open-webui/security/advisories/GHSA-4qg5-cxx4-g927) (média, 6.5): usuário fora da lista de domínios entra pelo endpoint de troca de token. Intervalo `>= 0.8.0, < 0.9.0`. Não se aplica, pelo mesmo motivo (endpoint ausente). O callback da v0.6.5 aplica `OAUTH_ALLOWED_DOMAINS` (`oauth.py`, `handle_callback`, verificação de `OAUTH_ALLOWED_DOMAINS`).
- GHSA-24c9-2m8q-qhmh, GHSA-226f-f24g-524w e GHSA-3wgj-c2hg-vm6q: problemas de imagem de perfil do callback OAuth. **Aplicáveis e confirmados no código** (seção 3).
- GHSA-h3ww-q6xx-w7x3: corrida do primeiro usuário em LDAP e OAuth, que permite várias contas de administrador. `get_user_role` da v0.6.5 concede `admin` quando `Users.get_num_users() == 0`, sem trava. Aplicável.

## 3. Itens aplicáveis à v0.6.5

Estado em 2026-12-08 (tarefa 15.3 da spec `rocket-web-hardening`): os 87 itens têm status **Corrigido** (67) ou **Removido** (20), cada um com o teste de regressão citado na coluna Status. Os controles compensatórios C1 a C5, que valiam antes das correções, foram retirados.

Vocabulário dos status:

- **Removido (recurso):** o recurso afetado saiu do fork (canais, ferramentas e funções, execução de código, Ollama, conexões diretas, LDAP). Os testes `test_removed_*` verificam a ausência (404).
- **Corrigido (tarefa, teste):** correção própria (Own_Fix) escrita a partir da descrição do advisory, com o teste que cobre o caso.
- **Corrigido (endurecimento preventivo):** o caminho descrito no advisory não existe ou não era explorável na v0.6.5 (por exemplo GHSA-j2c8 com o Starlette 1.10, GHSA-26g9, GHSA-vrhc, GHSA-wch8, GHSA-vvxm, GHSA-jwf8 e GHSA-hcwp, que não têm prévia de Office na base). O código foi endurecido de qualquer forma e há um teste que impede a volta do problema.
- **Corrigido (9.2) · confirmado no código:** o item da seção 3.1 foi comparado com o código da v0.6.5 antes da correção.

### 3.1 Confirmados no código

| Advisory | Observação na v0.6.5 |
| --- | --- |
| GHSA-2r4p-jpmg-48f4 | `routers/auths.py`, `ldap_auth` (linhas 167 a 254): a senha do formulário vai direto ao `bind` do LDAP, sem teste de senha vazia. |
| GHSA-4v7r-f4w8-8972 | `retrieval/web/utils.py`, `validate_url` (linha 45): o bloqueio de endereços locais depende só de `ENABLE_RAG_LOCAL_WEB_FETCH`. |
| GHSA-24c9-2m8q-qhmh | `backend/open_webui/utils/oauth.py`, `handle_callback`: a URL da imagem vinda do provedor é baixada sem validação de destino, com o token de acesso no cabeçalho. |
| GHSA-57q6-fvp4-pqmm | Não verificado em código; confirmar na tarefa 9.2. |
| GHSA-8jjp-r2w2-4v22 | `main.py`, `POST /api/tasks/stop/{task_id}` (linha 1221): exige apenas usuário verificado e não confere o dono da tarefa. |
| GHSA-3wgj-c2hg-vm6q | `oauth.py`: o tipo MIME da imagem é deduzido da extensão da URL e o conteúdo é gravado como data URI em `profile_image_url`, sem filtrar SVG. |
| GHSA-226f-f24g-524w | Mesmo trecho de `oauth.py`: o download da imagem segue redirecionamentos sem revalidar o destino. |
| GHSA-j2c8-v969-8r5c | `main.py` linha 1501: o diretório de cache é servido por `StaticFiles` em `/cache`; o caso de prefixo irmão precisa de teste. |

### 3.2 Lista completa de itens aplicáveis (87)

| Advisory | CVE | Severidade (CVSS) | Componente | Intervalo afetado | Resumo | Status |
| --- | --- | --- | --- | --- | --- | --- |
| [GHSA-2r4p-jpmg-48f4](https://github.com/open-webui/open-webui/security/advisories/GHSA-2r4p-jpmg-48f4) | CVE-2026-44551 | Crítica (9.1) | `routers/auths.py` | `<=0.8.12` | LDAP Empty Password Authentication Bypass | Removido (LDAP removido, tarefa 6.6) |
| [GHSA-9f4f-jv96-8766](https://github.com/open-webui/open-webui/security/advisories/GHSA-9f4f-jv96-8766) | CVE-2025-46719 | Alta | `ui/chat/Messages/Markdown/MarkdownTokens.svelte` | `0.6.5` | Stored XSS via unescaped markdown token in MarkdownTokens.svelte leading to full account takeover and RCE via functions | Corrigido (13.2, markdown-components.test.mjs::renderHtmlToken never returns unsanitized html; sanitize.property.test.mjs, Propriedade 2) |
| [GHSA-cm35-v4vp-5xvx](https://github.com/open-webui/open-webui/security/advisories/GHSA-cm35-v4vp-5xvx) | CVE-2025-64496 | Alta (7.3) | ver resumo | `<= v0.6.34` | External Model Server (Direct Connections) Code Injection via SSE Events | Removido (conexões diretas, 6.5; test_removed_direct_connections.py) |
| [GHSA-w7xj-8fx7-wfch](https://github.com/open-webui/open-webui/security/advisories/GHSA-w7xj-8fx7-wfch) | CVE-2025-64495 | Alta (8.7) | `ui/common/RichTextInput.svelte` | `<= 0.6.34` | Stored DOM XSS via prompts when 'Insert Prompt as Rich Text' is enabled resulting in ATO/RCE | Corrigido (13.2, markdown-components.test.mjs::sanitizeEditorContent strips script from rich text) |
| [GHSA-c6xv-rcvw-v685](https://github.com/open-webui/open-webui/security/advisories/GHSA-c6xv-rcvw-v685) | CVE-2025-65958 | Alta (8.5) | `routers/retrieval.py` | `<=0.6.36` | Server-Side Request Forgery (SSRF) via Arbitrary URL Processing in /api/v1/retrieval/process/web | Corrigido (9.2, `rocket_safe_fetch`) |
| [GHSA-vjm7-m4xh-7wrc](https://github.com/open-webui/open-webui/security/advisories/GHSA-vjm7-m4xh-7wrc) | CVE-2026-26193 | Alta (7.3) | `ui/chat/Messages/ResponseMessage.svelte` | `<= 0.6.43` | Stored XSS via iFrame embeds in response messages | Corrigido (13.2, markdown-components.test.mjs::embedSandbox never allows same origin, every iframe uses a sandbox without allow-same-origin) |
| [GHSA-xc8p-9rr6-97r2](https://github.com/open-webui/open-webui/security/advisories/GHSA-xc8p-9rr6-97r2) | CVE-2026-26192 | Alta (7.3) | ver resumo | `<=0.6.43` | Stored XSS via iFrame in citations model | Corrigido (13.2, markdown-components.test.mjs::embedSandbox never allows same origin; `srcdoc` de citação sanitizado) |
| [GHSA-jjp7-g2jw-wh3j](https://github.com/open-webui/open-webui/security/advisories/GHSA-jjp7-g2jw-wh3j) | CVE-2026-28788 | Alta (7.1) | `routers/retrieval.py` | `<=0.8.5` | process_files_batch() endpoint missing ownership check, allows unauthorized file overwrite | Corrigido (10.2, test_acl_cross_user_property::retrieval) |
| [GHSA-7429-hxcv-268m](https://github.com/open-webui/open-webui/security/advisories/GHSA-7429-hxcv-268m) | CVE-2026-34222 | Alta (7.7) | `routers/tools.py` | `<0.8.11` | Broken Access Control in Open WebUI Tool Valves | Removido (ferramentas, 6.2; test_removed_tools_functions.py) |
| [GHSA-gf5m-wcrh-7928](https://github.com/open-webui/open-webui/security/advisories/GHSA-gf5m-wcrh-7928) | CVE-2026-44721 | Alta (7.3) | `ui/chat/Placeholder.svelte` | `<= 0.8.12` | Stored XSS via Model Description | Corrigido (13.3, html-sinks.test.mjs::renderMarkdownHtml converts first, then sanitizes) |
| [GHSA-7r82-qhg4-6wvj](https://github.com/open-webui/open-webui/security/advisories/GHSA-7r82-qhg4-6wvj) | CVE-2026-44554 | Alta (8.1) | `routers/retrieval.py` | `<=0.8.12` | Knowledge Base Destruction and RAG Poisoning via Unauthorized Collection Overwrite | Corrigido (10.2, test_acl_cross_user_property::retrieval) |
| [GHSA-9vvh-qmjx-p4q8](https://github.com/open-webui/open-webui/security/advisories/GHSA-9vvh-qmjx-p4q8) | CVE-2026-44555 | Alta (7.6) | `routers/models.py` | `<=0.8.12` | Base Model Routing Bypasses Access Control via Model Chaining | Corrigido (10.4, test_completion_allowed_iff_every_link_accessible; `model_chain_accessible` em todos os canais de completion) |
| [GHSA-hp5m-24vp-vq2q](https://github.com/open-webui/open-webui/security/advisories/GHSA-hp5m-24vp-vq2q) | CVE-2026-44556 | Alta (7.1) | ver resumo | `<=0.8.12` | responses passthrough endpoint lacks access control authorization | Corrigido (10.4, test_ghsa_hp5m_openai_passthrough_requires_accessible_model; o passthrough exige modelo registrado e cadeia legível para não-admin) |
| [GHSA-j3fw-wc48-29g3](https://github.com/open-webui/open-webui/security/advisories/GHSA-j3fw-wc48-29g3) | CVE-2026-44565 | Alta (8.1) | ver resumo | `<=0.6.9` | KL-CAN-2024-005: Open WebUI Arbitrary File Write, Delete via Path Traversal | Corrigido (Own_Fix, 2026-12-04; test_own_fixes.py, nomes de arquivo e contenção de caminho de pipelines) |
| [GHSA-jwf8-pv5p-vhmc](https://github.com/open-webui/open-webui/security/advisories/GHSA-jwf8-pv5p-vhmc) | CVE-2026-44549 | Alta (7.3) | `ui/common/FileItemModal.svelte` | `<= 0.7.2` | Stored XSS in excel file preview | Corrigido (endurecimento preventivo: a base não tem prévia de Excel com `{@html}`; html-sinks.test.mjs::every {@html} in src/ is sanitized or allowlisted) |
| [GHSA-jxwr-g6r6-j3fx](https://github.com/open-webui/open-webui/security/advisories/GHSA-jxwr-g6r6-j3fx) | CVE-2026-44569 | Alta (7.1) | `routers/channels.py` | `<= 0.6.18` | Insecure Message Access Breaks Authorization | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| [GHSA-hmjq-crxp-7rjw](https://github.com/open-webui/open-webui/security/advisories/GHSA-hmjq-crxp-7rjw) | CVE-2026-44570 | Alta (8.3) | ver resumo | `< 0.6.19` | Inconsistent authorization controls within memories API | Corrigido (10.5, test_other_users_object_gets_403_or_404[memories]; memórias: rotas só do chamador; update e delete de memória alheia dão 404/False sem tocar a coleção vetorial) |
| [GHSA-3856-3vxq-m6fc](https://github.com/open-webui/open-webui/security/advisories/GHSA-3856-3vxq-m6fc) | CVE-2026-45314 | Alta | ver resumo | `<= 0.9.2` | XSS via SVG in /api/v1/channels/webhooks/{webhook_id}/profile/image | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| [GHSA-m8f9-9whg-f4xr](https://github.com/open-webui/open-webui/security/advisories/GHSA-m8f9-9whg-f4xr) | CVE-2026-45315 | Alta (8.7) | `routers/audio.py` | `<= 0.9.2` | Stored XSS via attacker-controlled file extension in /api/v1/audio/transcriptions | Corrigido (12.3, test_ghsa_m8f9_audio_extension_comes_from_fixed_list) |
| [GHSA-4v7r-f4w8-8972](https://github.com/open-webui/open-webui/security/advisories/GHSA-4v7r-f4w8-8972) | CVE-2026-45331 | Alta (8.5) | `retrieval/web/utils.py` | `<= 0.8.12` | Full SSRF Vulnerability in the RAG Web Search Feature | Corrigido (9.2, `rocket_safe_fetch`) · confirmado no código |
| [GHSA-24c9-2m8q-qhmh](https://github.com/open-webui/open-webui/security/advisories/GHSA-24c9-2m8q-qhmh) | CVE-2026-45338 | Alta (7.7) | `utils/oauth.py` | `<= 0.8.12` | SSRF via OAuth Profile Picture URL in _process_picture_url (oauth.py) | Corrigido (9.2, test_own_fixes.py::test_redirect_to_internal_host_is_refused_and_never_fetched, test_oauth_callback_uses_fixed_picture_pipeline) · confirmado no código |
| [GHSA-gfm2-xm6c-37qc](https://github.com/open-webui/open-webui/security/advisories/GHSA-gfm2-xm6c-37qc) | CVE-2026-45349 | Alta (7.1) | `main.py` | `<= 0.8.12` | Broken Access Control for Completions API | Corrigido (10.4, test_completion_allowed_iff_every_link_accessible[api-chat]; cadeia conferida em `/api/chat/completions`) |
| [GHSA-4pcg-253r-rf9w](https://github.com/open-webui/open-webui/security/advisories/GHSA-4pcg-253r-rf9w) | CVE-2026-45350 | Alta (7.1) | `main.py` | `<= 0.8.5` | Chat completion API allows tool restrictions to be bypassed | Removido (ferramentas, 6.2) e corrigido (10.4; `tool_ids` ignorado, cadeia de modelos conferida) |
| [GHSA-p4fx-23fq-jfg6](https://github.com/open-webui/open-webui/security/advisories/GHSA-p4fx-23fq-jfg6) | CVE-2026-45395 | Alta (7.2) | `routers/tools.py` | `< 0.9.5` | Missing `workspace.tools` Authorization Check on Tool Update Endpoint Allows Privilege Escalation to Code Execution | Removido (ferramentas, 6.2; test_removed_tools_functions.py) |
| [GHSA-4g37-7p2c-38r9](https://github.com/open-webui/open-webui/security/advisories/GHSA-4g37-7p2c-38r9) | CVE-2026-45398 | Alta (7.5) | `routers/retrieval.py` | `<= 0.9.4` | IDOR: Retrieval API Bypasses Knowledge Base Access Controls | Corrigido (10.2, test_acl_cross_user_property::retrieval) |
| [GHSA-8jjp-r2w2-4v22](https://github.com/open-webui/open-webui/security/advisories/GHSA-8jjp-r2w2-4v22) | CVE-2026-45399 | Alta (7.1) | `main.py` | `<= 0.8.12` | Low-privilege authenticated users can enumerate and stop global background tasks, causing system-wide chat disruption | Corrigido (tarefa 9.2 anterior, test_own_fixes.py::test_stop_and_list_endpoints_enforce_ownership) · confirmado no código |
| [GHSA-8w7q-q5jp-jvgx](https://github.com/open-webui/open-webui/security/advisories/GHSA-8w7q-q5jp-jvgx) | CVE-2026-45400 | Alta (8.5) | ver resumo | `<= 0.9.4` | Server-Side Request Forgery (SSRF) bypass in `validate_url` | Corrigido (9.2, `rocket_safe_fetch`) |
| [GHSA-rh5x-h6pp-cjj6](https://github.com/open-webui/open-webui/security/advisories/GHSA-rh5x-h6pp-cjj6) | CVE-2026-45401 | Alta (8.5) | `retrieval/web/utils.py` | `<= 0.9.4` | SSRF Bypass via HTTP Redirect Following in Web-Fetch and Image-Load Endpoints (not addressed by CVE-2025-65958) | Corrigido (9.2, `rocket_safe_fetch`) |
| [GHSA-3wgj-c2hg-vm6q](https://github.com/open-webui/open-webui/security/advisories/GHSA-3wgj-c2hg-vm6q) | CVE-2026-56398 | Alta (7.3) | `utils/oauth.py` | `<= 0.9.4` | Stored XSS via OAuth picture claim stored as SVG data URI in profile_image_url | Corrigido (tarefa 9.2 anterior, test_own_fixes.py::test_svg_html_empty_and_oversized_are_rejected) · confirmado no código |
| [GHSA-r472-mw7m-967f](https://github.com/open-webui/open-webui/security/advisories/GHSA-r472-mw7m-967f) | CVE-2026-45402 | Alta (8.1) | `routers/folders.py` | `<= 0.9.4` | Cross-User File Access via Unchecked file_id in Folder Knowledge and Knowledge-Base Attach Endpoints | Corrigido (10.3, test_ghsa_r472_knowledge_create_drops_unreadable_file_ids; `file_ids_accessible` em create, update, file/add e batch; a v0.6.5 não tem anexo de arquivo em pasta) |
| [GHSA-cqp4-qqvg-3787](https://github.com/open-webui/open-webui/security/advisories/GHSA-cqp4-qqvg-3787) | CVE-2026-45665 | Alta (8.1) | `ui/common/Banner.svelte` | `<=0.7.2` | Stored XSS in Banner Component via Improper Sanitization Order | Corrigido (13.3, html-sinks.test.mjs::renderMarkdownHtml converts first, then sanitizes) |
| [GHSA-26g9-27vm-x3q8](https://github.com/open-webui/open-webui/security/advisories/GHSA-26g9-27vm-x3q8) | CVE-2026-45671 | Alta (8.0) | `routers/files.py` | `<= 0.8.12` | shared-chat branch ignores access_type, allowing unauthorized file deletion | Corrigido (endurecimento preventivo: o ramo de chat compartilhado não existe na v0.6.5; test_ghsa_26g9_vrhc_guard_unrelated_user_has_no_file_access) |
| [GHSA-482j-2pq6-q5w4](https://github.com/open-webui/open-webui/security/advisories/GHSA-482j-2pq6-q5w4) | CVE-2026-45672 | Alta (8.8) | `routers/utils.py` | `<= 0.8.11` | Jupyter code execution works despite `ENABLE_CODE_EXECUTION=false` — feature gate bypassed | Removido (execução de código, 6.3; test_removed_code_execution.py) |
| [GHSA-h3ww-q6xx-w7x3](https://github.com/open-webui/open-webui/security/advisories/GHSA-h3ww-q6xx-w7x3) | CVE-2026-45675 | Alta (8.1) | ver resumo | `<= 0.8.12` | LDAP and OAuth First-User Race Condition Allows Multiple Admin Accounts | Corrigido (11.3, test_advisories_backend::test_ghsa_h3ww_*) |
| [GHSA-3vv5-8xxp-4f55](https://github.com/open-webui/open-webui/security/advisories/GHSA-3vv5-8xxp-4f55) | CVE-2026-54007 | Alta | `ui/chat/Chat.svelte` | `<= 0.9.5` | Cross-origin postMessage confirmation bypass via action:submit | Corrigido (13.3, advisories.test.mjs::GHSA-3vv5 guard: postMessage handler ignores other origins; GHSA-3vv5: action:submit and input:prompt:submit need user confirmation) |
| [GHSA-226f-f24g-524w](https://github.com/open-webui/open-webui/security/advisories/GHSA-226f-f24g-524w) | CVE-2026-54008 | Alta (8.5) | `utils/oauth.py` | `<= 0.9.5` | Redirect-Bypass SSRF in OAuth `_process_picture_url` (incomplete-fix sibling of CVE-2026-45401) | Corrigido (tarefa 9.2 anterior, test_own_fixes.py::test_redirect_to_internal_host_is_refused_and_never_fetched, test_redirect_loop_is_bounded) · confirmado no código |
| [GHSA-vrhc-3fr6-pc3c](https://github.com/open-webui/open-webui/security/advisories/GHSA-vrhc-3fr6-pc3c) | CVE-2026-54010 | Alta (8.3) | `main.py` | `<= 0.9.5` | Forged chat-file link allows cross-user file read and deletion | Corrigido (endurecimento preventivo: o vínculo arquivo-chat não existe na v0.6.5; test_ghsa_26g9_vrhc_guard_unrelated_user_has_no_file_access) |
| [GHSA-v8qj-hxv7-mgvv](https://github.com/open-webui/open-webui/security/advisories/GHSA-v8qj-hxv7-mgvv) | CVE-2026-54011 | Alta (8.7) | `src/lib/utils/index.ts` | `<= 0.9.5` | Stored XSS in Mermaid Markdown Preview | Corrigido (13.3, advisories.test.mjs::GHSA-v8qj: mermaid runs with securityLevel strict and its SVG is shown as an image) |
| [GHSA-vjqm-6gcc-62cr](https://github.com/open-webui/open-webui/security/advisories/GHSA-vjqm-6gcc-62cr) | CVE-2026-54012 | Alta (7.1) | `models/models.py` | `<= 0.9.5` | Forged model meta.knowledge allows cross-user file read and deletion | Corrigido (10.4, test_ghsa_vjqm_forged_model_knowledge_is_filtered_on_create; `meta.knowledge` filtrado na criação, na atualização e na execução pelo dono do modelo) |
| [GHSA-v2qm-5wxj-qhj7](https://github.com/open-webui/open-webui/security/advisories/GHSA-v2qm-5wxj-qhj7) | CVE-2026-54013 | Alta (7.6) | `models/models.py` | `<= 0.9.5` | Stored XSS to Account Takeover via Model Profile Images in Open WebUI | Corrigido (11.4 e 13.3, test_ghsa_v2qm_model_profile_image_rejects_executable_and_external_urls, test_profile_image.py; advisories.test.mjs::GHSA-j6w6 / GHSA-v2qm) |
| [GHSA-jrfp-m64g-pcwv](https://github.com/open-webui/open-webui/security/advisories/GHSA-jrfp-m64g-pcwv) | CVE-2026-54018 | Alta (7.7) | ver resumo | `<=0.9.5` | SSRF Protection Bypass in Playwright Web Loader via HTTP Redirects | Corrigido (9.2, `rocket_safe_fetch`) |
| [GHSA-4r2p-27mh-5m22](https://github.com/open-webui/open-webui/security/advisories/GHSA-4r2p-27mh-5m22) | CVE-2026-59214 | Alta (7.3) | ver resumo | `< 0.10.0` | Same-origin Pyodide code execution allows server-side RCE via a shared chat | Removido (Pyodide e execução de código, 6.3 e 7.2; test_removed_code_execution.py, removed-packages.test.mjs) |
| [GHSA-74h3-cxq7-vc5q](https://github.com/open-webui/open-webui/security/advisories/GHSA-74h3-cxq7-vc5q) | CVE-2026-59216 | Alta (7.7) | `socket/main.py` | `< 0.10.0 ` | Cross-user code-interpreter and tool execution via unvalidated Socket.IO event-caller session_id | Corrigido (12.4, test_ghsa_74h3_foreign_session_id_in_chat_body_is_ignored, test_ghsa_74h3_own_session_id_still_receives_events) |
| [GHSA-34r3-9m95-vq73](https://github.com/open-webui/open-webui/security/advisories/GHSA-34r3-9m95-vq73) | CVE-2026-87999 | Alta (7.1) | `retrieval/web/utils.py` | `< 0.11.1` | Any authenticated user can reach the Azure platform channel via server-side web fetch | Corrigido (9.2, `rocket_safe_fetch`) |
| [GHSA-8gh5-qqh8-hq3x](https://github.com/open-webui/open-webui/security/advisories/GHSA-8gh5-qqh8-hq3x) | CVE-2025-46571 | Média | `routers/files.py` | `0.6.5` | Limited stored XSS vila uploaded html file | Corrigido (10.2, test_ghsa_8gh5_uploaded_html_and_svg_are_not_served_inline) |
| [GHSA-26gm-93rw-cchf](https://github.com/open-webui/open-webui/security/advisories/GHSA-26gm-93rw-cchf) | CVE-2026-29070 | Média (5.4) | `routers/knowledge.py` | `<=0.8.5` | Unauthorized deletion of knowledge files | Corrigido (10.3, test_ghsa_26gm_*; remover da base só apaga o arquivo se o chamador tem escrita nele) |
| [GHSA-vvxm-vxmr-624h](https://github.com/open-webui/open-webui/security/advisories/GHSA-vvxm-vxmr-624h) | CVE-2026-28786 | Média (4.3) | `routers/audio.py` | `<=0.8.5` | Path Traversal (CWE-22) in `POST /api/v1/audio/transcriptions` | Corrigido (12.3, endurecimento: a travessia de diretório não era alcançável na v0.6.5, mas a extensão vinha do cliente; test_ghsa_vvxm_audio_path_has_no_client_controlled_segments) |
| [GHSA-hr43-rjmr-7wmm](https://github.com/open-webui/open-webui/security/advisories/GHSA-hr43-rjmr-7wmm) | CVE-2026-44550 | Média (5.0) | `models/folders.py` | `<=0.8.12` | Mass Assignment via Pydantic extra='allow' Allows Creating Folders in Other Users' Accounts | Corrigido (10.5, test_ghsa_hr43_folder_form_ignores_extra_fields; `FolderForm` com `extra="ignore"`) |
| [GHSA-6c2x-gcp3-gp73](https://github.com/open-webui/open-webui/security/advisories/GHSA-6c2x-gcp3-gp73) | CVE-2026-44557 | Média (4.3) | `routers/retrieval.py` | `<=0.8.12` | Global Knowledge Base Enumeration via knowledge-bases Meta-Collection | Corrigido (10.2, test_acl_cross_user_property::retrieval) |
| [GHSA-7rjh-px4v-5w55](https://github.com/open-webui/open-webui/security/advisories/GHSA-7rjh-px4v-5w55) | CVE-2026-44558 | Média (5.4) | `routers/channels.py` | `<=0.8.12` | Channel Access Grants Bypass filter_allowed_access_grants | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| [GHSA-c7wp-3qh5-55pv](https://github.com/open-webui/open-webui/security/advisories/GHSA-c7wp-3qh5-55pv) | CVE-2026-44559 | Média (4.3) | `routers/channels.py` | `<=0.8.12` | Missing Access Check on Channel Members Endpoint for Standard Channels | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| [GHSA-h36f-rqpx-j5wx](https://github.com/open-webui/open-webui/security/advisories/GHSA-h36f-rqpx-j5wx) | CVE-2026-44560 | Média (6.5) | `retrieval/utils.py` | `<=0.8.12` | Unauthorized File and Knowledge Base Content Access via RAG Vector Search | Corrigido (10.2, test_acl_cross_user_property::retrieval) |
| [GHSA-hmgr-67hw-j2cq](https://github.com/open-webui/open-webui/security/advisories/GHSA-hmgr-67hw-j2cq) | CVE-2026-44561 | Média (5.4) | `models/channels.py` | `<=0.8.12` | Deactivated Channel Members Retain Full Access to Group/DM Channels | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| [GHSA-mqq6-cqcx-38vg](https://github.com/open-webui/open-webui/security/advisories/GHSA-mqq6-cqcx-38vg) | CVE-2026-44562 | Média (6.5) | `routers/models.py` | `<=0.8.12` | Model Import Overwrites Any Model Without Ownership Check | Corrigido (10.4, test_other_users_object_gets_403_or_404[models]; `POST /models/create` sobre modelo existente exige escrita) |
| [GHSA-rcvp-6fgw-c7fh](https://github.com/open-webui/open-webui/security/advisories/GHSA-rcvp-6fgw-c7fh) | CVE-2026-44563 | Média (5.4) | `routers/ollama.py` | `<=0.8.12` | Ollama Model Access Control Bypass via /api/generate, /api/embed, /api/embeddings, and /api/show | Removido (Ollama, 6.4; test_removed_ollama.py) |
| [GHSA-82r6-c5jm-f3mw](https://github.com/open-webui/open-webui/security/advisories/GHSA-82r6-c5jm-f3mw) | — | Média (5.0) | ver resumo | `<=0.6.26` | Full SSRF with user role on endpoint /api/v1/retrieval/process/web via location redirect | Corrigido (9.2, `rocket_safe_fetch`) |
| [GHSA-fq3v-xjjx-95rc](https://github.com/open-webui/open-webui/security/advisories/GHSA-fq3v-xjjx-95rc) | CVE-2026-44568 | Média (4.8) | `ui/layout/Overlay/AccountPending.svelte` | `<= 0.8.12` | Stored XSS in Pending User Overlay via Incorrect DOMPurify Application Order | Corrigido (13.3, endurecimento: `AccountPending.svelte` não tem mais `{@html}`; html-sinks.test.mjs::every {@html} in src/ is sanitized or allowlisted) |
| [GHSA-jgj3-r8hr-9pjw](https://github.com/open-webui/open-webui/security/advisories/GHSA-jgj3-r8hr-9pjw) | CVE-2026-44571 | Média (6.5) | `routers/channels.py` | `<= 0.8.5` | Improper Authorization in Standard Channels Allows Message Updates with Read Permission | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| [GHSA-6gh2-q7cp-9qf6](https://github.com/open-webui/open-webui/security/advisories/GHSA-6gh2-q7cp-9qf6) | CVE-2026-45299 | Média (5.4) | `routers/users.py` | `< 0.8.0` | Stored Cross-Site Scripting In Profile Picture | Corrigido (11.4, test_ghsa_6gh2_profile_image_rejects_executable_schemes) |
| [GHSA-hcwp-82g6-8wxc](https://github.com/open-webui/open-webui/security/advisories/GHSA-hcwp-82g6-8wxc) | CVE-2026-45318 | Média (5.4) | `ui/common/FileItemModal.svelte` | `<= 0.9.2` | Stored XSS via unsanitized Office/Excel/DOCX file preview rendering ({@html} without DOMPurify) | Corrigido (endurecimento preventivo: a base não tem prévia de Office/DOCX com `{@html}`; html-sinks.test.mjs::every {@html} in src/ is sanitized or allowlisted) |
| [GHSA-j6w6-986j-2m2m](https://github.com/open-webui/open-webui/security/advisories/GHSA-j6w6-986j-2m2m) | CVE-2026-45317 | Média (4.6) | `ui/chat/Messages/ProfileImage.svelte` | `<=0.9.2` | Cross-Site Request Forgery (CSRF) via Image URL Manipulation | Corrigido (11.4 e 13.3, test_ghsa_j6w6_profile_image_external_url_is_not_stored_as_is; advisories.test.mjs::GHSA-j6w6: ProfileImage does not load images from other origins) |
| [GHSA-57q6-fvp4-pqmm](https://github.com/open-webui/open-webui/security/advisories/GHSA-57q6-fvp4-pqmm) | CVE-2026-45339 | Média (6.5) | ver resumo | `<= 0.8.12` | API key endpoint restrictions bypassed via `x-api-key` header — full message processing on restricted endpoints | Corrigido (11.1, test_x_api_key_equivalent_to_authorization; `extract_api_credential` lê `Authorization` e `x-api-key` com a mesma política de chave e as mesmas restrições de endpoint) |
| [GHSA-r29h-37fj-x2w6](https://github.com/open-webui/open-webui/security/advisories/GHSA-r29h-37fj-x2w6) | CVE-2026-45346 | Média | ver resumo | `<0.6.31` | Stored Cross-Site Scripting in SVG Renderer | Corrigido (13.3, SVG como `<img>`; html-sinks.test.mjs::svgToImgSrc: SVG text becomes an inert data: URI) |
| [GHSA-jh9g-8jqw-m2qx](https://github.com/open-webui/open-webui/security/advisories/GHSA-jh9g-8jqw-m2qx) | CVE-2026-45351 | Média (6.5) | ver resumo | `<= 0.8.8` | Exposure of System Prompt to Regular User [Non-Admin] | Corrigido (10.4, test_ghsa_h2cw_jh9g_*; `GET /models/model` e `/api/models` omitem prompt de sistema e `params` de quem só lê) |
| [GHSA-v6qf-75pr-p96m](https://github.com/open-webui/open-webui/security/advisories/GHSA-v6qf-75pr-p96m) | CVE-2026-45365 | Média (5.4) | `routers/openai.py` | `<= 0.8.10` | Authenticated users can bypass model access control via exposed query parameter [AI-ASSISTED] | Corrigido (10.4, test_ghsa_v6qf_bypass_filter_query_parameter_is_ignored; `bypass_filter` não é mais parâmetro da rota) |
| [GHSA-wwhq-cx22-f7vv](https://github.com/open-webui/open-webui/security/advisories/GHSA-wwhq-cx22-f7vv) | CVE-2026-45385 | Média (4.3) | `routers/channels.py` | `< 0.9.5` | An IDOR vulnerability exists in the update_message_by_id API endpoint | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| [GHSA-5gc6-xhv4-2wg6](https://github.com/open-webui/open-webui/security/advisories/GHSA-5gc6-xhv4-2wg6) | CVE-2026-45386 | Média (4.3) | `routers/channels.py` | `<= 0.9.4` | An IDOR vulnerability exists in the pin_channel_message API endpoint | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| [GHSA-h2cw-7qw9-56xr](https://github.com/open-webui/open-webui/security/advisories/GHSA-h2cw-7qw9-56xr) | CVE-2026-45387 | Média (4.3) | ver resumo | `<= 0.9.4` | Sharing models for others to use (read permission) also exposes model details (system prompt leakage) | Corrigido (10.4, test_ghsa_h2cw_jh9g_*; leitor sem escrita recebe `params` vazio) |
| [GHSA-rjmp-vjf2-qf4g](https://github.com/open-webui/open-webui/security/advisories/GHSA-rjmp-vjf2-qf4g) | CVE-2026-45396 | Média (5.4) | `models/feedbacks.py` | `< 0.9.5` | Mass Assignment via FeedbackForm extra=allow Allows Feedback User ID Spoofing and Evaluation Data Manipulation | Corrigido (10.5, test_created_rows_belong_to_caller[feedbacks]; `FeedbackForm` com `extra="ignore"`; `user_id` e `id` vêm da sessão) |
| [GHSA-65pg-qhhw-mxwg](https://github.com/open-webui/open-webui/security/advisories/GHSA-65pg-qhhw-mxwg) | CVE-2026-45397 | Média (5.3) | `routers/retrieval.py` | `< 0.9.5` | Unauthenticated RAG Configuration Disclosure | Corrigido (10.2, test_ghsa_65pg_rag_status_requires_authentication) |
| [GHSA-m69w-p7m4-585j](https://github.com/open-webui/open-webui/security/advisories/GHSA-m69w-p7m4-585j) | CVE-2026-45667 | Média (6.5) | `routers/memories.py` | `<= 0.7.2` | Unauthenticated endpoint can trigger embedding generation (cost/DoS) | Corrigido (10.5, test_ghsa_m69w_memory_embeddings_require_authentication; `GET /memories/ef` exige usuário verificado) |
| [GHSA-wch8-mhj5-9frg](https://github.com/open-webui/open-webui/security/advisories/GHSA-wch8-mhj5-9frg) | CVE-2026-54009 | Média (6.5) | `utils/middleware.py` | `<= 0.9.5` | Cross-user file disclosure via /api/chat/completions image_url field | Corrigido (10.4, test_ghsa_wch8_image_url_with_foreign_file_id_is_dropped; a v0.6.5 não resolve `image_url` no servidor, a referência a arquivo ilegível é removida das mensagens) |
| [GHSA-j2c8-v969-8r5c](https://github.com/open-webui/open-webui/security/advisories/GHSA-j2c8-v969-8r5c) | CVE-2026-54014 | Média (4.3) | ver resumo | `<=0.9.5` | Sibling-Prefix Path Traversal via /cache/{path} in open-webui/open-webui | Corrigido (12.2, endurecimento; não reproduzia com Starlette 1.10; rota própria com `is_relative_to`, test_cache_route.py e Propriedade 10) |
| [GHSA-9rpj-v7hf-vv2w](https://github.com/open-webui/open-webui/security/advisories/GHSA-9rpj-v7hf-vv2w) | CVE-2026-54021 | Média (6.3) | `routers/ollama.py` | `<= 0.9.5` | Authenticated users can target arbitrary configured Ollama backends via unguarded url_idx path parameter | Removido (Ollama, 6.4; test_removed_ollama.py) |
| [GHSA-7rw5-9f7q-xj36](https://github.com/open-webui/open-webui/security/advisories/GHSA-7rw5-9f7q-xj36) | CVE-2026-59218 | Média (5.3) | ver resumo | `< 0.10.0` | Account enumeration via observable login timing discrepancy | Corrigido (11.2, test_ghsa_7rw5_login_time_independent_of_account_existence; uma comparação bcrypt por tentativa, com hash fictício quando a conta não existe ou está inativa, e 403 imediato com `ENABLE_LOGIN_FORM=false`) |
| [GHSA-7r7x-gjvr-448g](https://github.com/open-webui/open-webui/security/advisories/GHSA-7r7x-gjvr-448g) | CVE-2026-59217 | Média (4.3) | `routers/knowledge.py` | `< 0.10.0` | Upload `metadata.knowledge_id` bypasses the knowledge-base write-access check (read-only users can add files to KB) | Corrigido (10.3, test_ghsa_7r7x_upload_into_foreign_knowledge_requires_write; `file_metadata.knowledge_id` exige escrita na base) |
| [GHSA-qg3f-8x3j-ggf2](https://github.com/open-webui/open-webui/security/advisories/GHSA-qg3f-8x3j-ggf2) | CVE-2026-59223 | Média (4.3) | `utils/misc.py` | `< 0.10.0` | `WEB_FETCH_FILTER_LIST` host allow/block filter bypassable via URL path and non-label-boundary matching | Corrigido (9.2, `rocket_safe_fetch`) |
| [GHSA-mj5r-jf49-m3w7](https://github.com/open-webui/open-webui/security/advisories/GHSA-mj5r-jf49-m3w7) | CVE-2026-70481 | Média (5.4) | `routers/channels.py` | `>= 0.5.0, <= 0.10.2` | Any member with write access to a standard channel can edit or delete other members' messages | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| [GHSA-3r7g-q6cg-q2vx](https://github.com/open-webui/open-webui/security/advisories/GHSA-3r7g-q6cg-q2vx) | CVE-2026-70491 | Média (6.5) | `routers/tools.py` | `<= 0.10.2` | Tool source code disclosed to read-only users via the tool list and get endpoints | Removido (ferramentas, 6.2; test_removed_tools_functions.py) |
| [GHSA-h6x2-583h-x99r](https://github.com/open-webui/open-webui/security/advisories/GHSA-h6x2-583h-x99r) | CVE-2026-54020 | Média (6.3) | ver resumo | `<= 0.10.2` | Any authenticated user can reach internal services via DNS rebinding on server-side URL fetches | Corrigido (9.2, `rocket_safe_fetch`) |
| [GHSA-jqhh-cjmq-vmv6](https://github.com/open-webui/open-webui/security/advisories/GHSA-jqhh-cjmq-vmv6) | CVE-2026-88002 | Média (6.5) | `utils/misc.py` | `>= 0.5.0, < 0.11.1` | Any authenticated user can hang the server via a cyclic chat message history | Corrigido (12.1, test_cyclic_history_terminates_without_repeated_ids; conjunto de visitados e profundidade máxima 10 000) |
| [GHSA-9cxp-636w-4997](https://github.com/open-webui/open-webui/security/advisories/GHSA-9cxp-636w-4997) | CVE-2026-109285 | Média (5.0) | `routers/files.py` | `>= 0.6.0, < 0.11.4` | Knowledge base collaborators keep read and delete access to removed files via stale file metadata | Corrigido (15.3, `has_access_to_file` exige que o arquivo ainda esteja em `data.file_ids` da base; test_ghsa_9cxp_removed_file_grants_no_access_through_stale_metadata) |
| [GHSA-hm62-64q2-6gxw](https://github.com/open-webui/open-webui/security/advisories/GHSA-hm62-64q2-6gxw) | CVE-2026-109296 | Média (4.3) | ver resumo | `< 0.11.4` | Any authenticated user can reach disabled model provider backends via an explicit backend index | Corrigido (10.4, test_out_of_range_backend_index_is_refused, test_disabled_backend_index_is_refused, test_ghsa_hm62_*; `get_connection` responde 404) |
| [GHSA-wf9m-46cp-c6h6](https://github.com/open-webui/open-webui/security/advisories/GHSA-wf9m-46cp-c6h6) | CVE-2026-109288 | Média (6.4) | `ui/chat/Messages/Markdown/MarkdownInlineTokens.svelte` | `< 0.11.4` | Viewer session token theft via javascript: URLs in chat message links | Corrigido (13.2, markdown-components.test.mjs::safeLinkHref blocks script schemes and keeps normal links) |
| [GHSA-vmv4-587g-282m](https://github.com/open-webui/open-webui/security/advisories/GHSA-vmv4-587g-282m) | CVE-2026-140117 | Média (4.3) | ver resumo | `>= 0.1.124, < 0.12.0` | Attacker-chosen notes and prompts created in a signed-in user's account via a crafted link | Corrigido (11.4, advisories.test.mjs::GHSA-vmv4: ?q= only fills the input, never submits) |
| [GHSA-w9f8-gxf9-rhvw](https://github.com/open-webui/open-webui/security/advisories/GHSA-w9f8-gxf9-rhvw) | CVE-2026-29071 | Baixa (3.1) | `routers/retrieval.py` | `<= 0.8.5` | Insecure Direct Object Reference (IDOR) allows access to other users' memories | Corrigido (10.2, test_acl_cross_user_property::retrieval) |
| [GHSA-73x5-h92w-xc2j](https://github.com/open-webui/open-webui/security/advisories/GHSA-73x5-h92w-xc2j) | CVE-2026-59215 | Baixa (3.1) | `models/messages.py` | `< 0.10.0` | Private channel messages can be disclosed through cross-channel thread parent_id binding | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |

## 4. Itens cujo intervalo inclui a v0.6.5, mas o componente não existe no fork (13)

Status: **Não aplicável por componente ausente**. Reavaliar se uma tarefa futura criar o recurso no fork.

| Advisory | CVE | Severidade | Motivo | Resumo |
| --- | --- | --- | --- | --- |
| [GHSA-8wvc-869r-xfqf](https://github.com/open-webui/open-webui/security/advisories/GHSA-8wvc-869r-xfqf) | CVE-2025-65959 | Alta | Notas (`notes`) não existe na v0.6.5 | Stored DOM XSS via Note 'Download PDF' |
| [GHSA-3x8w-4f7p-xxc2](https://github.com/open-webui/open-webui/security/advisories/GHSA-3x8w-4f7p-xxc2) | CVE-2026-44552 | Alta | Cache de `terminal_servers` e prefixo de instância Redis posteriores à v0.6.5 | Redis Cache Keys tool_servers and terminal_servers Missing Instance Prefix Enable Cross-Instance Cache Poisoning |
| [GHSA-45m8-cpm2-3v65](https://github.com/open-webui/open-webui/security/advisories/GHSA-45m8-cpm2-3v65) | CVE-2026-44553 | Alta | Notas colaborativas via Socket.IO não existem na v0.6.5 | Stale Admin Role in Socket.IO Session Pool Enables Post-Demotion Cross-User Note Access |
| [GHSA-r2wg-2mcr-66rv](https://github.com/open-webui/open-webui/security/advisories/GHSA-r2wg-2mcr-66rv) | CVE-2026-54017 | Alta | Proxy de terminal (`routers/terminals.py`) não existe na v0.6.5 | Path traversal / SSRF in terminal server proxy via encoded path traversal |
| [GHSA-j657-m4c4-24jq](https://github.com/open-webui/open-webui/security/advisories/GHSA-j657-m4c4-24jq) | CVE-2026-59224 | Alta | Proxy de terminal (`routers/terminals.py`) não existe na v0.6.5 | Terminal proxy forwards a spoofable, integrity-unbound user identity to the upstream (X-User-Id header and ws_terminal session_id query injection) |
| [GHSA-vrfh-rj4q-rmhr](https://github.com/open-webui/open-webui/security/advisories/GHSA-vrfh-rj4q-rmhr) | CVE-2026-44564 | Média | Edição colaborativa de documentos (Yjs) não existe na v0.6.5 | Read-Only Users Can Modify Collaborative Documents via Socket.IO |
| [GHSA-x3qm-p8hr-3c3h](https://github.com/open-webui/open-webui/security/advisories/GHSA-x3qm-p8hr-3c3h) | CVE-2026-45666 | Média | Notas não existem na v0.6.5 | Indirect Object Reference (IDOR) in user notes |
| [GHSA-f3g7-59qc-pqg6](https://github.com/open-webui/open-webui/security/advisories/GHSA-f3g7-59qc-pqg6) | CVE-2026-54006 | Média | Calendário (`routers/calendar.py`) não existe na v0.6.5 | IDOR: Calendar event re-parenting allows writing events into another user's calendar |
| [GHSA-4r4w-2wgp-w7cj](https://github.com/open-webui/open-webui/security/advisories/GHSA-4r4w-2wgp-w7cj) | CVE-2026-54015 | Média | Histórico de prompts (`models/prompt_history.py`) não existe na v0.6.5 | Prompt history IDOR: unbound history_id allows cross-prompt read and deletion |
| [GHSA-cx9v-4qj2-jrw6](https://github.com/open-webui/open-webui/security/advisories/GHSA-cx9v-4qj2-jrw6) | CVE-2026-54016 | Média | Ferramentas nativas (`tools/builtin.py`) não existem na v0.6.5 | Open WebUI BOLA: `search_knowledge_files` Allows Unauthorized Knowledge Base File Enumeration |
| [GHSA-p5cp-r7rg-qpxc](https://github.com/open-webui/open-webui/security/advisories/GHSA-p5cp-r7rg-qpxc) | CVE-2026-54019 | Média | Modo multitenancy do Milvus não existe na v0.6.5 | RAG ACL Bypass in Milvus Multitenancy Mode |
| [GHSA-8788-j68r-3cgh](https://github.com/open-webui/open-webui/security/advisories/GHSA-8788-j68r-3cgh) | CVE-2026-54022 | Média | Notas e `socket/ydoc.py` não existem na v0.6.5 | Any authenticated user can read other users' private notes via Socket.IO |
| [GHSA-jx2x-j75f-xq3j](https://github.com/open-webui/open-webui/security/advisories/GHSA-jx2x-j75f-xq3j) | CVE-2026-45316 | Baixa | Notas (`routers/notes.py`) não existe na v0.6.5 | Read-Only Users Can Toggle Note Pin Status via Incorrect Permission Check (Write via Read-Only Access) |

## 5. Itens fora do intervalo afetado (67)

Status: **Não aplicável**. A v0.6.5 está fora do intervalo informado (corrigido antes da v0.6.5, ou introduzido depois dela). Exemplo relevante: GHSA-rq84-p6rr-vf89, GHSA-3cg5-48j3-v4gv e os advisories de recursos criados a partir da v0.8 e v0.9.

| Advisory | CVE | Severidade | Intervalo afetado | Resumo |
| --- | --- | --- | --- | --- |
| [GHSA-39wr-r5vm-3jxj](https://github.com/open-webui/open-webui/security/advisories/GHSA-39wr-r5vm-3jxj) | CVE-2024-30256 | Média | `v0.1.111` | Server-side request forgery in utils.py |
| [GHSA-jgx9-jr5x-mvpv](https://github.com/open-webui/open-webui/security/advisories/GHSA-jgx9-jr5x-mvpv) | CVE-2026-34225 | Média | `>= 0.6.35, < 0.9.5` | Blind Server Side Request Forgery in Image Edit Functionality |
| [GHSA-6xcp-7mpr-m7wm](https://github.com/open-webui/open-webui/security/advisories/GHSA-6xcp-7mpr-m7wm) | CVE-2026-56400 | Alta | `<0.3.14` | GitHub Security Lab (GHSL) Vulnerability Report, open-webui: GHSL-2024-174, GHSL-2024-175 |
| [GHSA-9pgh-j74g-qj6m](https://github.com/open-webui/open-webui/security/advisories/GHSA-9pgh-j74g-qj6m) | CVE-2026-44566 | Alta | `<=0.1.123` | KL-CAN-2024-002 |
| [GHSA-4vg5-rp28-gvjf](https://github.com/open-webui/open-webui/security/advisories/GHSA-4vg5-rp28-gvjf) | CVE-2026-44567 | Alta | `<=0.1.123` | KL-CAN-2024-004: Open WebUI Improper Authorization Control |
| [GHSA-r8wh-8m7r-fh33](https://github.com/open-webui/open-webui/security/advisories/GHSA-r8wh-8m7r-fh33) | CVE-2026-45301 | Alta | `<= 0.3.15` | Missing permission check in files API allows authenticated users to list, access and delete every uploaded file |
| [GHSA-4vrc-m9ch-6m3r](https://github.com/open-webui/open-webui/security/advisories/GHSA-4vrc-m9ch-6m3r) | CVE-2026-45303 | Alta | `< 0.6.5` | Stored XSS via the HTML renedering view |
| [GHSA-gm54-m39w-grjp](https://github.com/open-webui/open-webui/security/advisories/GHSA-gm54-m39w-grjp) | CVE-2026-45345 | Média | `<= 0.5.6` | Missing authorization check at the model update function - models from other users can be updated |
| [GHSA-f776-fp4w-266c](https://github.com/open-webui/open-webui/security/advisories/GHSA-f776-fp4w-266c) | CVE-2026-45347 | Média | `< 0.5.11` | Blind server side request forgery (SSRF) via the PDF generate function |
| [GHSA-mvx4-532p-xfm9](https://github.com/open-webui/open-webui/security/advisories/GHSA-mvx4-532p-xfm9) | CVE-2026-59226 | Baixa | `>= 0.9.0, < 0.10.0` | Scheduled automations continue after pending-user deactivation and stored model ACL revocation |
| [GHSA-ffpj-xv5c-p3gw](https://github.com/open-webui/open-webui/security/advisories/GHSA-ffpj-xv5c-p3gw) | CVE-2026-59220 | Média | `>= 0.9.2, < 0.10.0` | ReDoS in skill-mention regexes causes whole-instance DoS on default config |
| [GHSA-rqj7-6wrp-6g2g](https://github.com/open-webui/open-webui/security/advisories/GHSA-rqj7-6wrp-6g2g) | CVE-2026-59227 | Média | `>= 0.8.11, < 0.10.0` | POST /api/v1/images/edit bypasses the global image-edit switch and the per-user image-generation permission |
| [GHSA-gmfw-g93r-vg53](https://github.com/open-webui/open-webui/security/advisories/GHSA-gmfw-g93r-vg53) | CVE-2026-59715 | Baixa | `>= 0.6.16, < 0.10.0` | Unauthenticated WebSocket Access to Collaborative Document Handlers (ydoc:awareness:update, ydoc:document:leave) |
| [GHSA-855v-hq7w-jmjw](https://github.com/open-webui/open-webui/security/advisories/GHSA-855v-hq7w-jmjw) | CVE-2026-59219 | Alta | `>= 0.9.0, < 0.10.0` | Realtime endpoints accept Redis-revoked JWTs after signout/backchannel logout |
| [GHSA-x2ff-v5v8-m75m](https://github.com/open-webui/open-webui/security/advisories/GHSA-x2ff-v5v8-m75m) | CVE-2026-59714 | Alta | `>= 0.9.5, < 0.10.0` | Cross-channel message overwrite via chat completion API (single-model and multimodel message_ids) |
| [GHSA-3wp3-xxj9-5jqq](https://github.com/open-webui/open-webui/security/advisories/GHSA-3wp3-xxj9-5jqq) | CVE-2026-59213 | Baixa | `>= 0.6.27, < 0.10.0` | Cross-user model-list exposure via static cache key in get_all_models (aiocache key= vs key_builder= misuse) |
| [GHSA-gh7p-78x6-jw6m](https://github.com/open-webui/open-webui/security/advisories/GHSA-gh7p-78x6-jw6m) | CVE-2026-59222 | Média | `>= 0.7.0, < 0.10.0` | /api/v1/channels/{id}/members exposes full user model including sensitive credentials |
| [GHSA-2xwm-4h2q-ggfx](https://github.com/open-webui/open-webui/security/advisories/GHSA-2xwm-4h2q-ggfx) | CVE-2026-59212 | Média | `>= 0.9.6, < 0.10.0 ` | Model meta.knowledge read-only file access can be upgraded to file write/delete |
| [GHSA-m3qf-58wf-w979](https://github.com/open-webui/open-webui/security/advisories/GHSA-m3qf-58wf-w979) | CVE-2026-59225 | Média | `>= 0.8.12, < 0.10.0` | Arena task endpoints can bypass underlying model access controls |
| [GHSA-frvj-c5qp-xj4w](https://github.com/open-webui/open-webui/security/advisories/GHSA-frvj-c5qp-xj4w) | CVE-2026-59221 | Alta | `>= 0.9.6, < 0.10.0` | open-webui terminal proxy path traversal guard bypass via 9x encoded traversal |
| [GHSA-rq84-p6rr-vf89](https://github.com/open-webui/open-webui/security/advisories/GHSA-rq84-p6rr-vf89) | CVE-2026-70482 | Alta | `>= 0.8.0, < 0.11.0` | Account takeover via OAuth token exchange accepting tokens issued to any client |
| [GHSA-3cg5-48j3-v4gv](https://github.com/open-webui/open-webui/security/advisories/GHSA-3cg5-48j3-v4gv) | CVE-2026-70494 | Alta | `>= 0.10.0, < 0.11.0` | A folder write-collaborator can permanently delete the owner's chats by deleting a shared subfolder |
| [GHSA-w2rx-84hp-gg95](https://github.com/open-webui/open-webui/security/advisories/GHSA-w2rx-84hp-gg95) | CVE-2026-70479 | Alta | `>= 0.9.6, < 0.11.0` | SSRF into internal services via unvalidated sub-resource requests in the Playwright web loader |
| [GHSA-73cq-mcgh-379c](https://github.com/open-webui/open-webui/security/advisories/GHSA-73cq-mcgh-379c) | CVE-2026-70489 | Média | `>= 0.9.0, < 0.11.0` | Instance-wide stall via automation recurrence rules that force multi-second parsing |
| [GHSA-2f54-p244-32q6](https://github.com/open-webui/open-webui/security/advisories/GHSA-2f54-p244-32q6) | CVE-2026-70493 | Média | `>= 0.9.6, < 0.11.0` | Any authenticated user can stall a worker via a knowledge-search pattern that backtracks catastrophically |
| [GHSA-3xpf-xq7r-v8c5](https://github.com/open-webui/open-webui/security/advisories/GHSA-3xpf-xq7r-v8c5) | CVE-2026-70486 | Alta | `>= 0.9.0, <= 0.10.2` | Same-origin XSS to account takeover via terminal file-preview iframe hardcoding allow-same-origin |
| [GHSA-rffm-9q57-q649](https://github.com/open-webui/open-webui/security/advisories/GHSA-rffm-9q57-q649) | CVE-2026-70480 | Média | `>= 0.6.34, < 0.11.0` | Client-side SSRF via unrestricted external resource loading in Vega/Vega-Lite chart rendering |
| [GHSA-g423-grf7-98rv](https://github.com/open-webui/open-webui/security/advisories/GHSA-g423-grf7-98rv) | CVE-2026-70484 | Média | `>= 0.7.0, < 0.11.0` | Users denied the image-generation permission can still generate images via chat completions |
| [GHSA-5gpj-vj23-vhhv](https://github.com/open-webui/open-webui/security/advisories/GHSA-5gpj-vj23-vhhv) | CVE-2026-70490 | Média | `>= 0.8.8, < 0.11.0` | Unapproved accounts can open terminal sessions via a WebSocket auth path missing the role check |
| [GHSA-jxc9-xmc4-gr23](https://github.com/open-webui/open-webui/security/advisories/GHSA-jxc9-xmc4-gr23) | CVE-2026-70488 | Média | `>= 0.9.6, <= 0.10.2` | Deletion of directories and file embeddings in other knowledge bases via sync cleanup |
| [GHSA-6xhv-rxhv-pwm4](https://github.com/open-webui/open-webui/security/advisories/GHSA-6xhv-rxhv-pwm4) | CVE-2026-70487 | Média | `>= 0.8.8, <= 0.10.2` | Cross-user file content disclosure via request-scoped direct model knowledge metadata |
| [GHSA-pwxh-7358-jq2x](https://github.com/open-webui/open-webui/security/advisories/GHSA-pwxh-7358-jq2x) | CVE-2026-70492 | Alta | `>= 0.10.0, < 0.11.0` | Stored XSS via unescaped KaTeX render-error fallback in rendered messages |
| [GHSA-3vf6-64vr-3g56](https://github.com/open-webui/open-webui/security/advisories/GHSA-3vf6-64vr-3g56) | CVE-2026-70483 | Baixa | `>= 0.9.6, < 0.11.0` | Any authenticated user can cancel another user's chat generation via the chat delete endpoint |
| [GHSA-8x5v-cpv7-8jjp](https://github.com/open-webui/open-webui/security/advisories/GHSA-8x5v-cpv7-8jjp) | CVE-2026-70485 | Alta | `>= 0.9.0, < 0.11.0` | Any authenticated user can reach internal services and cloud metadata via NAT64-encoded URLs |
| [GHSA-4qg5-cxx4-g927](https://github.com/open-webui/open-webui/security/advisories/GHSA-4qg5-cxx4-g927) | CVE-2026-88005 | Média | `>= 0.8.0, < 0.9.0` | Users outside the OAuth domain allowlist can still sign in via token exchange |
| [GHSA-5x7x-4c3c-qf5w](https://github.com/open-webui/open-webui/security/advisories/GHSA-5x7x-4c3c-qf5w) | CVE-2026-88001 | Média | `>= 0.9.5, <= 0.11.0` | Server-side fetches reach blocked and internal hosts via unvalidated HTTP redirect targets |
| [GHSA-3cgp-3cqx-j8w2](https://github.com/open-webui/open-webui/security/advisories/GHSA-3cgp-3cqx-j8w2) | CVE-2026-88000 | Média | `>= 0.10.0, < 0.11.1` | Any authenticated user can hang the server via message deletion in a cyclic chat tree |
| [GHSA-2724-6cpj-gf3v](https://github.com/open-webui/open-webui/security/advisories/GHSA-2724-6cpj-gf3v) | CVE-2026-87998 | Alta | `>= 0.10.0, < 0.11.1` | Non-admin users can delete admin-owned external knowledge connections via knowledge base deletion |
| [GHSA-3pf7-q2g3-wj28](https://github.com/open-webui/open-webui/security/advisories/GHSA-3pf7-q2g3-wj28) | CVE-2026-87997 | Média | `>= 0.10.0, < 0.11.1` | Any authenticated user can inject chats into another user's folder via chat completions |
| [GHSA-4v28-j6q3-5m4r](https://github.com/open-webui/open-webui/security/advisories/GHSA-4v28-j6q3-5m4r) | CVE-2026-87996 | Alta | `>= 0.9.6, < 0.11.1` | SSRF into internal services via DNS rebinding in the Playwright web loader |
| [GHSA-jmc6-2wr8-h3wj](https://github.com/open-webui/open-webui/security/advisories/GHSA-jmc6-2wr8-h3wj) | CVE-2026-87995 | Alta | `>= 0.8.11, <= 0.11.0` | Same-origin XSS to account takeover via terminal port-preview iframe hardcoding allow-same-origin |
| [GHSA-fmqh-xp37-5hr8](https://github.com/open-webui/open-webui/security/advisories/GHSA-fmqh-xp37-5hr8) | CVE-2026-87994 | Média | `>= 0.9.5, < 0.11.1` | Channel members can overwrite another member's message via the chat completions endpoint |
| [GHSA-pcvc-8vrv-8q6w](https://github.com/open-webui/open-webui/security/advisories/GHSA-pcvc-8vrv-8q6w) | CVE-2026-87017 | Média | `>= 0.7.0, <= 0.11.0` | Inaccessible knowledge bases are exposed through the built-in knowledge tool on most vector backends |
| [GHSA-wpmr-8h3q-fwj7](https://github.com/open-webui/open-webui/security/advisories/GHSA-wpmr-8h3q-fwj7) | CVE-2026-87016 | Alta | `>= 0.6.41, < 0.11.1` | Sign-in as another user via wildcard characters in the OAuth subject claim on SQLite |
| [GHSA-p78m-89r6-pgf7](https://github.com/open-webui/open-webui/security/advisories/GHSA-p78m-89r6-pgf7) | CVE-2026-87015 | Média | `>= 0.6.27, < 0.11.1` | A user's session cookies are sent to tool servers configured for bearer authentication |
| [GHSA-wjwr-xfp9-r66p](https://github.com/open-webui/open-webui/security/advisories/GHSA-wjwr-xfp9-r66p) | CVE-2026-87014 | Média | `>= 0.9.0, < 0.11.1` | Admin demoted through SSO role sync keeps read and write access to all users' notes |
| [GHSA-8r35-5x5r-hv74](https://github.com/open-webui/open-webui/security/advisories/GHSA-8r35-5x5r-hv74) | CVE-2026-87013 | Média | `>= 0.10.0, <= 0.11.0` | Any authenticated user can start a non-terminating request via a folder parent cycle |
| [GHSA-v39v-59xw-j98g](https://github.com/open-webui/open-webui/security/advisories/GHSA-v39v-59xw-j98g) | CVE-2026-87012 | Média | `>= 0.9.0, < 0.11.1` | Any authenticated user can suppress calendar alerts instance-wide via a non-numeric alert value |
| [GHSA-3g9q-v48f-hh9w](https://github.com/open-webui/open-webui/security/advisories/GHSA-3g9q-v48f-hh9w) | CVE-2026-87011 | Alta | `>= 0.9.0, <= 0.11.0` | Unauthenticated requests can stall the server via uncached OIDC fetches in back-channel logout |
| [GHSA-wvm9-9g5j-623f](https://github.com/open-webui/open-webui/security/advisories/GHSA-wvm9-9g5j-623f) | CVE-2026-88006 | Média | `>= 0.8.0, < 0.11.1` | Users denied by the OAuth role policy can still sign in via token exchange |
| [GHSA-2h26-836q-4jh2](https://github.com/open-webui/open-webui/security/advisories/GHSA-2h26-836q-4jh2) | CVE-2026-109293 | Média | `>= 0.11.0, < 0.11.4` | Tool source code disclosed to read-only users via the tool export endpoint |
| [GHSA-2rr4-q6pg-m5g3](https://github.com/open-webui/open-webui/security/advisories/GHSA-2rr4-q6pg-m5g3) | CVE-2026-109283 | Média | `>= 0.11.1, < 0.11.4` | Revoked users keep signing in via token exchange when roles are only in the ID token |
| [GHSA-5w58-mwmh-vf2m](https://github.com/open-webui/open-webui/security/advisories/GHSA-5w58-mwmh-vf2m) | CVE-2026-109299 | Média | `>= 0.9.0, < 0.11.4` | Instance-wide stall via recurrence rules with no possible occurrence |
| [GHSA-6fjc-5cg3-mgvh](https://github.com/open-webui/open-webui/security/advisories/GHSA-6fjc-5cg3-mgvh) | CVE-2026-109284 | Média | `>= 0.11.0, < 0.11.4` | Read-only shared folder members can still add chats to the folder by forking |
| [GHSA-6g45-8g27-fh8q](https://github.com/open-webui/open-webui/security/advisories/GHSA-6g45-8g27-fh8q) | CVE-2026-109289 | Média | `>= 0.8.8, < 0.11.4` | Deactivated users keep terminal command execution via an already open terminal WebSocket |
| [GHSA-9wj4-mcm3-ppj6](https://github.com/open-webui/open-webui/security/advisories/GHSA-9wj4-mcm3-ppj6) | CVE-2026-109300 | Média | `>= 0.6.31, < 0.11.4` | Stored XSS via user-authored tool-call embeds in the Markdown renderer |
| [GHSA-f9xp-mfmq-x6cg](https://github.com/open-webui/open-webui/security/advisories/GHSA-f9xp-mfmq-x6cg) | CVE-2026-109290 | Alta | `>= 0.11.1, <= 0.11.3` | Any authenticated user can steal another user's session token via script embedded in a DOCX preview |
| [GHSA-gfjp-5hc9-852r](https://github.com/open-webui/open-webui/security/advisories/GHSA-gfjp-5hc9-852r) | CVE-2026-109295 | Média | `>= 0.11.0, < 0.11.4` | Any authenticated user can repeatedly stall a worker via file-search regex on the event loop |
| [GHSA-gww9-mhgj-pfqh](https://github.com/open-webui/open-webui/security/advisories/GHSA-gww9-mhgj-pfqh) | CVE-2026-109298 | Média | `>= 0.11.0, < 0.11.4` | Any authenticated user can exhaust worker memory via a nested-repetition knowledge-search pattern |
| [GHSA-jx3w-3pqq-7f3w](https://github.com/open-webui/open-webui/security/advisories/GHSA-jx3w-3pqq-7f3w) | CVE-2026-109287 | Média | `>= 0.9.6, < 0.11.4` | Directory structure of inaccessible knowledge bases disclosed via an unscoped directory id |
| [GHSA-qpqv-xwg8-cqpj](https://github.com/open-webui/open-webui/security/advisories/GHSA-qpqv-xwg8-cqpj) | CVE-2026-109291 | Alta | `>= 0.6.33, < 0.11.4` | Viewer session token theft via a script link in a shared chat's citation |
| [GHSA-vpq8-f445-hcq7](https://github.com/open-webui/open-webui/security/advisories/GHSA-vpq8-f445-hcq7) | CVE-2026-109286 | Alta | `>= 0.7.0, < 0.11.4` | Any website can steal a signed-in user's session token via the community stats message handler |
| [GHSA-w8j8-jv6j-3m47](https://github.com/open-webui/open-webui/security/advisories/GHSA-w8j8-jv6j-3m47) | CVE-2026-109294 | Média | `>= 0.6.42, < 0.11.4` | Any authenticated user can exhaust server memory via a compressed remote image in a chat message |
| [GHSA-whgc-vpjx-m3qh](https://github.com/open-webui/open-webui/security/advisories/GHSA-whgc-vpjx-m3qh) | CVE-2026-109297 | Média | `>= 0.11.0, < 0.11.4` | Instance-wide stall via automation recurrence rules that evade sub-daily frequency detection |
| [GHSA-gqfh-jxvw-74rp](https://github.com/open-webui/open-webui/security/advisories/GHSA-gqfh-jxvw-74rp) | CVE-2026-109292 | Média | `>= 0.6.27, < 0.11.4` | Other users' session tokens disclosed via OAuth-mode connections, tool servers and terminals |
| [GHSA-q46m-r89w-j74p](https://github.com/open-webui/open-webui/security/advisories/GHSA-q46m-r89w-j74p) | CVE-2026-109572 | Alta | `>= 0.8.6, < 0.11.4` | Terminal users can manage Terminals policies and other users' terminals via the terminal proxy |
| [GHSA-3vvh-g22g-jq6r](https://github.com/open-webui/open-webui/security/advisories/GHSA-3vvh-g22g-jq6r) | — | Média | `>= 0.7.0, < 0.12.2` | Channel members can post messages shown as a webhook via client-supplied message metadata |

## 6. Risco da base de abril de 2025 (Requisito 9.8)

A Base_Version v0.6.5 é de abril de 2025. O fork congela essa base por causa da licença (cláusula de marca a partir da v0.6.6, ver `base-version.md`) e proíbe backport de commits posteriores. Consequências:

- Toda vulnerabilidade corrigida depois da v0.6.5 está ausente do fork, a menos que o Rocket Web a corrija por Own_Fix.
- Em 2026-12-03, 87 advisories listados afetam a v0.6.5 pelo intervalo, entre eles 1 críticos e 43 de severidade alta. As duas primeiras falhas (GHSA-8gh5-qqh8-hq3x e GHSA-9f4f-jv96-8766, XSS armazenado) foram publicadas logo depois da v0.6.5 (5 de maio de 2025) e estão presentes no fork.
- Novos advisories continuam saindo (levas grandes em maio, junho, agosto e setembro de 2026). O número de itens aplicáveis tende a crescer.
- As dependências Python e npm da v0.6.5 também envelhecem. O Dependency_Audit (`scripts/dependency-audit.sh`) cobre essa parte.
- Correções posteriores só podem ser reimplementadas a partir da descrição do problema, sem copiar o código corrigido.

## 7. Security_Maintenance_Process (Requisito 9.7)

### 7.1 Fontes monitoradas

| Fonte | Endereço | O que observar |
| --- | --- | --- |
| Advisories de segurança do Open WebUI | https://github.com/open-webui/open-webui/security/advisories | Novos GHSA, intervalo afetado, componente |
| API de advisories do repositório | https://api.github.com/repos/open-webui/open-webui/security-advisories | Lista completa para comparar com este documento |
| Notas de versão do Open WebUI | https://github.com/open-webui/open-webui/releases | Seção de segurança de cada release |
| GitHub Advisory Database | https://github.com/advisories?query=ecosystem%3Apip+open-webui | CVEs do pacote `open-webui` e das dependências |
| `pip audit` e `npm audit` | `scripts/dependency-audit.sh` | Dependências Python e do frontend |
| Avisos da biblioteca `authlib` | https://github.com/lepture/authlib/security/advisories | Fluxo OIDC |

### 7.2 Frequência

- Revisão de advisories do Open WebUI: **toda semana** (segunda-feira) e **antes de cada build** da imagem.
- Dependency_Audit: a cada build e **uma vez por semana** em CI agendado.
- Revisão completa deste documento (reclassificação, itens ausentes): **a cada mês** e a cada alteração de dependência importante.

### 7.3 Responsável

**Responsável de Segurança do Rocket Web**: papel do mantenedor do diretório ``. O nome da pessoa não consta na fonte e **precisa ser preenchido antes do primeiro deploy** (Requisito 9.2). Enquanto o campo estiver vazio, a revisão não pode ser considerada concluída.

| Campo | Valor |
| --- | --- |
| Responsável titular | (a preencher) |
| Substituto | (a preencher) |

### 7.4 Prazo por severidade

Contados da data de publicação do advisory (ou da detecção pelo Dependency_Audit) até a Own_Fix testada ou o controle compensatório em vigor.

| Severidade | Triagem de aplicabilidade | Own_Fix ou controle compensatório |
| --- | --- | --- |
| Crítica | 1 dia útil | 7 dias corridos |
| Alta | 3 dias úteis | 14 dias corridos |
| Média | 7 dias | 45 dias |
| Baixa | 14 dias | 90 dias ou na próxima revisão mensal |

Itens críticos ou altos já aplicáveis hoje (seção 3) têm prazo contado a partir da data deste documento e devem estar fechados antes do primeiro deploy. Prazo vencido sem correção exige controle compensatório com responsável e data, e bloqueia a publicação da imagem se a severidade for crítica.

### 7.5 Passos de cada revisão

1. Listar advisories novos nas fontes acima e acrescentar linhas a este documento.
2. Classificar a aplicabilidade à v0.6.5 pelo intervalo e pela existência do componente em ``.
3. Para item aplicável, abrir Own_Fix: escrever o teste que reproduz o problema, corrigir de forma independente a partir da descrição do problema, e registrar identificador, problema, abordagem e teste em `CHANGELOG.rocket.md`.
4. Rodar o Provenance_Check e o Neutrality_Scan para garantir que nenhum código de Forbidden_Version entrou.
5. Registrar a data da revisão, a versão da imagem e o resultado do Dependency_Audit e da varredura da imagem em `docs/version-record.md`.
6. Regra de revisão de código do fork: não adicionar endpoint que troque token emitido por provedor externo por sessão sem verificar para qual cliente o token foi emitido (seção 2.1).

## 8. Estado atual

- Revisão de advisories: levantamento inicial de 2026-12-03. Status finais registrados em 2026-12-08 (tarefa 15.3 da spec `rocket-web-hardening`).
- Itens aplicáveis (87: 1 crítico, 43 altos, 41 médios, 2 baixos): **67 Corrigido e 20 Removido**, todos com teste de regressão (seção 3.2 e `own-fixes.md`). Nenhum item aplicável está aberto. Os controles compensatórios C1 a C5 foram retirados.
- Componente ausente (13, seção 4) e fora do intervalo (67, seção 5): sem mudança. Continuam não aplicáveis.
- Achados restantes de dependências npm (Vite e SvelteKit) dependem da troca do Svelte 4 pelo Svelte 5. Estão agendados na spec `rocket-web-svelte5`, executada depois desta. Eles não são advisories do Open WebUI.
- Falta cumprir: a varredura final da imagem (Trivy, Semgrep, ZAP) e a reimplantação, que são as tarefas 16.x.
- Responsável de Segurança: **não nomeado** (campo "(a preencher)" na seção 7.3). Isso ainda bloqueia a assinatura formal da revisão e o primeiro deploy para usuários.

### Pendências

- Advisories aplicáveis sem correção ou teste: **nenhuma**.
- Nomear o Responsável de Segurança (titular e substituto), seção 7.3.
- Verificar a correção na pilha real (tarefas 16.2 e 16.3): Trivy sem achado crítico, alto ou médio com correção, Semgrep, ZAP e E2E.
- Spec `rocket-web-svelte5`: Vite e SvelteKit.

## 9. Referências

- [GHSA-rq84-p6rr-vf89](https://github.com/open-webui/open-webui/security/advisories/GHSA-rq84-p6rr-vf89) e [CVE-2026-70482 (Sonatype)](https://guide.sonatype.com/vulnerability/CVE-2026-70482)
- [Risco aceito de troca de token OAuth (documentação do Open WebUI)](https://docs.openwebui.com/security/accepted-risks/oauth-token-exchange-client-trust/)
- [GHSA-4qg5-cxx4-g927](https://github.com/open-webui/open-webui/security/advisories/GHSA-4qg5-cxx4-g927)
- [API de advisories do repositório open-webui](https://api.github.com/repos/open-webui/open-webui/security-advisories)
- [Licença e marca do Open WebUI](https://docs.openwebui.com/license/)
- `docs/base-version.md`, `docs/version-record.md`, `docs/dependency-exceptions.md`
