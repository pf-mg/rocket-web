# Varredura de segurança

Última execução completa: 2026-12-10 (tarefa 15.3 da spec `rocket-web-svelte5`). Última execução de dependências: 2026-12-10 (tarefa 13.3 da spec `rocket-web-svelte5`). Última execução completa: 2026-12-08 (tarefa 16.2 da spec `rocket-web-hardening`), na imagem `rocket-web:0.1.0-owui0.6.5` e no código da branch `main`. Os relatórios completos ficam em `.audit-reports/`, fora do Git.

## Como rodar

| Tipo | Ferramenta | Comando |
| --- | --- | --- |
| Dependências (Python e npm) | Trivy 0.58.1 | `docker run --rm -v "$PWD:/src:ro" -v "$PWD/.audit-reports:/out" aquasec/trivy:0.58.1 fs --scanners vuln --format json --output /out/trivy-fs.json /src` |
| Imagem (sistema e bibliotecas, segredos) | Trivy 0.58.1 | `trivy image --scanners vuln,secret rocket-web:<tag>` (mesmo contêiner, com o socket do Docker) |
| SAST | Semgrep 1.95.0, regras `p/python`, `p/javascript`, `p/secrets` | `semgrep scan --config p/python --config p/javascript --config p/secrets backend src scripts` |
| DAST | OWASP ZAP baseline (passivo, sem login) | `zap-baseline.py -t http://host.docker.internal:<ROCKET_WEB_PORT>` |
| Dependências (bloqueio de build) | `scripts/dependency-audit.sh` | pip-audit e npm audit com exceções em `dependency-exceptions.md` |
| Imagem, só vulnerabilidades com correção (2026-12-08) | Trivy 0.77.0 (`aquasec/trivy:latest`) | `docker run --rm -v //var/run/docker.sock:/var/run/docker.sock -v rw-trivy-cache:/root/.cache aquasec/trivy:latest image --scanners vuln --severity CRITICAL,HIGH,MEDIUM --ignore-unfixed --format json --output /root/.cache/trivy-image.json rocket-web:<tag>` e depois `cat` do arquivo pelo mesmo volume |
| SAST (2026-12-08) | Semgrep 1.187.0 (`semgrep/semgrep:latest`), mesmas regras | `docker run --rm -v "$PWD:/src" -w /src semgrep/semgrep:latest semgrep scan --config p/python --config p/javascript --config p/secrets --metrics=off --json --output /src/.audit-reports/semgrep.json backend src scripts` |
| Pacotes Python instalados na imagem (2026-12-08) | pip-audit 2.10.1 (`uvx pip-audit`) | lista congelada de `importlib.metadata` dentro da imagem, depois `uvx pip-audit -r image-frozen.txt --no-deps --disable-pip`. Resolver `backend/requirements.txt` inteiro (torch e o resto) passou de 30 minutos e foi abandonado |

## Resultado de 2026-12-10 (tarefa 15.3 da spec `rocket-web-svelte5`): execução completa

Código do `main` depois da migração e imagem `rocket-web:0.1.0-owui0.6.5` reconstruída dele. Relatórios em `.audit-reports/svelte5/after/`. Comparação completa em `docs/svelte5-migration.md` (seção 8 e "Verificação final, tarefa 15.3").

| Ferramenta | Versão | Resultado |
| --- | --- | --- |
| Semgrep (`p/python`, `p/javascript`, `p/secrets`; `backend`, `src`, `scripts`, copiados para um diretório temporário porque o volume do repositório é lento no Windows) | 1.187.0 | 0 achados, 598 arquivos |
| Trivy imagem (`--ignore-unfixed`, CRITICAL/HIGH/MEDIUM) | 0.77.0 | 0 (sistema, Node e Python) |
| Trivy fs (manifestos copiados) | 0.77.0 | 0 |
| pip-audit nos 323 pacotes da imagem | 2.10.1 | 0, nenhum pulado |
| `npm audit` (completo e `--omit=dev`) | npm 11.13.0 | 0 e 0 |
| ZAP baseline (passivo, 49 URLs) | 2.17.1 | 0 FAIL, 63 PASS, 5 WARN |

ZAP: os avisos de `script-src` com `unsafe-eval` e `unsafe-inline` da regra 10055 sumiram (12 instâncias antes, 6 agora, só `connect-src` não definido e `style-src 'unsafe-inline'`). Apareceu um aviso novo, 10027 (Suspicious Comments, 1 instância), falso positivo num chunk minificado; o 10096 (Timestamp Disclosure) sumiu. Nenhum FAIL novo.
## Resultado de 2026-12-10 (tarefa 13.3 da spec `rocket-web-svelte5`): dependências

Código da branch `main` depois da migração para Svelte 5, SvelteKit 3 e Vite 8, com imagem `rocket-web:0.1.0-owui0.6.5` reconstruída (`docker compose --profile app up -d --build app`). Relatórios em `.audit-reports/svelte5/task13.3/`.

| Ferramenta | Versão | Escopo | Resultado |
| --- | --- | --- | --- |
| `npm audit` | npm 11.13.0, Node 24.16.0 | árvore completa | 0 achados (antes da tarefa: 4 baixos e 2 moderados) |
| `npm audit --omit=dev` | npm 11.13.0 | só produção | 0 achados |
| pip-audit (`uvx pip-audit -r image-frozen.txt --no-deps --disable-pip`) | 2.10.1 | 323 pacotes instalados na imagem, `+cpu` removido das versões de `torch`, `torchaudio` e `torchvision` | 0 achados, nenhum pulado |
| `scripts/dependency_audit.py` (portão com `docs/dependency-exceptions.md`) | | relatórios acima | código de saída 0, nenhuma exceção ativa |
| Trivy fs (`aquasec/trivy:latest`) | 0.77.0 | `package.json`, `package-lock.json`, `pyproject.toml` e `backend/requirements*.txt` copiados para um diretório temporário | 0 achados de qualquer severidade |

Os três achados que restavam (`katex` aninhado em `mermaid`, `minimatch` em `i18next-cli` e `postcss-selector-parser` em `@tailwindcss/typography`) tinham correção publicada e foram resolvidos com `overrides` no `package.json`, descritos em `docs/svelte5-migration.md` (tarefa 13.3). O `uv.lock` da Base_Version, que concentrava os achados de Python do Trivy fs, foi apagado na tarefa 5.3. Os pacotes `sharp`, `@huggingface/transformers`, `kokoro-js` e `pyodide` não aparecem em `npm ls --all`.

## Resultado de 2026-12-08 (tarefa 16.3): E2E e ZAP na pilha local
Pilha local do projeto `rocket-web` com a imagem `rocket-web:0.1.0-owui0.6.5`. O contêiner antigo `rocket-web-rocket-web-1` foi trocado pelo serviço `app` com `docker compose up -d --no-build --remove-orphans`. Os volumes do Postgres e do Keycloak foram mantidos.
Configuração da rodada pelo proxy: `COMPOSE_PROFILES=keycloak,app,proxy`, `ROCKET_WEB_TLS=off`, `ROCKET_WEB_SITE=http://`, `ROCKET_WEB_BIND=127.0.0.1`, `ROCKET_WEB_HTTP_PORT=17180` (o Windows reserva a porta 80 nesta máquina), `WEBUI_URL` e `OPENID_REDIRECT_URI` em `http://localhost:17180`. Os valores foram passados só no ambiente do processo, sem mudar o `.env`. No Keycloak local, o cliente `rocket-web` ganhou o redirect URI `http://localhost:17180/oauth/oidc/callback` e a origem `http://localhost:17180`. Os URIs já existentes foram mantidos. Depois a pilha voltou ao padrão de desenvolvimento (`app` em `127.0.0.1:17100`, `keycloak` e `postgres`, sem o proxy) e a rodada pela porta da aplicação foi feita nessa configuração.
| Suíte | Pelo proxy (`localhost:17180`) | Pela porta da aplicação (`localhost:17100`) |
| --- | --- | --- |
| `test_e2e_preservation.py` (Keycloak real: papéis `rocket-admin` e `rocket-user`, tela de login, `key-status`, cabeçalhos e CORS, chat, upload e base com pgvector, memórias) | 8 passaram, 1 pulado | 8 passaram, 1 pulado |
| `test_e2e_domains.py` (pilha própria com Mock_OIDC) | | 4 passaram |
| `test_e2e_keys.py` (pilha própria com Mock_OIDC) | | 5 passaram |
| `test_e2e_proxy_modes.py` (projeto isolado, modos `off` e `internal`) | 3 passaram | |
| `test_e2e_sso_brand_network.py` (pilha própria com Mock_OIDC) | 7 passaram | |
O teste pulado é `test_domain_outside_allowed_list_is_rejected`: o realm local não tem usuário fora de `OAUTH_ALLOWED_DOMAINS`, e o caso é coberto por `test_e2e_domains.py`. Logs: `.audit-reports/e2e-16.3-proxy.log`, `e2e-16.3-app.log` e `e2e-16.3-self.log`.
Duas falhas da primeira tentativa vieram do ambiente de teste e não da aplicação:
- `test_e2e_sso_brand_network.py` clicava no botão SSO sem passar pela tela de abertura (`.rocket-intro`), que cobre a página. O helper `click_sso` em `tests/e2e/helpers_sso.py` agora avança a abertura antes, como já fazia `test_e2e_preservation.py`. A falha existia antes desta spec.
- `test_e2e_proxy_modes.py` herdou `ROCKET_WEB_HTTP_PORT=17180` do ambiente do processo, e a variável de ambiente tem precedência sobre o `--env-file` do teste. Rodando sem essas variáveis, o teste usa portas livres e passa.
ZAP baseline (`ghcr.io/zaproxy/zaproxy:stable`, passivo, sem login), 47 URLs, nas duas portas com o mesmo resultado: 0 FAIL, 63 PASS, 5 WARN. Relatórios: `.audit-reports/zap-16.3.json` e `zap-16.3.html` (proxy) e `zap-16.3-app.json` (aplicação).
| Aviso | Regra | Instâncias | Situação |
| --- | --- | --- | --- |
| Storable and Cacheable Content | 10049 | 5 | Arquivos de `/_app/immutable/` e `manifest.json`. O cache é o esperado para recursos com hash no nome. |
| CSP: Wildcard Directive | 10055 | 12 | `connect-src` não definido, `script-src` com `unsafe-eval` e `unsafe-inline`, `style-src` com `unsafe-inline`. Fica para o Requisito 8 da spec `rocket-web-svelte5`. |
| Timestamp Disclosure - Unix | 10096 | 5 | Números no bundle JavaScript, sem dado do servidor. |
| Modern Web Application | 10109 | 3 | Informativo. |
| Cross-Origin-Embedder-Policy Header Missing or Invalid | 90004 | 11 | Cabeçalho não enviado, como em 2026-12-04. |
Os avisos são os mesmos de 2026-12-04, com o detalhamento da CSP agora separado pela regra 10055.
## Resultado de 2026-12-08 (tarefa 16.2)

Imagem `rocket-web:0.1.0-owui0.6.5`, ID `sha256:81e1433a7045…`, construída com `docker compose --profile app build app`. Relatórios: `.audit-reports/trivy-image-16.2.json`, `semgrep-16.2.json`, `pip-audit-16.2.json`, `npm-audit-prod-16.2.json`, `npm-audit-full-16.2.json`.

Trivy na imagem (`--ignore-unfixed`, CRITICAL/HIGH/MEDIUM):

| Achado | Antes (após a tarefa 15.1) | Depois | Correção |
| --- | --- | --- | --- |
| `open-webui 0.6.5` (lido de `app/package.json`) | 7 | 0 | Tarefa 15.2: o pacote passou a se chamar `rocket-web` 0.1.0 (`rocketWeb.baseVersion: "0.6.5"`). |
| `filelock 4.2.4`, MEDIUM, 5 CVEs (correção 4.3.0) | 5 | 0 | Piso `filelock>=4.3.0` em `backend/requirements.txt` e `pyproject.toml`. A imagem tem a 4.3.3. |
| `pytest 8.3.5`, MEDIUM (correção 9.0.3) | 1 | 0 | `pytest`, `pytest-docker`, `docker` e `hypothesis` saíram das dependências de execução e foram para `backend/requirements-dev.txt` (com `pytest>=9.0.3,<10`). A imagem não tem pytest. |
| crate `rsa` dentro de `/usr/local/bin/uv` e `uvx`, MEDIUM | 2 | 0 | O uv só é usado no build (`backend/start.sh` não o chama). O Dockerfile o desinstala e apaga `uv` e `uvx` da camada final, junto com o pip. |
| Sistema (Debian 13.8) | 0 | 0 | |
| **Total** | **15** | **0** | Critério da bugfix 2.12 atendido. |

Outras varreduras:

| Ferramenta | Resultado | Observação |
| --- | --- | --- |
| pip-audit 2.10.1 nos 323 pacotes instalados na imagem | 0 | Nenhum pacote pulado. |
| Semgrep 1.187.0 | 2 erros, depois 0 | `avoid-sqlalchemy-text` em `models/chats.py` (filtro de tags, SQLite e Postgres). O f-string interpola só o índice inteiro do `enumerate`, e o valor da tag é parâmetro vinculado. Falso positivo, anotado com `nosemgrep` como os outros quatro do mesmo arquivo. A mudança é só de comentário, então não exigiu novo build. |
| `npm audit --omit=dev` | 0 críticas, 2 altas, 12 moderadas, 3 baixas | Altas: `vite` e `@sveltejs/kit`. As moderadas e baixas vêm da mesma cadeia (`svelte` 4, `@sveltejs/vite-plugin-svelte`, `svelte-hmr`, `vitefu`, `esbuild`, `@sveltejs/adapter-node`, `@rollup/plugin-commonjs`, `glob`, `bits-ui` e `@melt-ui/svelte` via `svelte`, `cookie` via Kit), mais `i18next` (moderada, DoS por `deepExtend`), `katex` e `mermaid` (baixas). |
| `npm audit` (completo) | 0 críticas, 2 altas, 23 moderadas, 7 baixas | Acrescenta só ferramentas de desenvolvimento: `eslint` (via `file-entry-cache`, `flat-cache`, `rimraf`, `glob`), `svelte-check` (via `svelte-preprocess`, `sorcery`, `sander`), `@tailwindcss/typography` (`postcss-selector-parser`), `i18next-cli` (`minimatch`), `svelte-confetti` e os adaptadores do Kit. |

Os pacotes `kokoro-js`, `@huggingface/transformers`, `sharp` e `pyodide` não aparecem mais (bugfix 2.13). As altas restantes são do Vite e do SvelteKit e ficam para a spec `rocket-web-svelte5`. Três achados não fazem parte dessa cadeia: `i18next` (moderada), `katex` e `mermaid` (baixas). Eles ficam registrados aqui para atualização à parte.

A imagem nova sobe: um contêiner temporário em `127.0.0.1:18899`, com um Postgres pgvector temporário na mesma rede, respondeu `GET /health` 200 `{"status":true}` em cerca de 25 s. Os dois contêineres e a rede foram removidos depois.
## Resultado de 2026-12-04

Antes e depois da atualização de dependências de 2026-12-04 (críticas / altas):

| Tipo | Antes | Depois | Situação |
| --- | --- | --- | --- |
| Dependências Python (`backend/requirements.txt`) | 17 / 128 | 0 / 0 | O chromadb (sem correção publicada) saiu: o banco vetorial passou a ser Postgres 19 com pgvector 0.8.7, serviço interno sem porta publicada. |
| Dependências npm (`package-lock.json`) | 5 / 87 | 0 / 5 | Vite 5 e SvelteKit 2: a correção exige Vite 6+ e Kit 3, que pedem a migração do frontend para Svelte 5. O build é estático (`adapter-static`), então as falhas do servidor de desenvolvimento e do SSR não vão para produção. `sharp` (indireto), `@huggingface/transformers` e `kokoro-js`: sem correção publicada. |
| Pacotes do sistema da imagem | 20 / 746 (bookworm) | 10 / 489 (trixie) | Cerca de 400 das altas vêm do ffmpeg e das bibliotecas libav, sem correção no Debian. O ffmpeg é usado pelos recursos de áudio (voz para texto). Compiladores (`build-essential`, `gcc`, `python3-dev`) removidos da imagem final. |
| Pacotes de linguagem na imagem | 17 / 155 | 2 / 9 | advisories do próprio Open WebUI 0.6.5 (tratados em `security-advisory-review.md` e `own-fixes.md`) e um setuptools 70.3.0 que não é um pacote instalado: é a linha `setuptools==70.3.0` em `pip/_vendor/vendor.txt`, que registra o trecho `pkg_resources` embutido no pip. As CVEs apontadas estão em partes do setuptools que o pip não embute (`package_index`, build), então não se aplicam; a correção virá numa versão futura do pip. |
| Segredos na imagem | 0 | 0 | |
| SAST | 9 erros, 1 aviso | 0 | `pipelines.py`: endereço vem da lista de conexões do administrador; índice validado, `pipeline_id` codificado, timeout e correção do path traversal no upload (GHSA-j3fw-wc48-29g3). `chats.py`: SQL estático com parâmetro vinculado, sem interpolação (falso positivo, anotado). MD5 trocado por SHA-256. |
| DAST | 0 falhas | 0 falhas | Cabeçalhos de segurança ligados. Avisos restantes: CSP com `unsafe-inline` e `unsafe-eval` (exigidos pelo frontend), conteúdo armazenável em cache, ausência de Cross-Origin-Embedder-Policy. |

O ZAP baseline é passivo e não faz login. Uma varredura ativa autenticada ainda não foi feita.

## Versões principais após a atualização

FastAPI 0.165.1, Starlette 1.10.0, uvicorn 0.55.0, authlib 1.9.11, PyJWT 2.15.1, aiohttp 3.14.5, requests 2.34.2, passlib 1.9.6 com bcrypt 5.1.0, NumPy 2.4.6, pandas 3.1.2, chromadb 1.5.9, langchain 1.5.2 (com `langchain-classic` e `langchain-text-splitters`), pillow 13.0.0, pypdf 7.2.0, nltk 3.10.4, unstructured 0.27.39, sentence-transformers 6.3.0, OpenTelemetry 1.45.3. Imagem base `python:3.11-slim-trixie`. Removidos: `python-jose` (sem uso), `cypress` e `vitest` (sem testes no projeto).

## Próximos passos

1. Migrar o frontend para Svelte 5, o que libera Vite e SvelteKit atuais (feito na spec `rocket-web-svelte5`; dependências zeradas em 2026-12-10).
2. Decidir se os recursos de áudio são necessários; sem eles, o ffmpeg sai da imagem.
5. Rodar o ZAP em modo ativo com sessão autenticada no ambiente local.
6. Planejar a ida para Python 3.12 ou 3.13 (o 3.11 perde suporte de algumas bibliotecas em 2027).

Ver também `security-advisory-review.md` (advisories do Open WebUI) e `own-fixes.md`.
