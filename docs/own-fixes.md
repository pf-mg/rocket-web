# Own_Fix e controles compensatórios (tarefa 9.2)

Registro do tratamento dos 87 advisories aplicáveis de `security-advisory-review.md` (1 crítico, 43 altos, 41 médios, 2 baixos). Requisitos 9.3 e 9.4. Data: 2026-12-03.

**Regra de proveniência.** Todas as correções abaixo foram escritas a partir da descrição do problema no advisory. Nenhum código de versão >= v0.6.6 foi consultado ou copiado. O código novo está em `backend/open_webui/utils/rocket_security.py` (só biblioteca padrão) e nos pontos de uso listados.

**Responsável nomeado nos controles:** "Responsável de Segurança do Rocket Web" (papel do mantenedor de ``). A seção 7.3 de `security-advisory-review.md` ainda não tem pessoa nomeada. Até alguém ser nomeado, nenhum prazo abaixo tem responsável individual e o primeiro deploy continua bloqueado.

## 1. Resumo honesto

| Situação | Itens |
| --- | --- |
| **Own_Fix com teste** | 8 advisories (1 crítico, 7 altos): ver seção 2. |
| **Own_Fix parcial**, com risco residual coberto por controle compensatório | GHSA-8w7q-q5jp-jvgx, GHSA-4v7r-f4w8-8972, GHSA-34r3-9m95-vq73 (resolução DNS refeita pelo loader). |
| **Controle compensatório documentado** (sem correção em código) | Os demais itens altos (seção 3), médios e baixos (seção 4). |
| **Aberto** | GHSA-rh5x-h6pp-cjj6, GHSA-jrfp-m64g-pcwv, GHSA-c6xv-rcvw-v685, GHSA-82r6-c5jm-f3mw, GHSA-h6x2-583h-x99r: redirecionamento e DNS rebinding dentro dos loaders de terceiros (`WebBaseLoader`, Playwright). A validação de `validate_url` cobre só a URL inicial. O controle é de rede (seção 3, C1) e ainda precisa ser aplicado e verificado na implantação. |

Os controles compensatórios são **decisões e requisitos de implantação documentados**. Nenhum deles foi verificado em ambiente real nesta tarefa. Eles não são correções: os itens correspondentes seguem **abertos em código** até o prazo e entram na lista de bloqueio do primeiro deploy (seção 5).

Os testes rodam sem as dependências do backend (`tests/unit/test_own_fixes.py`, 53 casos, passando). Eles provam a lógica das funções e que as rotas chamam a função corrigida (inspeção de AST). Não há teste de integração com FastAPI, LDAP ou aiohttp reais; isso fica para a tarefa 11 / ambiente com dependências.

## 2. Own_Fix implementadas

| Advisory | Severidade | Problema | Abordagem | Teste (`tests/unit/test_own_fixes.py`) |
| --- | --- | --- | --- | --- |
| GHSA-2r4p-jpmg-48f4 | Crítica | `POST /ldap` passava a senha do formulário direto ao bind. Com senha vazia o servidor LDAP trata o bind como anônimo e ele "funciona", autenticando qualquer usuário existente. | `is_acceptable_ldap_password` recusa senha ausente, vazia, não textual ou com byte nulo. `ldap_auth` chama a função logo depois de checar `ENABLE_LDAP`, antes de qualquer `Connection`/`bind`. Resposta 400 "Authentication failed." | `test_ldap_rejects_unusable_passwords`, `test_ldap_accepts_nonempty_passwords`, `test_ldap_route_checks_password_before_any_bind` |
| GHSA-8jjp-r2w2-4v22 | Alta | Qualquer usuário verificado listava e parava tarefas de outros usuários. | `tasks.py` guarda o dono (`task_owners`, preenchido com `metadata["user_id"]` em `create_task`) e o limpa ao fim da tarefa. `POST /api/tasks/stop/{id}` só aceita o dono ou admin (404 caso contrário, sem revelar a existência). `GET /api/tasks` filtra a lista pelo mesmo critério. Tarefa sem dono registrado: só admin. | `test_task_access_owner_admin_and_unknown`, `test_tasks_visible_only_own`, `test_stop_and_list_endpoints_enforce_ownership`, `test_chat_task_creation_records_owner` |
| GHSA-4v7r-f4w8-8972 | Alta | `validate_url` bloqueava só o que `validators` chamava de privado e aceitava qualquer esquema válido. Loopback, link-local (metadados de nuvem), CGNAT e IPv6 especiais passavam. | `validate_public_url` aceita só `http`/`https`, sem credenciais na URL, e exige que **todos** os endereços resolvidos sejam globais (`ipaddress.is_global`, mais multicast, loopback, link-local, não especificado). `validate_url` usa essa função quando `ENABLE_RAG_LOCAL_WEB_FETCH` está desligado. | `test_non_public_addresses_are_blocked`, `test_public_addresses_are_allowed`, `test_validate_public_url_rejects_if_any_address_is_private`, `test_validate_public_url_scheme_and_credentials`, `test_validate_public_url_unresolvable_host_is_rejected`, `test_web_loader_validate_url_uses_shared_validator` |
| GHSA-8w7q-q5jp-jvgx | Alta | Bypass do `validate_url` por formas alternativas de endereço. | Mesma função: IPv4 mapeado em IPv6, NAT64 (`64:ff9b::/96`), 6to4 e Teredo são desembrulhados e avaliados como IPv4 (ou bloqueados). Endereço não interpretável é bloqueado. | `test_non_public_addresses_are_blocked` (casos `::ffff:*`, `64:ff9b::*`) |
| GHSA-34r3-9m95-vq73 | Alta | Usuário alcançava o canal de plataforma do Azure (168.63.129.16) por busca web no servidor. | Endereço bloqueado explicitamente em `is_blocked_ip`, além de link-local (169.254.0.0/16). | `test_non_public_addresses_are_blocked` (168.63.129.16, 169.254.169.254) |
| GHSA-24c9-2m8q-qhmh | Alta | O callback OAuth baixava a URL da foto do provedor sem validar o destino e enviava o token de acesso. | `fetch_with_validated_redirects` valida o destino com `validate_public_url` antes de cada requisição. O token vai só na URL original. Timeout de 10 s, leitura limitada a `MAX_PICTURE_BYTES` (5 MiB). | `test_redirect_to_internal_host_is_refused_and_never_fetched`, `test_oauth_callback_uses_fixed_picture_pipeline` |
| GHSA-226f-f24g-524w | Alta | O download seguia redirecionamentos sem revalidar o destino. | `allow_redirects=False`; a função segue no máximo 3 saltos manualmente e revalida cada `Location` (relativo ou absoluto). Destino recusado levanta erro e a foto vira `/user.png`. | `test_redirect_to_internal_host_is_refused_and_never_fetched`, `test_relative_redirect_to_public_host_is_followed`, `test_redirect_loop_is_bounded`, `test_non_2xx_returns_none` |
| GHSA-3wgj-c2hg-vm6q | Alta | O tipo MIME vinha da extensão da URL e o conteúdo (inclusive SVG com script) virava data URI em `profile_image_url`. | `picture_data_uri` descobre o tipo pela assinatura dos bytes e aceita só PNG, JPEG, GIF e WebP até 5 MiB. SVG, HTML, vazio e grande demais viram `/user.png`. `mimetypes.guess_type` saiu do callback. | `test_raster_images_become_data_uri_by_content`, `test_svg_html_empty_and_oversized_are_rejected`, `test_oauth_callback_uses_fixed_picture_pipeline` |

Limites conhecidos das Own_Fix de SSRF: `validate_url` valida a URL inicial e a resolução DNS de agora. O loader resolve o nome de novo ao conectar (DNS rebinding, GHSA-h6x2-583h-x99r) e segue redirecionamentos por conta própria. O download da foto OAuth também resolve o nome de novo dentro do `aiohttp`; a janela de rebinding existe ali. Risco residual coberto por C1.

Prazo das Own_Fix: concluídas em 2026-12-03 (dentro do prazo de 7 dias para crítica e 14 dias para alta).

## 3. Controles compensatórios: severidade alta (36 itens restantes)

Prazo para correção em código: **2026-12-17** (14 dias, seção 7.4 da revisão). Responsável: Responsável de Segurança do Rocket Web. O controle precisa estar **em vigor e verificado antes do primeiro deploy**; até lá, o status é "Controle documentado, não verificado".

| Id | Controle compensatório (requisito de implantação) |
| --- | --- |
| C1 Rede | Container sem rota para faixas privadas, loopback, link-local e metadados de nuvem (política de saída por firewall ou rede do Docker). Desligar busca web e carregamento de URL (`ENABLE_RAG_WEB_SEARCH=false`, `ENABLE_RAG_WEB_LOADER_SSL_VERIFICATION` mantido) se a política de saída não puder ser aplicada. `ENABLE_RAG_LOCAL_WEB_FETCH=false`. |
| C2 Execução de código e ferramentas | `ENABLE_CODE_EXECUTION=false`, `ENABLE_CODE_INTERPRETER=false`. Permissões `workspace.tools`, `workspace.models` (criação), `workspace.knowledge` e `workspace.prompts` só para administradores. Conexões diretas desligadas. Usuário comum não cria tools, functions, pipelines. |
| C3 Conteúdo no navegador (XSS) | `ENABLE_SIGNUP=false`, login só por SSO e Allowed_Domains (já exigidos pelo fork) para limitar quem escreve conteúdo. Autoria de modelos, prompts e banners só por administradores. Cabeçalhos do `SecurityHeadersMiddleware` com CSP restritiva definida em implantação. Sem upload de HTML/SVG por usuários comuns. |
| C4 Controle de acesso (IDOR) | Instância tratada como de confiança entre usuários do mesmo domínio: sem compartilhamento público, `ENABLE_CHANNELS=false`, compartilhamento de conhecimento/arquivos desligado para usuários comuns. |
| C5 Conta e papel | Primeiro administrador criado antes de abrir o SSO ao domínio; depois dele, `DEFAULT_USER_ROLE=pending`. |

| Advisory | Componente | Controles |
| --- | --- | --- |
| GHSA-c6xv-rcvw-v685, GHSA-rh5x-h6pp-cjj6, GHSA-jrfp-m64g-pcwv | `routers/retrieval.py`, loaders (SSRF por redirecionamento) | C1 (**aberto em código**) |
| GHSA-9f4f-jv96-8766, GHSA-w7xj-8fx7-wfch, GHSA-vjm7-m4xh-7wrc, GHSA-xc8p-9rr6-97r2, GHSA-gf5m-wcrh-7928, GHSA-jwf8-pv5p-vhmc, GHSA-cqp4-qqvg-3787, GHSA-v8qj-hxv7-mgvv, GHSA-v2qm-5wxj-qhj7, GHSA-3856-3vxq-m6fc, GHSA-m8f9-9whg-f4xr | Frontend Svelte, `routers/audio.py` (XSS armazenado) | C3 |
| GHSA-3vv5-8xxp-4f55 | `Chat.svelte` (postMessage) | C3 |
| GHSA-4r2p-27mh-5m22, GHSA-482j-2pq6-q5w4, GHSA-cm35-v4vp-5xvx | Pyodide, Jupyter, conexões diretas | C2 |
| GHSA-7429-hxcv-268m, GHSA-p4fx-23fq-jfg6 | `routers/tools.py` | C2 |
| GHSA-9vvh-qmjx-p4q8, GHSA-hp5m-24vp-vq2q, GHSA-gfm2-xm6c-37qc, GHSA-4pcg-253r-rf9w, GHSA-vjqm-6gcc-62cr | Modelos, completions, passthrough | C2, C4 |
| GHSA-jjp7-g2jw-wh3j, GHSA-7r82-qhg4-6wvj, GHSA-4g37-7p2c-38r9, GHSA-r472-mw7m-967f, GHSA-26g9-27vm-x3q8, GHSA-vrhc-3fr6-pc3c | Arquivos, conhecimento, pastas | C4 |
| GHSA-jxwr-g6r6-j3fx, GHSA-hmjq-crxp-7rjw | Canais, memórias | C4 |
| GHSA-74h3-cxq7-vc5q | `socket/main.py` (session_id do chamador) | C2, C4 |
| GHSA-j3fw-wc48-29g3 | Escrita de arquivo por path traversal | Corrigido em 2026-12-04 (ver seção abaixo) |
| GHSA-h3ww-q6xx-w7x3 | Corrida do primeiro usuário (LDAP/OAuth) | C5 |

## 4. Controles compensatórios: médios e baixos

Prazo para correção em código: médios **2027-01-17** (45 dias); baixos **2027-03-03** (90 dias). Responsável: Responsável de Segurança do Rocket Web. Controles: C1 a C5 da seção 3.

| Componente | Advisories | Controles | Prazo |
| --- | --- | --- | --- |
| Frontend (XSS, URLs, CSRF por imagem, postMessage) | GHSA-8gh5-qqh8-hq3x, GHSA-fq3v-xjjx-95rc, GHSA-6gh2-q7cp-9qf6, GHSA-hcwp-82g6-8wxc, GHSA-j6w6-986j-2m2m, GHSA-r29h-37fj-x2w6, GHSA-wf9m-46cp-c6h6, GHSA-vmv4-587g-282m | C3 | 2027-01-17 |
| `routers/channels.py`, `models/channels.py`, `models/messages.py` | GHSA-7rjh-px4v-5w55, GHSA-c7wp-3qh5-55pv, GHSA-hmgr-67hw-j2cq, GHSA-jgj3-r8hr-9pjw, GHSA-wwhq-cx22-f7vv, GHSA-5gc6-xhv4-2wg6, GHSA-mj5r-jf49-m3w7, GHSA-73x5-h92w-xc2j (baixa) | C4 (`ENABLE_CHANNELS=false`) | médios 2027-01-17; baixa 2027-03-03 |
| `routers/files.py`, `routers/knowledge.py`, `routers/retrieval.py`, `retrieval/utils.py`, `utils/middleware.py`, `models/folders.py` | GHSA-26gm-93rw-cchf, GHSA-hr43-rjmr-7wmm, GHSA-6c2x-gcp3-gp73, GHSA-h36f-rqpx-j5wx, GHSA-65pg-qhhw-mxwg, GHSA-wch8-mhj5-9frg, GHSA-7r7x-gjvr-448g, GHSA-9cxp-636w-4997, GHSA-w9f8-gxf9-rhvw (baixa) | C4 | médios 2027-01-17; baixa 2027-03-03 |
| `routers/models.py`, `routers/ollama.py`, `routers/openai.py`, modelos e feedbacks | GHSA-mqq6-cqcx-38vg, GHSA-rcvp-6fgw-c7fh, GHSA-v6qf-75pr-p96m, GHSA-9rpj-v7hf-vv2w, GHSA-hm62-64q2-6gxw, GHSA-h2cw-7qw9-56xr, GHSA-jh9g-8jqw-m2qx, GHSA-rjmp-vjf2-qf4g | C2, C4 (modelos criados só por administradores) | 2027-01-17 |
| `routers/tools.py` | GHSA-3r7g-q6cg-q2vx | C2 | 2027-01-17 |
| Autenticação e chaves (`routers/auths.py`, `routers/users.py`, `routers/memories.py`) | GHSA-57q6-fvp4-pqmm, GHSA-7rw5-9f7q-xj36, GHSA-m69w-p7m4-585j | C5; Key_Validation_Endpoint já responde 401 sem dados de usuário; SSO elimina o formulário de login (`ENABLE_LOGIN_FORM=false`) e o ataque de tempo | 2027-01-17 |
| SSRF e filtros de URL | GHSA-82r6-c5jm-f3mw, GHSA-h6x2-583h-x99r, GHSA-qg3f-8x3j-ggf2 | C1 (**abertos em código**; `WEB_FETCH_FILTER_LIST` não deve ser usado como controle de segurança) | 2027-01-17 |
| Disponibilidade e caminho (`utils/misc.py`, cache) | GHSA-jqhh-cjmq-vmv6 (histórico cíclico), GHSA-j2c8-v969-8r5c (prefixo irmão em `/cache`) | Limite de recursos do container; nenhum diretório irmão com o mesmo prefixo do `CACHE_DIR` na imagem | 2027-01-17 |

Todos os itens das seções 3 e 4 (36 altos, 41 médios e 2 baixos) continuam **abertos em código**; o que existe é o controle compensatório documentado.

## 5. O que falta antes do primeiro deploy

1. Nomear o Responsável de Segurança do Rocket Web (titular e substituto).
2. Aplicar e verificar C1 a C5 na implantação, e registrar a evidência em `version-record.md`.
3. Próximas Own_Fix, em ordem: GHSA-j3fw-wc48-29g3 (path traversal), redirecionamento e DNS rebinding nos loaders (GHSA-rh5x, GHSA-c6xv, GHSA-jrfp), GHSA-h3ww (corrida do primeiro admin), IDOR de arquivos e conhecimento, XSS no frontend (sanitização de Markdown, Mermaid, pré-visualização de arquivo, banners).
4. Rodar o Provenance_Check e o Neutrality_Scan sobre o diff desta tarefa.
5. Atualizar `security-advisory-review.md` seção 8 (feito junto com esta tarefa) e repetir a revisão a cada semana.

## GHSA-j3fw-wc48-29g3: escrita e exclusão de arquivo por path traversal (pipelines)

- **Problema:** `routers/pipelines.py` gravava o arquivo enviado em `os.path.join(pasta, file.filename)` e depois o apagava pelo mesmo caminho. Um nome como `../../x.py` escrevia e apagava fora da pasta de upload.
- **Correção:** `safe_upload_filename` aceita só um nome simples `nome.py` (rejeita qualquer parte de diretório, barra invertida ou byte nulo) e `path_inside` confere que o caminho final fica dentro da pasta. As demais rotas validam o índice da conexão (`connection_index`, 400 em vez de 500), codificam o `pipeline_id` como um único segmento de URL (`safe_path_segment`, bloqueia `../`) e usam timeout de 30 s.
- **Testes:** `tests/unit/test_own_fixes.py` (nomes aceitos e rejeitados, contenção de caminho, segmento de URL, índice e a ligação nas rotas por AST).
