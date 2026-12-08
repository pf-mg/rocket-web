# Own_Fix, remoções e status final dos advisories (tarefas 9.2 e 15.3)

Registro do tratamento dos 87 advisories aplicáveis de `security-advisory-review.md` (1 crítico, 43 altos, 41 médios, 2 baixos). Requisitos 9.3, 9.4 e 2.12. Data inicial: 2026-12-03. Status finais: 2026-12-08 (tarefa 15.3 da spec `rocket-web-hardening`).

**Regra de proveniência.** Todas as correções abaixo foram escritas a partir da descrição do problema no advisory. Nenhum código de versão >= v0.6.6 foi consultado ou copiado. O código novo está em `backend/open_webui/utils/rocket_security.py` (só biblioteca padrão) e nos pontos de uso listados.

**Responsável de Segurança:** a seção 7.3 de `security-advisory-review.md` ainda não tem pessoa nomeada ("(a preencher)"). Isso bloqueia a assinatura formal da revisão e o primeiro deploy para usuários, mas não há mais item aplicável aberto.

## 1. Resumo

| Situação | Itens |
| --- | --- |
| **Corrigido** (Own_Fix com teste de regressão) | 67 |
| **Removido** (recurso retirado do fork, teste de ausência) | 20 |
| **Aberto** | 0 |

Os 87 itens aplicáveis estão fechados. Os controles compensatórios C1 a C5 (rede, execução de código e ferramentas, conteúdo no navegador, controle de acesso, conta e papel) foram **retirados**: eles existiam só enquanto as correções não estavam no código e nunca foram verificados em implantação. Nenhuma implantação depende mais deles.

Alguns itens são **endurecimento preventivo**: o caminho descrito no advisory não existe ou não era explorável na v0.6.5 (GHSA-j2c8, GHSA-26g9, GHSA-vrhc, GHSA-wch8, GHSA-vvxm, GHSA-jwf8, GHSA-hcwp, GHSA-fq3v). Mesmo assim o código foi endurecido e existe um teste que impede a volta do problema. Eles contam como Corrigido.

Itens fora do escopo desta lista: os 13 de "componente ausente" e os 67 "fora do intervalo" não mudaram. Os achados restantes de npm (Vite e SvelteKit) estão agendados na spec `rocket-web-svelte5`.

Os testes de cada item estão na coluna Status das tabelas abaixo e na tabela da seção 3.2 de `security-advisory-review.md`. Em 2026-12-08, a tarefa 15.3 achou GHSA-9cxp aberto de fato (acesso por metadado antigo do arquivo) e o corrigiu, com `test_ghsa_9cxp_removed_file_grants_no_access_through_stale_metadata`.

## 2. Own_Fix implementadas

| Advisory | Severidade | Problema | Abordagem | Teste (`tests/unit/test_own_fixes.py`) |
| --- | --- | --- | --- | --- |
| GHSA-2r4p-jpmg-48f4 | Crítica | `POST /ldap` passava a senha do formulário direto ao bind (senha vazia viraria bind anônimo). | **Removido (LDAP removido).** A rota `/api/v1/auths/ldap`, `admin/config/ldap*`, a configuração e a dependência `ldap3` saíram na tarefa 6.6. A função `is_acceptable_ldap_password` e seus testes foram apagados. | `tests/unit/test_removed_ldap.py` (rotas respondem 404) |
| GHSA-8jjp-r2w2-4v22 | Alta | Qualquer usuário verificado listava e parava tarefas de outros usuários. | `tasks.py` guarda o dono (`task_owners`, preenchido com `metadata["user_id"]` em `create_task`) e o limpa ao fim da tarefa. `POST /api/tasks/stop/{id}` só aceita o dono ou admin (404 caso contrário, sem revelar a existência). `GET /api/tasks` filtra a lista pelo mesmo critério. Tarefa sem dono registrado: só admin. | `test_task_access_owner_admin_and_unknown`, `test_tasks_visible_only_own`, `test_stop_and_list_endpoints_enforce_ownership`, `test_chat_task_creation_records_owner` |
| GHSA-4v7r-f4w8-8972 | Alta | `validate_url` bloqueava só o que `validators` chamava de privado e aceitava qualquer esquema válido. Loopback, link-local (metadados de nuvem), CGNAT e IPv6 especiais passavam. | `validate_public_url` aceita só `http`/`https`, sem credenciais na URL, e exige que **todos** os endereços resolvidos sejam globais (`ipaddress.is_global`, mais multicast, loopback, link-local, não especificado). `validate_url` usa essa função quando `ENABLE_RAG_LOCAL_WEB_FETCH` está desligado. | `test_non_public_addresses_are_blocked`, `test_public_addresses_are_allowed`, `test_validate_public_url_rejects_if_any_address_is_private`, `test_validate_public_url_scheme_and_credentials`, `test_validate_public_url_unresolvable_host_is_rejected`, `test_web_loader_validate_url_uses_shared_validator` |
| GHSA-8w7q-q5jp-jvgx | Alta | Bypass do `validate_url` por formas alternativas de endereço. | Mesma função: IPv4 mapeado em IPv6, NAT64 (`64:ff9b::/96`), 6to4 e Teredo são desembrulhados e avaliados como IPv4 (ou bloqueados). Endereço não interpretável é bloqueado. | `test_non_public_addresses_are_blocked` (casos `::ffff:*`, `64:ff9b::*`) |
| GHSA-34r3-9m95-vq73 | Alta | Usuário alcançava o canal de plataforma do Azure (168.63.129.16) por busca web no servidor. | Endereço bloqueado explicitamente em `is_blocked_ip`, além de link-local (169.254.0.0/16). | `test_non_public_addresses_are_blocked` (168.63.129.16, 169.254.169.254) |
| GHSA-c6xv-rcvw-v685 | Alta | `process/web` e `process/youtube` aceitavam qualquer URL. | As duas rotas chamam `validate_url` antes de qualquer conexão e respondem 400 "URL não permitida" (o motivo vai para o log, sem a URL). | `test_process_web_redirect_to_internal_target_is_400_and_never_fetched`, `test_process_url_routes_refuse_internal_destinations_with_generic_message` |
| GHSA-rh5x-h6pp-cjj6, GHSA-82r6-c5jm-f3mw | Alta, média | O loader seguia redirecionamentos sem revalidar (páginas e imagens remotas). | `SafeWebBaseLoader._fetch` usa `safe_get` (redirecionamentos manuais, cada salto revalidado). O download de imagem de `routers/images.py` usa `safe_get_sync` e não envia a chave do provedor. A foto OAuth usa `safe_get`, com o token só na origem original. | `test_web_loader_fetch_follows_public_page_and_blocks_redirect`, `test_image_url_download_uses_safe_client`, `test_redirect_to_internal_target_is_refused` |
| GHSA-jrfp-m64g-pcwv | Alta | O carregador Playwright seguia redirecionamentos e sub-recursos para dentro da rede. | `page.route("**/*")` aplica `validate_destination` a cada requisição de navegação e sub-recurso e aborta as internas. Antes disso, `_safe_process_url` valida o destino, para que a verificação do certificado não conecte a um endereço interno. Limite: com `PLAYWRIGHT_WS_URL` o navegador remoto resolve o DNS por conta própria. | `test_playwright_route_guard_aborts_internal_requests`, `test_safe_requests_checks_destination_before_ssl_probe` |
| GHSA-h6x2-583h-x99r | Média | DNS rebinding entre a validação e a conexão. | `safe_get` conecta no IP validado (resolvedor fixado, nome original no SNI e no `Host`). | `test_dns_rebinding_does_not_connect_to_internal_address` |
| GHSA-qg3f-8x3j-ggf2 | Média | `get_filtered_results` comparava o fim da string do host (`endswith`). | Usa `host_allowed`, por rótulos inteiros; credenciais, caminho e consulta não entram. | `test_filtered_results_compare_whole_labels`, `test_host_filter_matches_label_model` |
| GHSA-24c9-2m8q-qhmh | Alta | O callback OAuth baixava a URL da foto do provedor sem validar o destino e enviava o token de acesso. | `fetch_with_validated_redirects` valida o destino com `validate_public_url` antes de cada requisição. O token vai só na URL original. Timeout de 10 s, leitura limitada a `MAX_PICTURE_BYTES` (5 MiB). | `test_redirect_to_internal_host_is_refused_and_never_fetched`, `test_oauth_callback_uses_fixed_picture_pipeline` |
| GHSA-226f-f24g-524w | Alta | O download seguia redirecionamentos sem revalidar o destino. | `allow_redirects=False`; a função segue no máximo 3 saltos manualmente e revalida cada `Location` (relativo ou absoluto). Destino recusado levanta erro e a foto vira `/user.png`. | `test_redirect_to_internal_host_is_refused_and_never_fetched`, `test_relative_redirect_to_public_host_is_followed`, `test_redirect_loop_is_bounded`, `test_non_2xx_returns_none` |
| GHSA-3wgj-c2hg-vm6q | Alta | O tipo MIME vinha da extensão da URL e o conteúdo (inclusive SVG com script) virava data URI em `profile_image_url`. | `picture_data_uri` descobre o tipo pela assinatura dos bytes e aceita só PNG, JPEG, GIF e WebP até 5 MiB. SVG, HTML, vazio e grande demais viram `/user.png`. `mimetypes.guess_type` saiu do callback. | `test_raster_images_become_data_uri_by_content`, `test_svg_html_empty_and_oversized_are_rejected`, `test_oauth_callback_uses_fixed_picture_pipeline` |

Desde a tarefa 9.2, os downloads de URLs vindas de usuários passam por `rocket_safe_fetch` (IP fixado, redirecionamentos revalidados). A foto OAuth também. Os loaders de serviços externos (Firecrawl, Tavily) recebem só URLs já validadas. A política de saída de rede do contêiner (antigo controle C1) deixa de ser necessária para fechar esses itens e fica só como defesa em profundidade opcional.

Prazo das Own_Fix: concluídas em 2026-12-03 (dentro do prazo de 7 dias para crítica e 14 dias para alta).

## 3. Itens Removidos (20)

| Advisory | Severidade | Status |
| --- | --- | --- |
| GHSA-2r4p-jpmg-48f4 | Crítica | Removido (LDAP removido, tarefa 6.6) |
| GHSA-cm35-v4vp-5xvx | Alta | Removido (conexões diretas, 6.5; test_removed_direct_connections.py) |
| GHSA-7429-hxcv-268m | Alta | Removido (ferramentas, 6.2; test_removed_tools_functions.py) |
| GHSA-jxwr-g6r6-j3fx | Alta | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| GHSA-3856-3vxq-m6fc | Alta | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| GHSA-4pcg-253r-rf9w | Alta | Removido (ferramentas, 6.2) e corrigido (10.4; `tool_ids` ignorado, cadeia de modelos conferida) |
| GHSA-p4fx-23fq-jfg6 | Alta | Removido (ferramentas, 6.2; test_removed_tools_functions.py) |
| GHSA-482j-2pq6-q5w4 | Alta | Removido (execução de código, 6.3; test_removed_code_execution.py) |
| GHSA-4r2p-27mh-5m22 | Alta | Removido (Pyodide e execução de código, 6.3 e 7.2; test_removed_code_execution.py, removed-packages.test.mjs) |
| GHSA-7rjh-px4v-5w55 | Média | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| GHSA-c7wp-3qh5-55pv | Média | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| GHSA-hmgr-67hw-j2cq | Média | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| GHSA-rcvp-6fgw-c7fh | Média | Removido (Ollama, 6.4; test_removed_ollama.py) |
| GHSA-jgj3-r8hr-9pjw | Média | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| GHSA-wwhq-cx22-f7vv | Média | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| GHSA-5gc6-xhv4-2wg6 | Média | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| GHSA-9rpj-v7hf-vv2w | Média | Removido (Ollama, 6.4; test_removed_ollama.py) |
| GHSA-mj5r-jf49-m3w7 | Média | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |
| GHSA-3r7g-q6cg-q2vx | Média | Removido (ferramentas, 6.2; test_removed_tools_functions.py) |
| GHSA-73x5-h92w-xc2j | Baixa | Removido (canais, 6.1; test_removed_channels.py (rotas 404)) |

## 4. Itens Corrigidos (67)

| Advisory | Severidade | Status |
| --- | --- | --- |
| GHSA-9f4f-jv96-8766 | Alta | Corrigido (13.2, markdown-components.test.mjs::renderHtmlToken never returns unsanitized html; sanitize.property.test.mjs, Propriedade 2) |
| GHSA-w7xj-8fx7-wfch | Alta | Corrigido (13.2, markdown-components.test.mjs::sanitizeEditorContent strips script from rich text) |
| GHSA-c6xv-rcvw-v685 | Alta | Corrigido (9.2, `rocket_safe_fetch`) |
| GHSA-vjm7-m4xh-7wrc | Alta | Corrigido (13.2, markdown-components.test.mjs::embedSandbox never allows same origin, every iframe uses a sandbox without allow-same-origin) |
| GHSA-xc8p-9rr6-97r2 | Alta | Corrigido (13.2, markdown-components.test.mjs::embedSandbox never allows same origin; `srcdoc` de citação sanitizado) |
| GHSA-jjp7-g2jw-wh3j | Alta | Corrigido (10.2, test_acl_cross_user_property::retrieval) |
| GHSA-gf5m-wcrh-7928 | Alta | Corrigido (13.3, html-sinks.test.mjs::renderMarkdownHtml converts first, then sanitizes) |
| GHSA-7r82-qhg4-6wvj | Alta | Corrigido (10.2, test_acl_cross_user_property::retrieval) |
| GHSA-9vvh-qmjx-p4q8 | Alta | Corrigido (10.4, test_completion_allowed_iff_every_link_accessible; `model_chain_accessible` em todos os canais de completion) |
| GHSA-hp5m-24vp-vq2q | Alta | Corrigido (10.4, test_ghsa_hp5m_openai_passthrough_requires_accessible_model; o passthrough exige modelo registrado e cadeia legível para não-admin) |
| GHSA-j3fw-wc48-29g3 | Alta | Corrigido (Own_Fix, 2026-12-04; test_own_fixes.py, nomes de arquivo e contenção de caminho de pipelines) |
| GHSA-jwf8-pv5p-vhmc | Alta | Corrigido (endurecimento preventivo: a base não tem prévia de Excel com `{@html}`; html-sinks.test.mjs::every {@html} in src/ is sanitized or allowlisted) |
| GHSA-hmjq-crxp-7rjw | Alta | Corrigido (10.5, test_other_users_object_gets_403_or_404[memories]; memórias: rotas só do chamador; update e delete de memória alheia dão 404/False sem tocar a coleção vetorial) |
| GHSA-m8f9-9whg-f4xr | Alta | Corrigido (12.3, test_ghsa_m8f9_audio_extension_comes_from_fixed_list) |
| GHSA-4v7r-f4w8-8972 | Alta | Corrigido (9.2, `rocket_safe_fetch`) · confirmado no código |
| GHSA-24c9-2m8q-qhmh | Alta | Corrigido (9.2, test_own_fixes.py::test_redirect_to_internal_host_is_refused_and_never_fetched, test_oauth_callback_uses_fixed_picture_pipeline) · confirmado no código |
| GHSA-gfm2-xm6c-37qc | Alta | Corrigido (10.4, test_completion_allowed_iff_every_link_accessible[api-chat]; cadeia conferida em `/api/chat/completions`) |
| GHSA-4g37-7p2c-38r9 | Alta | Corrigido (10.2, test_acl_cross_user_property::retrieval) |
| GHSA-8jjp-r2w2-4v22 | Alta | Corrigido (tarefa 9.2 anterior, test_own_fixes.py::test_stop_and_list_endpoints_enforce_ownership) · confirmado no código |
| GHSA-8w7q-q5jp-jvgx | Alta | Corrigido (9.2, `rocket_safe_fetch`) |
| GHSA-rh5x-h6pp-cjj6 | Alta | Corrigido (9.2, `rocket_safe_fetch`) |
| GHSA-3wgj-c2hg-vm6q | Alta | Corrigido (tarefa 9.2 anterior, test_own_fixes.py::test_svg_html_empty_and_oversized_are_rejected) · confirmado no código |
| GHSA-r472-mw7m-967f | Alta | Corrigido (10.3, test_ghsa_r472_knowledge_create_drops_unreadable_file_ids; `file_ids_accessible` em create, update, file/add e batch; a v0.6.5 não tem anexo de arquivo em pasta) |
| GHSA-cqp4-qqvg-3787 | Alta | Corrigido (13.3, html-sinks.test.mjs::renderMarkdownHtml converts first, then sanitizes) |
| GHSA-26g9-27vm-x3q8 | Alta | Corrigido (endurecimento preventivo: o ramo de chat compartilhado não existe na v0.6.5; test_ghsa_26g9_vrhc_guard_unrelated_user_has_no_file_access) |
| GHSA-h3ww-q6xx-w7x3 | Alta | Corrigido (11.3, test_advisories_backend::test_ghsa_h3ww_*) |
| GHSA-3vv5-8xxp-4f55 | Alta | Corrigido (13.3, advisories.test.mjs::GHSA-3vv5 guard: postMessage handler ignores other origins; GHSA-3vv5: action:submit and input:prompt:submit need user confirmation) |
| GHSA-226f-f24g-524w | Alta | Corrigido (tarefa 9.2 anterior, test_own_fixes.py::test_redirect_to_internal_host_is_refused_and_never_fetched, test_redirect_loop_is_bounded) · confirmado no código |
| GHSA-vrhc-3fr6-pc3c | Alta | Corrigido (endurecimento preventivo: o vínculo arquivo-chat não existe na v0.6.5; test_ghsa_26g9_vrhc_guard_unrelated_user_has_no_file_access) |
| GHSA-v8qj-hxv7-mgvv | Alta | Corrigido (13.3, advisories.test.mjs::GHSA-v8qj: mermaid runs with securityLevel strict and its SVG is shown as an image) |
| GHSA-vjqm-6gcc-62cr | Alta | Corrigido (10.4, test_ghsa_vjqm_forged_model_knowledge_is_filtered_on_create; `meta.knowledge` filtrado na criação, na atualização e na execução pelo dono do modelo) |
| GHSA-v2qm-5wxj-qhj7 | Alta | Corrigido (11.4 e 13.3, test_ghsa_v2qm_model_profile_image_rejects_executable_and_external_urls, test_profile_image.py; advisories.test.mjs::GHSA-j6w6 / GHSA-v2qm) |
| GHSA-jrfp-m64g-pcwv | Alta | Corrigido (9.2, `rocket_safe_fetch`) |
| GHSA-74h3-cxq7-vc5q | Alta | Corrigido (12.4, test_ghsa_74h3_foreign_session_id_in_chat_body_is_ignored, test_ghsa_74h3_own_session_id_still_receives_events) |
| GHSA-34r3-9m95-vq73 | Alta | Corrigido (9.2, `rocket_safe_fetch`) |
| GHSA-8gh5-qqh8-hq3x | Média | Corrigido (10.2, test_ghsa_8gh5_uploaded_html_and_svg_are_not_served_inline) |
| GHSA-26gm-93rw-cchf | Média | Corrigido (10.3, test_ghsa_26gm_*; remover da base só apaga o arquivo se o chamador tem escrita nele) |
| GHSA-vvxm-vxmr-624h | Média | Corrigido (12.3, endurecimento: a travessia de diretório não era alcançável na v0.6.5, mas a extensão vinha do cliente; test_ghsa_vvxm_audio_path_has_no_client_controlled_segments) |
| GHSA-hr43-rjmr-7wmm | Média | Corrigido (10.5, test_ghsa_hr43_folder_form_ignores_extra_fields; `FolderForm` com `extra="ignore"`) |
| GHSA-6c2x-gcp3-gp73 | Média | Corrigido (10.2, test_acl_cross_user_property::retrieval) |
| GHSA-h36f-rqpx-j5wx | Média | Corrigido (10.2, test_acl_cross_user_property::retrieval) |
| GHSA-mqq6-cqcx-38vg | Média | Corrigido (10.4, test_other_users_object_gets_403_or_404[models]; `POST /models/create` sobre modelo existente exige escrita) |
| GHSA-82r6-c5jm-f3mw | Média | Corrigido (9.2, `rocket_safe_fetch`) |
| GHSA-fq3v-xjjx-95rc | Média | Corrigido (13.3, endurecimento: `AccountPending.svelte` não tem mais `{@html}`; html-sinks.test.mjs::every {@html} in src/ is sanitized or allowlisted) |
| GHSA-6gh2-q7cp-9qf6 | Média | Corrigido (11.4, test_ghsa_6gh2_profile_image_rejects_executable_schemes) |
| GHSA-hcwp-82g6-8wxc | Média | Corrigido (endurecimento preventivo: a base não tem prévia de Office/DOCX com `{@html}`; html-sinks.test.mjs::every {@html} in src/ is sanitized or allowlisted) |
| GHSA-j6w6-986j-2m2m | Média | Corrigido (11.4 e 13.3, test_ghsa_j6w6_profile_image_external_url_is_not_stored_as_is; advisories.test.mjs::GHSA-j6w6: ProfileImage does not load images from other origins) |
| GHSA-57q6-fvp4-pqmm | Média | Corrigido (11.1, test_x_api_key_equivalent_to_authorization; `extract_api_credential` lê `Authorization` e `x-api-key` com a mesma política de chave e as mesmas restrições de endpoint) |
| GHSA-r29h-37fj-x2w6 | Média | Corrigido (13.3, SVG como `<img>`; html-sinks.test.mjs::svgToImgSrc: SVG text becomes an inert data: URI) |
| GHSA-jh9g-8jqw-m2qx | Média | Corrigido (10.4, test_ghsa_h2cw_jh9g_*; `GET /models/model` e `/api/models` omitem prompt de sistema e `params` de quem só lê) |
| GHSA-v6qf-75pr-p96m | Média | Corrigido (10.4, test_ghsa_v6qf_bypass_filter_query_parameter_is_ignored; `bypass_filter` não é mais parâmetro da rota) |
| GHSA-h2cw-7qw9-56xr | Média | Corrigido (10.4, test_ghsa_h2cw_jh9g_*; leitor sem escrita recebe `params` vazio) |
| GHSA-rjmp-vjf2-qf4g | Média | Corrigido (10.5, test_created_rows_belong_to_caller[feedbacks]; `FeedbackForm` com `extra="ignore"`; `user_id` e `id` vêm da sessão) |
| GHSA-65pg-qhhw-mxwg | Média | Corrigido (10.2, test_ghsa_65pg_rag_status_requires_authentication) |
| GHSA-m69w-p7m4-585j | Média | Corrigido (10.5, test_ghsa_m69w_memory_embeddings_require_authentication; `GET /memories/ef` exige usuário verificado) |
| GHSA-wch8-mhj5-9frg | Média | Corrigido (10.4, test_ghsa_wch8_image_url_with_foreign_file_id_is_dropped; a v0.6.5 não resolve `image_url` no servidor, a referência a arquivo ilegível é removida das mensagens) |
| GHSA-j2c8-v969-8r5c | Média | Corrigido (12.2, endurecimento; não reproduzia com Starlette 1.10; rota própria com `is_relative_to`, test_cache_route.py e Propriedade 10) |
| GHSA-7rw5-9f7q-xj36 | Média | Corrigido (11.2, test_ghsa_7rw5_login_time_independent_of_account_existence; uma comparação bcrypt por tentativa, com hash fictício quando a conta não existe ou está inativa, e 403 imediato com `ENABLE_LOGIN_FORM=false`) |
| GHSA-7r7x-gjvr-448g | Média | Corrigido (10.3, test_ghsa_7r7x_upload_into_foreign_knowledge_requires_write; `file_metadata.knowledge_id` exige escrita na base) |
| GHSA-qg3f-8x3j-ggf2 | Média | Corrigido (9.2, `rocket_safe_fetch`) |
| GHSA-h6x2-583h-x99r | Média | Corrigido (9.2, `rocket_safe_fetch`) |
| GHSA-jqhh-cjmq-vmv6 | Média | Corrigido (12.1, test_cyclic_history_terminates_without_repeated_ids; conjunto de visitados e profundidade máxima 10 000) |
| GHSA-9cxp-636w-4997 | Média | Corrigido (15.3, `has_access_to_file` exige que o arquivo ainda esteja em `data.file_ids` da base; test_ghsa_9cxp_removed_file_grants_no_access_through_stale_metadata) |
| GHSA-hm62-64q2-6gxw | Média | Corrigido (10.4, test_out_of_range_backend_index_is_refused, test_disabled_backend_index_is_refused, test_ghsa_hm62_*; `get_connection` responde 404) |
| GHSA-wf9m-46cp-c6h6 | Média | Corrigido (13.2, markdown-components.test.mjs::safeLinkHref blocks script schemes and keeps normal links) |
| GHSA-vmv4-587g-282m | Média | Corrigido (11.4, advisories.test.mjs::GHSA-vmv4: ?q= only fills the input, never submits) |
| GHSA-w9f8-gxf9-rhvw | Baixa | Corrigido (10.2, test_acl_cross_user_property::retrieval) |

## 5. O que falta antes do primeiro deploy

1. Nomear o Responsável de Segurança do Rocket Web (titular e substituto).
2. Varreduras finais na imagem e na pilha (tarefas 16.2 e 16.3 da spec): Trivy, Semgrep, `pip-audit`, `npm audit`, ZAP baseline e E2E.
3. Rodar o Provenance_Check e o Neutrality_Scan sobre o diff final.
4. Repetir a revisão de advisories toda semana (seção 7 da revisão).

## GHSA-j3fw-wc48-29g3: escrita e exclusão de arquivo por path traversal (pipelines)

- **Problema:** `routers/pipelines.py` gravava o arquivo enviado em `os.path.join(pasta, file.filename)` e depois o apagava pelo mesmo caminho. Um nome como `../../x.py` escrevia e apagava fora da pasta de upload.
- **Correção:** `safe_upload_filename` aceita só um nome simples `nome.py` (rejeita qualquer parte de diretório, barra invertida ou byte nulo) e `path_inside` confere que o caminho final fica dentro da pasta. As demais rotas validam o índice da conexão (`connection_index`, 400 em vez de 500), codificam o `pipeline_id` como um único segmento de URL (`safe_path_segment`, bloqueia `../`) e usam timeout de 30 s.
- **Testes:** `tests/unit/test_own_fixes.py` (nomes aceitos e rejeitados, contenção de caminho, segmento de URL, índice e a ligação nas rotas por AST).

## Estado inicial dos testes (tarefa 4 da spec de endurecimento)
Execução no código atual (branch `main`), antes de qualquer correção da spec `rocket-web-hardening`.

- **Backend:** `pytest tests/unit tests/property -q` dá 266 passed, 39 xfailed, 0 errors, 0 xpassed (329 s). Com `--runxfail`, os mesmos 39 testes falham, pelo motivo esperado (sem erro de preparação): 39 failed, 266 passed (335 s).
- **Frontend:** `npm run test:frontend` dá 11 passed, 0 failed, 0 skipped (2,6 s). Os testes de exploração do frontend (Propriedade 2 e advisories) são wrappers de falha esperada e passam por falharem no código atual.
- Os testes de preservação (3.1 e 3.2) passam.
- Mais lentos: `test_brand_build_property.py` (40 s), `test_message_cycle_property.py` (23 s), `test_advisories_backend.py` (22 s de preparação e 18 s do teste de tempo do login), `test_neutrality_scan_property.py` (19 s), `test_acl_cross_user_property.py` (até 13 s por caso).

### Falhas esperadas (backend)
| Teste | Advisory ou cláusula | Contraexemplo | Tarefa que corrige |
| --- | --- | --- | --- |
| `test_compose_ports_and_names.py::test_production_compose_ports_names_and_volumes` | 1.1 a 1.4 | `no service named 'app'; services=['postgres', 'rocket-web']` | 5.1, 5.2 |
| `test_removed_features_property.py::test_removed_feature_paths_return_404` | 1.5 | `GET /api/v1/channels` anônimo devolve 403 em vez de 404 | 6.1 a 6.6 |
| `test_safe_fetch_destination_property.py::test_redirect_to_internal_target_is_refused` | GHSA-rh5x, GHSA-c6xv | o redirecionamento chegou ao alvo interno (`hits=['/r', '/secret']`) | 9.1, 9.2 |
| `test_safe_fetch_destination_property.py::test_dns_rebinding_does_not_connect_to_internal_address` | GHSA-jrfp | conexão ao IP interno após a validação (`hits=['/']`) | 9.1, 9.2 |
| `test_host_filter_property.py::test_host_filter_matches_label_model` | filtro de host (2.7) | `('https://example', ['example'])` | 9.1 |
| `test_acl_cross_user_property.py::test_other_users_object_gets_403_or_404[models, memories]` | 1.8 | B recebe 200 em `models/model` e `memories/{id}/update` de A | 10.4, 10.5 |
| `test_acl_cross_user_property.py::test_other_users_object_is_untouched_and_not_leaked[retrieval, memories]` | 1.8 | `process/file` e `memories/update` de B mudam o arquivo e o vector store de A | 10.2, 10.5 |
| `test_acl_cross_user_property.py::test_created_rows_belong_to_caller[feedbacks, models]` | GHSA-rjmp | `user_id` do corpo vira dono do feedback; modelo criado aponta para objetos privados de A | 10.4, 10.5 |
| `test_model_chain_property.py::test_completion_allowed_iff_every_link_accessible[openai, openai-bypass-filter, api-chat]` | 1.9 | cadeia `public, shared, private, public` chega ao provedor com status 200 | 10.4 |
| `test_model_chain_property.py::test_model_chain_accessible_function` | 1.9 | `ImportError: cannot import name 'rocket_acl'` (módulo ainda não existe, falha esperada) | 10.1 |
| `test_model_chain_property.py::test_out_of_range_backend_index_is_refused` | 1.9 | índice 2 via `models`: status 599 | 10.4 |
| `test_model_chain_property.py::test_disabled_backend_index_is_refused` | 1.9 | índice 1 desligado via `models`: status 200 | 10.4 |
| `test_api_key_header_property.py::test_x_api_key_equivalent_to_authorization` | GHSA-57q6 | `/api/v1/memories/`, chave `sk-0`: `Authorization` dá 401 e `x-api-key` dá 403 | 11.1 |
| `test_message_cycle_property.py::test_cyclic_history_terminates_without_repeated_ids` | GHSA-jqhh | `get_message_list` não terminou em 3 s | 12.1 (corrigido) |
| `test_advisories_backend.py::test_ghsa_7rw5_login_time_independent_of_account_existence` | GHSA-7rw5 | mediana 341,1 ms (conta existente) contra 9,8 ms (inexistente), 97 % de diferença | 11.2 (corrigido) |
| `test_advisories_backend.py::test_ghsa_h3ww_simultaneous_first_logins_create_one_admin` | GHSA-h3ww | 20 logins simultâneos geraram 20 admins | 11.3 (corrigido) |
| `test_advisories_backend.py::test_ghsa_74h3_foreign_session_id_in_chat_body_is_ignored` | GHSA-74h3 | eventos emitidos para `foreign-sid-of-user-b` | 12.4 |
| `test_advisories_backend.py::test_ghsa_m8f9_audio_extension_comes_from_fixed_list` | GHSA-m8f9 | arquivo gravado como `<uuid>.html` | 12.3 |
| `test_advisories_backend.py::test_ghsa_vvxm_audio_path_has_no_client_controlled_segments` | GHSA-vvxm | extensão controlada pelo cliente no nome (`<uuid>.a`) | 12.3 |
| `test_advisories_backend.py::test_ghsa_6gh2_profile_image_rejects_executable_schemes[3 casos]` | GHSA-6gh2 | guardados `javascript:alert(1)`, `data:text/html;...` e `data:image/svg+xml;...` | 11.4 (corrigido) |
| `test_advisories_backend.py::test_ghsa_j6w6_profile_image_external_url_is_not_stored_as_is` | GHSA-j6w6 | guardada `http://attacker.example/pixel.png?uid=1` | 11.4 (corrigido) |
| `test_advisories_backend.py::test_ghsa_v2qm_model_profile_image_rejects_executable_and_external_urls[4 casos]` | GHSA-v2qm | modelo guarda `javascript:`, `data:text/html`, `data:image/svg+xml` e URL externa | 11.4 (corrigido) |
| `test_advisories_backend.py::test_ghsa_m69w_memory_embeddings_require_authentication` | GHSA-m69w | resposta 200 com embeddings, sem token | 10.5 |

### Falhas esperadas (frontend)
Os testes de `tests/frontend/sanitize.property.test.mjs` (Propriedade 2, por componente: banner, placeholder, notification e outros) e de `tests/frontend/advisories.test.mjs` registram o código atual como falha esperada. A tarefa 13 troca os wrappers por asserções diretas.

### Observações sobre o estado inicial
- **Propriedade 10 (cache, GHSA-j2c8):** o teste passa no código atual (não está entre as falhas). O `StaticFiles` do Starlette 1.10 já bloqueia o prefixo irmão (`cache-irmao`), `..` e links simbólicos. A tarefa 12.2 deixa de ser correção de falha e vira endurecimento (rota própria com `is_relative_to`), com o teste mantido como guarda.
- **Tarefa 2.3, parte (a):** o caso do redirecionamento por IP literal e a foto do OAuth já passam por uma Own_Fix anterior. Só os casos de redirecionamento por nome (`dotted`) e de DNS rebinding falham.
- **Tarefa 2.7 (GHSA-57q6):** a v0.6.5 nunca lê `x-api-key` como credencial, então o defeito é a inconsistência entre os dois cabeçalhos (401 contra 403), e não um desvio de autenticação.
- **GHSA-vvxm:** a travessia de diretório não é alcançável no código atual. O teste falha só porque a extensão vem do cliente, o que a tarefa 12.3 corrige.
- **Correção de teste (sem mudança de comportamento):** `tests/unit/test_own_fixes.py::test_svg_html_empty_and_oversized_are_rejected` ganhou `ids=` curtos. O id gerado para o caso de bytes grandes passava de 32 767 caracteres e estourava o limite de variável de ambiente do Windows (`PYTEST_CURRENT_TEST`), o que causava 4 erros.

### Tarefa 10.2
- Corrigidos e removidos da lista de falhas esperadas: retrieval em 	est_acl_cross_user_property.py, GHSA-8gh5 e GHSA-65pg em 	est_advisories_backend.py.
- GHSA-26g9 (ramo de chat compartilhado) e GHSA-vrhc (vínculo arquivo-chat) não têm código correspondente na v0.6.5; ficam marcados como corrigidos por ausência do ramo, com a autorização por dono, admin e base lida.
### Tarefa 10.3
- `routers/knowledge.py` passa a usar `require_read` e `require_write`: base inexistente ou invisível dá 404, base só legível dá 403 (antes, 400 em quase tudo e `GET /knowledge/{id}` devolvia 200 vazio ou 401). `GET /knowledge/{id}` de base alheia dá 404.
- GHSA-r472: `create` e `update` filtram `data.file_ids` com `file_ids_accessible`. `file/add`, `file/update` e `files/batch/add` dão 404 para arquivo ilegível. A v0.6.5 não tem anexo de arquivo em pasta (`routers/folders.py` só trata nome, pai e expansão), então não havia onde filtrar nas pastas; `extra="ignore"` do `FolderForm` fica para a tarefa 10.5.
- GHSA-26gm: `file/remove` e `file/update` exigem que o arquivo esteja na base e seja legível. Remover da base só apaga o arquivo e a coleção `file-<id>` se o chamador tem escrita no arquivo (`can_write`). Caso contrário o arquivo só sai da base.
- GHSA-7r7x: `POST /files/` com `file_metadata.knowledge_id` exige escrita na base (404 ou 403). A v0.6.5 não lê esse campo para vincular o arquivo, então a checagem é preventiva.
- Consequência da tarefa 10.2: `process/file` exige escrita no arquivo, então adicionar a uma base um arquivo que o usuário só pode ler é recusado (403 ou 404). Mantido de propósito. Erros 403 e 404 de `process_file` agora passam sem virar 400.
- Removidos da lista de falhas esperadas: `knowledge` em `test_other_users_object_gets_403_or_404`, em `test_other_users_object_is_untouched_and_not_leaked` (já passava) e em `test_created_rows_belong_to_caller`. A linha de base de preservação não mudou.

### Tarefa 10.4
- `routers/openai.py`: a rota `POST /openai/chat/completions` não tem mais o parâmetro `bypass_filter` (GHSA-v6qf). A função interna `generate_chat_completion(request, form_data, user, bypass_filter=False)` continua para chamadas do servidor. Com `bypass_filter` falso, `model_chain_accessible` confere todos os elos da cadeia `base_model_id` (GHSA-9vvh, GHSA-gfm2); modelo sem registro só passa para admin. A rota de passthrough `/openai/{path}` exige, para não-admin, um `model` registrado cuja cadeia seja legível, senão 403 (GHSA-hp5m).
- `get_connection(request, idx)`: índice não inteiro, negativo, fora da lista ou de conexão desligada responde 404, em `GET /openai/models/{idx}`, em completions e no passthrough (GHSA-hm62). Antes o índice fora da lista dava 500 e o negativo apontava para o fim da lista.
- `main.py`, `/api/chat/completions`: `model_chain_accessible` para qualquer papel (exceto `BYPASS_MODEL_ACCESS_CONTROL`), e `filter_message_file_refs` remove partes `image_url` que citam `/api/v1/files/<id>` ilegível (GHSA-wch8). A v0.6.5 não resolve `image_url` de arquivo no servidor, então o filtro é preventivo. `tool_ids` já era ignorado desde a tarefa 6.2 (GHSA-4pcg).
- `routers/models.py` usa `require_read` e `require_write`: modelo alheio e invisível dá 404, só leitura em operação de escrita dá 403 (antes 200 nulo, 400 e 401). `POST /models/create` sobre id existente exige escrita (GHSA-mqq6); id existente e gravável dá 400. `base_model_id` que o usuário não lê dá 404, e `meta.knowledge` é filtrado por leitura em create e update (GHSA-vjqm). Em tempo de execução, `process_chat_payload` filtra `meta.knowledge` pelo que o dono do modelo lê, então quem usa um modelo compartilhado não precisa de acesso à base.
- GHSA-h2cw e GHSA-jh9g: `GET /models/model` e a lista de `/api/models` devolvem `params` vazio (sem prompt de sistema) a quem só lê o modelo. Dono, admin e quem tem escrita recebem tudo. Consequência: o chat de um leitor não vê `info.params` do modelo compartilhado no navegador; o servidor continua aplicando os `params`.
- Removidos da lista de falhas esperadas: `models` em `test_other_users_object_gets_403_or_404` e em `test_created_rows_belong_to_caller`, os três canais de `test_completion_allowed_iff_every_link_accessible`, `test_out_of_range_backend_index_is_refused` e `test_disabled_backend_index_is_refused`. Restam como falha esperada só `memories` e `feedbacks` (tarefa 10.5).
### Tarefa 10.5
- `routers/memories.py`: `GET /memories/ef` exige `get_verified_user` (GHSA-m69w). As demais rotas já exigiam usuário verificado e usam `user.id` nas consultas e na coleção `user-memory-<id>`.
- GHSA-hmjq: `Memories.update_memory_by_id_and_user_id` devolvia `get_memory_by_id(id)` mesmo sem linha do chamador atualizada, então a memória alheia era devolvida e gravada na coleção vetorial do chamador. Agora devolve `None` quando nenhuma linha é do chamador (a rota responde 404 e não faz upsert). `delete_memory_by_id_and_user_id` devolve `False` quando nada foi apagado, e a rota não mexe no vetor.
- GHSA-hr43 e GHSA-rjmp: `FolderForm` e `FeedbackForm` passam a `extra="ignore"`. `insert_new_feedback` grava `id`, `user_id` e `version` depois do conteúdo do formulário, então nenhum campo do corpo sobrescreve o dono.
- Revisão dos demais `extra="allow"` em `models/`: `RatingData`, `MetaData` e `SnapshotData` (feedbacks), `FileMeta` e `FileModel` (files), `ModelParams` e `ModelMeta` (models) e `UserSettings` (users) ficam em `allow`. São blobs JSON em que campos desconhecidos fazem parte do dado (`meta`, `data`, `params`, `settings`) e não formulários que escolhem colunas de dono. `FileModel` e `ModelModel` não são lidos do corpo da requisição. Nos routers não há `extra="allow"`.
- Removidos da lista de falhas esperadas: `memories` em `test_other_users_object_gets_403_or_404` e `test_other_users_object_is_untouched_and_not_leaked`, `feedbacks` em `test_created_rows_belong_to_caller` e `test_ghsa_m69w_*`. Não restam falhas esperadas da tarefa 10.
### Tarefa 11.3
- GHSA-h3ww: `utils/rocket_first_user_lock.py` (novo) fornece `first_user_lock()`: uma trava de processo (`threading.RLock`, suficiente no SQLite, que tem um processo só) e, no Postgres, também `pg_advisory_xact_lock` numa conexão própria, que serializa vários workers ou réplicas. A contagem de usuários, a decisão do papel e o `insert_new_auth` ficam todos dentro da trava, no callback OAuth (`utils/oauth.py`, que também reconfere o e-mail dentro da trava) e no `signup` (`routers/auths.py`). O cadastro por cabeçalho confiável e o modo `WEBUI_AUTH=false` passam pelo `signup`. O LDAP foi removido na tarefa 6.6.
- Com `ENABLE_OAUTH_ROLE_MANAGEMENT=true` (configuração do Rocket com Keycloak), o papel vem só das claims do provedor; a regra do primeiro usuário não se aplica (comportamento já existente em `get_user_role`, agora coberto por teste).
- Testes em `tests/unit/test_advisories_backend.py`: `test_ghsa_h3ww_simultaneous_first_logins_create_one_admin` (20 callbacks simultâneos, SQLite, 1 admin), `test_ghsa_h3ww_role_management_roles_come_from_provider` (só o usuário com `rocket-admin` vira admin) e `test_ghsa_h3ww_advisory_lock_on_postgres` (Postgres local em banco temporário criado e apagado pelo teste, com a trava de processo desligada; pulado se o Postgres não estiver acessível). Sem a trava consultiva, este último gera 20 admins.
- `tests/property/test_oauth_session_email_property.py` executa o corpo real de `handle_callback` num namespace próprio e passou a receber `first_user_lock` (sem efeito no teste).

- **GHSA-vvxm / GHSA-m8f9 (tarefa 12.3):** o upload de áudio usa `uuid4` e extensão de tabela fixa pelo tipo de mídia declarado (tipo fora da tabela: 400). O `Content-Type` servido vem dessa extensão pela rota de `/cache`. Os testes `test_ghsa_m8f9_*` e `test_ghsa_vvxm_*` passam sem marcador xfail.

- **GHSA-74h3 (tarefa 12.4):** get_event_emitter envia só para os sids do usuário autenticado (USER_POOL), e get_event_call ignora o session_id do corpo quando ele não é um sid do chamador (devolve None). O session_id do próprio usuário continua funcionando. Os testes 	est_ghsa_74h3_* passam sem xfail.

### Tarefa 13.3
Revisão de todos os `{@html}` em `src/` (10 usos; os 13 da v0.6.5 caíram com a remoção de canais, ferramentas e prévias de arquivo). O teste `tests/frontend/html-sinks.test.mjs` falha se surgir um `{@html}` que não passe pelo sanitizador nem esteja na lista de exceções do teste.

| Arquivo | Origem do conteúdo | Tratamento |
| --- | --- | --- |
| `NotificationToast.svelte` | Texto da notificação (pode vir de mensagem de outro usuário) | `renderMarkdownHtml(content, marked.parse)`: converte e depois `sanitizeHtml` (GHSA-gf5m). O `<form>` que o DOMPurify padrão deixava passar é removido |
| `common/Banner.svelte` | Conteúdo do banner configurado pelo admin | `renderMarkdownHtml`: antes sanitizava e depois convertia (GHSA-cqp4, GHSA-fq3v) |
| `chat/Placeholder.svelte`, `chat/ChatPlaceholder.svelte` | `meta.description` do modelo (dono do modelo) | `renderMarkdownHtml`: antes só escapava `<` e `>` e deixava `javascript:` em links |
| `layout/Sidebar/RecursiveFolder.svelte` | Texto i18n com o nome da pasta | `sanitizeHtml` (antes DOMPurify padrão) |
| `admin/Settings/General.svelte` | `license_metadata.html` da configuração | `sanitizeHtml` |
| `Markdown/MarkdownTokens.svelte`, `MarkdownInlineTokens.svelte` | Tokens `html` do markdown | `renderHtmlToken` + `sanitizeHtml` (tarefa 13.2) |
| `Markdown/KatexRenderer.svelte` | Fórmula LaTeX | Exceção justificada: saída do KaTeX com `trust: false` (explícito) e `throwOnError: false`. O KaTeX escapa a entrada e só gera seus próprios elementos |
| `common/SVGPanZoom.svelte` | SVG de Mermaid ou artefato SVG do chat | Deixou de usar `{@html}`: o SVG vai em `<img src="data:image/svg+xml,...">` (`svgToImgSrc`). Imagem não executa script (GHSA-r29h, GHSA-v8qj). O download continua baixando o SVG |

Outros pontos da tarefa:
- Mermaid usa `securityLevel: 'strict'` nos dois temas (GHSA-v8qj).
- `AccountPending.svelte` e `FileItemModal.svelte` não têm mais `{@html}` na base atual: a primeira mostra só texto e a segunda mostra o texto extraído ou um `<iframe>` de PDF. As prévias de Excel e DOCX da v0.6.5 não existem aqui, então GHSA-jwf8 e GHSA-hcwp não têm superfície. O teste de lista de exceções impede que voltem sem sanitização (GHSA-gf5m para `AccountPending`).
- Avatares: `safeImageSrc` (`utils/rocketRender.ts`) aceita só caminho relativo do mesmo servidor (sem `//host`), `data:image` raster e Gravatar; o resto vira a imagem padrão. A checagem `src.startsWith(WEBUI_BASE_URL)` era sempre verdadeira com `WEBUI_BASE_URL = ''` (GHSA-j6w6). Aplicado em `ProfileImage.svelte`, `UserList.svelte`, `Groups/Users.svelte` e em todos os `src={...profile_image_url}` de modelos e usuários (GHSA-v2qm). `CallOverlay.svelte` monta o `background-image` com `safeCssImageUrl`, que não deixa aspas nem parênteses saírem do `url(...)`.
- `Chat.svelte` (GHSA-3vv5): o filtro de origem já existia; `action:submit` e `input:prompt:submit` agora pedem `confirm(...)` antes de enviar. `input:prompt` continua só preenchendo o campo.
