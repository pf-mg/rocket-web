# Registro da migração para Svelte 5 (Migration_Record)

Este documento registra a migração do Frontend do Rocket Web do Svelte 4, SvelteKit 2 e Vite 5 para Svelte 5, SvelteKit 3 e Vite 8. Ele é atualizado a cada etapa. Estado final em 2026-12-10 (tarefa 15.4). O checklist do Requisito 12.3 está na seção 14 e a procedência e a licença na seção 15.

## 1. Proveniência e licença

- A migração é feita só a partir do código da Base_Version (Open WebUI v0.6.5) presente neste repositório e dos guias oficiais listados na seção 3.
- Nenhum código do Open WebUI v0.6.6 ou posterior (inclusive a migração dele para Svelte 5) é consultado, copiado ou portado.
- `web/LICENSE`, o arquivo de avisos (`NOTICE`) e o crédito "Powered by Open WebUI" (Web_Credit) não são alterados por esta migração. Confirmação final na seção 15 (tarefa 15.4): git diff svelte4-final -- LICENSE NOTICE vazio e o componente WebCredit.svelte presente no login e em Sobre.
- A migração acontece no mesmo repositório, direto na branch `main`.

## 2. Ponto de partida e versões

Estado em 2026-12-08, no commit marcado pela tag `svelte4-final`. "Declarado" vem do `package.json`; "instalado" vem do `package-lock.json`. A coluna "Depois" é preenchida durante a migração.

| Pacote | Declarado | Instalado | Depois |
| --- | --- | --- | --- |
| `svelte` | ^4.2.18 | 4.2.20 | ^5.60.2 (5.60.2, etapa A) |
| `@sveltejs/kit` | ^2.5.20 | 2.70.4 | 3.5.2 (etapa D; 2.70.4 na etapa A) |
| `vite` | ^5.4.14 | 5.4.21 | ^8.4.2 (8.4.2; etapa A, ver seção 5) |
| `@sveltejs/vite-plugin-svelte` | ^3.1.1 | 3.1.2 | ^7.3.3 (7.3.3; etapa A) |
| `@sveltejs/adapter-static` | ^3.0.2 | 3.0.11 | 4.0.1 (etapa D) |
| `@sveltejs/adapter-auto` | 3.2.2 | 3.2.2 | removido (sem import em `src/`, tarefa 5.3) |
| `@sveltejs/adapter-node` | ^2.0.0 | 2.1.2 | removido (sem import em `src/`, tarefa 5.3) |
| `typescript` | ^5.5.4 | 5.9.3 | 6.0.3 (etapa D; ver seção 14, a 7.0.2 não atende ao peer do Kit 3) |
| `svelte-check` | ^3.8.5 | 3.8.6 | ^4.7.9 (4.7.9; etapa A) |
| `eslint` | ^8.56.0 | 8.57.1 | 10.16.0 (tarefa 9.3, configuração flat) |
| `eslint-plugin-svelte` | ^2.43.0 | 2.46.1 | 3.24.1 (tarefa 9.3) |
| `tailwindcss` | ^4.0.0 | 4.3.5 | 4.3.5 (sem mudança, já na Latest_Stable) |
| `@tiptap/core`, `@tiptap/pm`, `@tiptap/starter-kit` | ^2.10 / ^2.11.7 | 2.27.3 | 3.35.2 (tarefa 5.4) |
| `i18next` | ^23.10.0 | 23.16.8 | ^27.2.2 (27.2.11; etapa B, tarefa 5.5) |
| `i18next-browser-languagedetector` | ^7.2.0 | 7.2.2 | ^8.3.1 (8.3.1; etapa B, tarefa 5.5) |
| `i18next-resources-to-backend` | ^1.2.0 | 1.3.0 | ^1.3.0 (1.3.0; etapa B, tarefa 5.5) |
| `i18next-cli` | ^1.97.0 | 1.97.0 | ^1.97.0 (sem mudança; compatível, ver tarefa 5.5) |
| `bits-ui` | ^0.19.7 | 0.19.7 | 2.24.0 (tarefa 5.1) |
| `svelte-sonner` | ^0.3.19 | 0.3.28 | ^1.2.3 (1.2.3; tarefa 5.2) |
| `paneforge` | ^0.0.6 | 0.0.6 | ^1.0.2 (1.0.2; tarefa 5.2) |
| `@xyflow/svelte` | ^0.1.19 | 0.1.39 | ^2.0.3 (2.0.3; tarefa 5.2) |
| `@sveltejs/svelte-virtual-list` | ^3.0.1 | 3.0.1 | removido (sem uso, tarefa 5.3) |
| `svelte-confetti` | ^1.3.2 | 1.4.0 | removido (tarefa 5.3) |
| `mermaid` | ^11.6.0 | 11.17.2 | 11.17.2 (sem mudança) |
| `katex` | ^0.19.1 | 0.19.1 | 0.19.1 (sem mudança) |
| `vite-plugin-static-copy` | não declarado | não instalado | continua fora do projeto (decisão da tarefa 9.1) |

Observações:

- O `package.json` atual não declara `vite-plugin-static-copy`. A spec o trata como dependência a atualizar; a tarefa 9.1 confirma se ele ainda é necessário e registra a decisão aqui.
- Ambiente de build: Node.js v24.16.0 na máquina de desenvolvimento; `engines` exige `>=22.12.0 <=24.x.x`. O SvelteKit 3 exige no mínimo Node 22.17, e o `engines` final é `>=22.17.0 <25` (seção 14).

## 3. Guias oficiais consultados por etapa

| Etapa | Guias oficiais consultados | Estado |
| --- | --- | --- |
| A: Svelte 5 no SvelteKit 2 (3.1, 3.2) | Guia de migração para Svelte 5 (https://svelte.dev/docs/svelte/v5-migration-guide); peer dependencies publicadas no registro npm de cada pacote | feito |
| B: bits-ui (5.1) | Guia de migração do bits-ui v0 para v1 e documentação do bits-ui 2 (https://bits-ui.com/docs/migration-guide) | feito |
| B: svelte-sonner, paneforge, @xyflow/svelte (5.2) | README do svelte-sonner (https://github.com/wobsoriano/svelte-sonner); documentação do Paneforge (https://paneforge.com); guia "Migrate to Svelte Flow 1.0" (https://svelteflow.dev/learn/troubleshooting/migrate-to-v1) | feito |
| B: Tiptap (5.4) | Guia de atualização do Tiptap 2 para 3 (https://tiptap.dev/docs/guides/upgrade-tiptap-v2) | feito |
| B: i18next (5.5) | Guia de migração do i18next, versões 23 a 27 (https://www.i18next.com/misc/migration-guide) | feito |
| C: runes (7.1 a 7.6) | Guia de migração para Svelte 5 (https://svelte.dev/docs/svelte/v5-migration-guide), ferramenta `npx sv migrate svelte-5` (https://svelte.dev/docs/cli/sv-migrate), documentação de `$props`, `$state`, `$derived`, `$effect`, snippets e `mount()` (https://svelte.dev/docs/svelte) | feito |
| D: SvelteKit 3 e Vite 8 (9.1, 9.2, 9.4) | Guia de migração do SvelteKit 3 (https://svelte.dev/docs/kit/migrating-to-sveltekit-3), `npx sv migrate sveltekit-3`, guia de migração do Vite 8 (https://vite.dev/guide/migration) e notas de versão do TypeScript 6 (https://devblogs.microsoft.com/typescript) | feito |
| D: ESLint (9.3) | Guia de configuração flat do ESLint (https://eslint.org/docs/latest/use/configure/configuration-files) e documentação do eslint-plugin-svelte (https://sveltejs.github.io/eslint-plugin-svelte) | feito |
| E: CSP (11.1, 11.2) | MDN, Content-Security-Policy e `script-src` com hashes (https://developer.mozilla.org/docs/Web/HTTP/CSP); documentação do SvelteKit sobre CSP (https://svelte.dev/docs/kit/configuration#csp) | feito |

Nenhum código do Open WebUI v0.6.6 ou posterior consta entre as fontes. As URLs acima são as raízes das páginas consultadas; as seções por tarefa deste documento descrevem o que foi aplicado de cada guia.
## 4. Component_Inventory

Os números do design (335 componentes `.svelte`, 267 com `export let`, 90 com `createEventDispatcher`, 142 linhas com `$:`, 48 usos de `<slot>`) foram medidos antes das remoções da spec `rocket-web-hardening` e já não valem. Contagem aproximada após a hardening (2026-12-08): 290 arquivos `.svelte`, 232 com `export let`, 81 com `createEventDispatcher`, 35 com `<slot`. O inventário oficial é gerado pelo `scripts/svelte-inventory.mjs` (tarefa 2) e a tabela entra aqui antes de qualquer componente ser alterado.

<!-- inventory:start -->
Inventário gerado por `scripts/svelte-inventory.mjs` em 2026-12-10. A tabela por arquivo está em `docs/svelte5-inventory.md`.

Arquivos varridos em `src/`: 336 (295 `.svelte`). Estado: 0 pendentes, 277 migrados, 59 sem sintaxe legada.

| Sintaxe legada | Ocorrências | Arquivos |
| --- | ---: | ---: |
| `export let` | 0 | 0 |
| `export let (module)` | 0 | 0 |
| `$:` | 0 | 0 |
| `on:` | 0 | 0 |
| `<slot` | 0 | 0 |
| `slot=` | 0 | 0 |
| `createEventDispatcher` | 0 | 0 |
| `beforeUpdate` | 0 | 0 |
| `afterUpdate` | 0 | 0 |
| `new Component()` | 0 | 0 |
| `$$props` | 0 | 0 |
| `$$restProps` | 0 | 0 |
| `$$slots` | 0 | 0 |

| Diretório | Arquivos | Pendentes | Migrados | Sem sintaxe legada | Ocorrências de sintaxe legada |
| --- | ---: | ---: | ---: | ---: | ---: |
| `src` | 2 | 0 | 0 | 2 | 0 |
| `src/lib` | 2 | 0 | 0 | 2 | 0 |
| `src/lib/apis` | 20 | 0 | 0 | 20 | 0 |
| `src/lib/components` | 5 | 0 | 5 | 0 | 0 |
| `src/lib/components/admin` | 34 | 0 | 34 | 0 | 0 |
| `src/lib/components/app` | 1 | 0 | 1 | 0 | 0 |
| `src/lib/components/chat` | 62 | 0 | 62 | 0 | 0 |
| `src/lib/components/common` | 40 | 0 | 38 | 2 | 0 |
| `src/lib/components/icons` | 84 | 0 | 84 | 0 | 0 |
| `src/lib/components/layout` | 16 | 0 | 16 | 0 | 0 |
| `src/lib/components/playground` | 5 | 0 | 5 | 0 | 0 |
| `src/lib/components/workspace` | 19 | 0 | 19 | 0 | 0 |
| `src/lib/i18n` | 2 | 0 | 0 | 2 | 0 |
| `src/lib/stores` | 1 | 0 | 0 | 1 | 0 |
| `src/lib/types` | 1 | 0 | 0 | 1 | 0 |
| `src/lib/utils` | 11 | 0 | 0 | 11 | 0 |
| `src/routes` | 2 | 0 | 1 | 1 | 0 |
| `src/routes/(app)` | 25 | 0 | 9 | 16 | 0 |
| `src/routes/auth` | 1 | 0 | 1 | 0 | 0 |
| `src/routes/error` | 1 | 0 | 1 | 0 | 0 |
| `src/routes/s` | 1 | 0 | 1 | 0 | 0 |
| `src/routes/watch` | 1 | 0 | 0 | 1 | 0 |

Bibliotecas Svelte de terceiros (arquivos que importam):

| Biblioteca | Arquivos |
| --- | ---: |
| `svelte-sonner` | 88 |
| `@xyflow/svelte` | 4 |
| `bits-ui` | 4 |
| `paneforge` | 3 |
<!-- inventory:end -->

## 5. Incompatibilidades e escolhas

### Etapa A (tarefa 3.1, 2026-12-09)

- O `@sveltejs/kit` 2.70.4 (última 2.x) aceita `vite` ^5 a ^8 e `@sveltejs/vite-plugin-svelte` ^3 a ^7. O plugin 7.3.3 exige `vite` ^8 e `svelte` ^5.46.4 (Node ^20.19, ^22.12 ou >=24). Como o `vite` 5 e 6 têm achados sem correção na linha, a etapa A usa o par mais novo aceito: `vite` 8.4.2 com plugin 7.3.3. O Kit 2 continua em 2.70.4.
- `bits-ui` 0.19.7 exigia `svelte` ^4 (peer). Adiantado para 0.22.0 (peer `^4 || ^5`) só para a instalação resolver. O `@melt-ui/svelte` interno do bits-ui ainda declara `svelte >=3 <5`, e `npm ls` reporta `invalid` para esse peer aninhado. Fica registrado como exceção temporária até a tarefa 5.1.
- `svelte-confetti` 1.4.0 exigia `svelte` ^4. Adiantado para 2.3.2 (peer `>=5`); o pacote sai na tarefa 5.3.
- `svelte-sonner` 0.3.28, `@xyflow/svelte` 0.1.39, `eslint-plugin-svelte` 2.46.1 e `prettier-plugin-svelte` 3.5.2 já aceitam Svelte 5 nos peers. `paneforge` 0.0.6 e `@sveltejs/svelte-virtual-list` 3.0.1 não declaram peer.
- O `package-lock.json` antigo fixava o plugin 3.1.2 e travava a resolução; foi regenerado (`npm install` sem lock, mantendo `overrides`).
- Sem `--legacy-peer-deps` e sem `--force`.
## 6. Avisos de build restantes

Linha de base (2026-12-09, `npm run build` no commit `278a07c`, Vite 5.4.21), log em `.audit-reports/svelte5/before/build.log`:

- `vite-plugin-svelte`: `@sveltejs/svelte-virtual-list@3.0.1` tem o campo `svelte` no `package.json` sem a condição `svelte` em `exports` (4 vezes, uma por fase do build). Deve sumir com a troca pelo `VirtualList.svelte` próprio (tarefa 5.3).
- Rollup: chunks maiores que 500 kB depois da minificação (ver seção 10).

Depois da migração (2026-12-10, tarefa 9.4, Vite 8 com Rolldown, 
pm run build em main): o build termina com código 0 e um único aviso.
- Rolldown: chunks maiores que 500 kB depois da minificação. Causa: as bibliotecas pesadas (editor, KaTeX, Mermaid e realce de código) continuam em chunks grandes, como na linha de base. Os dois maiores têm 1.322.909 e 1.205.307 bytes (eram 1.368.356 e 1.311.436). Não é corrigido: a divisão do código fica fora do escopo desta spec, e subir chunkSizeWarningLimit só esconderia o aviso.
- O aviso do @sveltejs/svelte-virtual-list sumiu (pacote trocado na tarefa 5.3). Não restam avisos de a11y, CSS sem uso ou depreciação.
- Linha [PLUGIN_TIMINGS] do Vite 8: informativa, não é aviso.

## 7. Resultado do `npm audit` (antes e depois)

Medido em 2026-12-09 no commit `278a07c` (npm 11.13.0). Relatórios: `.audit-reports/svelte5/before/npm-audit-prod.json` e `npm-audit-full.json`.

| Severidade | Antes: produção (`--omit=dev`) | Antes: completo | Depois: produção | Depois: completo |
| --- | --- | --- | --- | --- |
| Crítica | 0 | 0 | 0 | 0 |
| Alta | 2 | 2 | 0 | 0 |
| Média | 12 | 23 | 0 | 0 |
| Baixa | 3 | 7 | 0 | 0 |
| Total | 17 | 32 | 0 | 0 |

Depois: medido em 2026-12-10 na tarefa 13.3 e repetido na 15.3 (0 achados em `npm audit` e `npm audit --omit=dev`) (npm 11.13.0, Node 24.16.0), relatórios em `.audit-reports/svelte5/task13.3/npm-audit.json` e `npm-audit-prod.json`. Detalhes na seção "Dependências, tarefa 13.3".

Os números são iguais aos da tarefa 16.2 da spec `rocket-web-hardening` (`docs/security-scan.md`). Os dois achados altos motivam a migração: `vite` 5.4.21 (CVE-2026-112942, corrigido em 6.4.4, 7.3.7, 8.1.6, 8.2.4 e 8.3.3) e `@sveltejs/kit` 2.70.4 (CVE-2026-128120, corrigido em 3.1.1), ambos presos ao Svelte 4.

## 8. Portões de qualidade (antes e depois)

Linha de base de 2026-12-09, no commit `278a07c`. A pilha local roda a imagem construída na tarefa 16.2 da hardening (`rocket-web:0.1.0-owui0.6.5`, ID `sha256:81e1433a7045…`). Entre o commit dessa imagem (`6517910`) e o `278a07c` só mudaram `CHANGELOG.rocket.md`, `docs/` e `tests/e2e/helpers_sso.py`. Por isso os resultados de imagem, Semgrep, pip-audit, E2E e ZAP das tarefas 16.2 e 16.3 valem como linha de base e foram reaproveitados.

| Portão | Antes | Depois |
| --- | --- | --- |
| `pytest tests/unit tests/property -q` (Python da `.venv`) | 959 passaram, 0 falharam (13 min 17 s) | 1072 passaram (tarefa 15.1, seção "Verificação final, tarefa 15.3") |
| Suíte de frontend (`npm run test:frontend`) | 37 passaram, 0 falharam | 51 passaram (tarefa 15.3) |
| E2E (`tests/e2e`, pilha local, tarefa 16.3) | 35 passaram, 1 pulado (sem usuário fora do domínio no realm) | 184 passaram, 1 pulado (mesmo motivo; coberto por `test_e2e_domains`), tarefa 15.3 |
| `node scripts/check-neutrality.mjs` | OK (4632 arquivos, 62 binários pulados) | OK (4658 arquivos, 64 binários pulados, tarefa 15.4) |
| Provenance_Check (`scripts/provenance-check.py`) | OK (Base_Version 0.6.5) | OK (Base_Version 0.6.5, tarefa 15.4) |
| `svelte-check` (`npm run check`) | 3880 erros e 58 avisos em 181 arquivos (sai com código 1) | Etapa A: 3862 erros e 212 avisos em 182 arquivos (sai com código 1); meta de zero erros segue aberta (ver seção Etapa A, tarefa 3.2). Tarefa 7.6, lote 2: 0 erros e 0 avisos (atendida) |
| ESLint (`npx eslint .`, sem `--fix`) | 3684 problemas (3684 erros, 0 avisos), 19 corrigíveis com `--fix` (sai com código 1) | 0 erros e 3172 avisos de estilo (`npm run lint:frontend`, tarefa 15.4) |
| Semgrep 1.187.0 (`p/python`, `p/javascript`, `p/secrets`, tarefa 16.2) | 0 achados | 0 achados (tarefa 15.3, `.audit-reports/svelte5/after/semgrep.json`) |
| Trivy fs 0.77.0, `package-lock.json` | 0 críticos, 2 altos (`vite` e `@sveltejs/kit`, os mesmos do `npm audit`), 16 médios, 5 baixos | Tarefa 13.3 (Trivy 0.77.0): 0 achados de qualquer severidade |
| Trivy fs 0.77.0, `backend/requirements.txt` | 0 achados | Tarefa 13.3: 0 achados |
| Trivy imagem 0.77.0 (`--ignore-unfixed`, CRITICAL/HIGH/MEDIUM, tarefa 16.2) | 0 | 0 (tarefa 15.3, `.audit-reports/svelte5/after/trivy-image.json`) |
| pip-audit (tarefa 16.2) | 0 | Tarefa 13.3: pip-audit 2.10.1 nos 323 pacotes da imagem reconstruída, 0 achados, nenhum pulado |
| ZAP baseline (passivo, sem login, tarefa 16.3) | 0 FAIL, 63 PASS, 5 WARN | 0 FAIL, 63 PASS, 5 WARN (nenhum FAIL novo; avisos na tarefa 15.3) |

Observações sobre a linha de base:

- Os comandos literais do plano (`python -m pytest ...` e `node --test tests/frontend`) falham neste ambiente por causa da invocação, e não dos testes. O `python` do sistema não tem as dependências do backend (3 erros de coleta), e o Node 24 trata `tests/frontend` como um único arquivo de teste. Os comandos equivalentes que passam são `.venv\Scripts\python.exe -m pytest tests/unit tests/property -q` e `npm run test:frontend` (`node --test tests/frontend/*.test.mjs`). Esses são os portões usados nesta migração.
- O `svelte-check` e o ESLint já falhavam na Base_Version herdada. Os números acima são o ponto de partida para as metas de zero erros (tarefas 3.2, 7.6 e 9.3).
- Trivy fs: a varredura com o repositório inteiro montado não terminou em 15 minutos no Windows (montagem de volume lenta) e foi interrompida. A linha de base varreu só os manifestos rastreados (`package.json`, `package-lock.json`, `pyproject.toml`, `uv.lock`, `backend/requirements*.txt`), copiados para um diretório temporário. Relatório: `.audit-reports/svelte5/before/trivy-fs.json`.
- O Trivy fs também acusa 25 críticos, 261 altos, 248 médios e 68 baixos em 64 pacotes do `uv.lock`. Esse arquivo vem da Base_Version e não é usado: o Dockerfile instala só o `backend/requirements.txt` (0 achados), e a imagem tem 0 achados com correção. O `uv.lock` fica fora da contagem do portão. A decisão de apagá-lo ou regenerá-lo fica para a tarefa 13.3.
- A tela Administração > Configurações > Geral mostra as imagens quebradas "Discord", "X (formerly Twitter) Follow" e "Github Repo", o texto "Discover how to use Open WebUI..." e o botão "Verificar atualizações" (ver `admin.png`). Isso fica registrado para a conferência dos Rocket_Behaviors na tarefa 15.1 (sem consulta ao GitHub).

## 9. CSP

A CSP antes da migração, a CSP final e as diferenças estão na seção "Etapa E, tarefa 11.2: CSP montada no backend". Resumo: saem `'unsafe-inline'` e `'unsafe-eval'` do `script-src`; os 3 scripts inline são cobertos por hash gerado no build; `style-src 'unsafe-inline'` permanece, com plano documentado; nenhuma exceção de CSP. Zero violações em `tests/e2e/test_e2e_csp.py` (tarefa 11.3).

### Tarefa 11.1: hashes dos scripts inline (2026-12-10)

- `scripts/csp-hashes.mjs` roda no fim de `npm run build` (`vite build && node scripts/csp-hashes.mjs`) e grava `build/csp-hashes.json` no formato `{"script-src": ["'sha256-...'", ...]}`. O `build/index.html` tem 3 scripts inline executáveis (resizeIframe, tema antes do primeiro desenho e o bootstrap `__sveltekit_*` do SvelteKit); `<script src>` e blocos de dados (`application/json`) ficam de fora.
- O hash é do texto exato entre as tags, com CRLF e CR convertidos em LF, como o navegador normaliza o HTML antes de calcular o hash. Sem isso, os arquivos gerados no Windows (CRLF) não casam. O teste `tests/frontend/csp-hashes.test.mjs` compara com o `textContent` do jsdom.
- O build falha se o HTML tiver atributo de evento inline (`onclick=` etc.), que não pode ser coberto por hash. Hoje não há nenhum.
- Alternativa avaliada: `kit.csp` com `mode: 'hash'`. Ela só cobre os scripts que o próprio SvelteKit gera, não os scripts inline de `src/app.html` (tema e `resizeIframe`), e emite a política em `<meta http-equiv>`, que se soma à do cabeçalho por interseção. Por isso fica a escolha do design: cabeçalho montado no backend com `build/csp-hashes.json` (tarefa 11.2). O nome da variável `__sveltekit_*` muda a cada build, então o arquivo precisa ser lido do build da mesma imagem.

## 10. Tamanho do build e tempo de carga do login

| Medida | Antes | Depois |
| --- | --- | --- |
| Tamanho do Static_Build (`build/`, total) | 60.553.271 bytes em 4678 arquivos | 63.987.640 bytes em 4736 arquivos |
| Sem os mapas de código (`*.map`) | 28.097.408 bytes em 4321 arquivos | 27.592.179 bytes em 4361 arquivos |
| Mapas de código (`*.map`) | 32.455.863 bytes em 357 arquivos | 36.395.461 bytes em 375 arquivos |
| JavaScript (`*.js`) | 14.717.006 bytes em 358 arquivos | 14.212.630 bytes em 396 arquivos |
| CSS (`*.css`) | 229.469 bytes em 14 arquivos: 228.216 bytes |
| Tempo do `npm run build` | 82 s | 38 s |
| Login: `domContentLoaded` (mediana de 5 cargas frias) | 142,4 ms | 134,9 ms |
| Login: `load` (mediana de 5) | 319,1 ms | 272,9 ms |
| Login: seta Continuar da introdução visível (mediana de 5) | 520,3 ms | 660,9 ms (piorou, ver tarefa 15.3) |
| Login: botão SSO visível depois de passar a introdução (mediana de 5) | 614,7 ms | 769,9 ms (piorou, ver tarefa 15.3) |

Detalhes da linha de base (2026-12-09, commit `278a07c`):

- Por diretório de `build/`: `_app` 48.468.085 bytes, `assets` 10.967.809, `static` 530.080, `audio` 72.326, `themes` 7.228.
- Maiores chunks JavaScript: `_app/immutable/chunks/CSHUrAUH.js` 1.368.356 bytes, `6TExGW1X.js` 1.311.436, `Daye6_iw.js` 791.777, `DGjRDkkd.js` 690.923, `DZsur3ia.js` 602.684, `Bsm2IqJq.js` 451.173, `nodes/10.Dy5aX7Wh.js` 431.351 e `nodes/2.DDl4bmmW.js` 332.876. Os nomes mudam a cada build.
- Tempo de carga: `scripts/measure-frontend.py`, Chromium do Playwright (sem limitação de rede ou CPU), contra a imagem da pilha local em `http://localhost:17100/auth`. Cada carga usa um contexto novo, sem cache. Uma carga de aquecimento é descartada. Os tempos contam a partir do início da navegação. Resultado por carga: `.audit-reports/svelte5/before/login-load.json`.
- Capturas de tela (1440x900): `.audit-reports/svelte5/before/login.png` (depois da introdução), `chat.png` (tela inicial do chat como administrador) e `admin.png` (Administração > Configurações > Geral). O login das capturas é feito pelo SSO do Keycloak local com o usuário `administrador`.
- Para repetir a medição depois da migração (tarefa 15.3): `python scripts/measure-frontend.py --out .audit-reports/svelte5/after`.

## 11. Rocket_Behaviors verificados no navegador

Mapa de cada item para o teste que o verifica e resultado contra a imagem construída: ver "Verificação final, tarefa 15.1" no fim deste documento. Resultado na pilha completa: tarefa 15.2.

## 12. Org_Branding

Limites, por tipo de arquivo (detalhes e mensagens de log em `docs/org-branding.md`):

| Item | Limite |
| --- | --- |
| Logotipo PNG ou WebP | até 5 MiB; de 32 a 4096 px por lado; até 16 milhões de pixels; saída em até 1024 x 512 |
| Logotipo SVG | até 256 KiB; até 5000 elementos; `width`, `height` e `viewBox` até 10000; sanitizado por lista de permitidos |
| Slides (JPEG, PNG, WebP) | até 10 arquivos; 25 MiB cada; até 60 milhões de pixels; saída em até 1920 x 1200 |
| Manifesto `branding.json` | até 64 KiB; campos validados um a um |

Resultado dos três cenários E2E (`tests/e2e/test_e2e_org_branding.py`, seção "Org_Branding, tarefa 12.11"): diretório ausente (13.26) passou; logo, slides e manifesto (13.27) passou; arquivos inválidos misturados com válidos (13.28) passou. Reexecutados na tarefa 15.2 contra a imagem final.

## 13. Procedimento de reversão

A tag `svelte4-final` marca o último commit com o Frontend em Svelte 4, antes da migração. Ela existe localmente e no remoto `origin`.

Para consultar ou reconstruir o estado antigo sem tocar na `main`:

```
git fetch origin --tags
git switch -c rollback svelte4-final
npm ci
npm run build
```

Para desfazer a migração na `main` preservando o histórico, usar `git revert` sobre o intervalo de commits da migração, do primeiro commit depois da tag até o `HEAD`:

```
git revert --no-commit svelte4-final..HEAD
git commit -m "revert: restore Svelte 4 frontend"
```

Se o intervalo contiver commits de merge ou de fora da migração, reverter commit a commit e conferir cada um.

Regras:

- Nunca mover a `main` para a tag com `git reset --hard` nem com push forçado sem confirmação explícita do mantenedor (Requisito 11.7).
- A tag não é movida nem apagada depois de publicada.
- Depois da reversão, rodar `npm ci`, `npm run build`, as suítes e `node scripts/check-neutrality.mjs`.

## 14. Checklist final (Requisito 12.3)

Estado em 2026-12-10, tarefa 15.4, `main` no commit `e0685db` mais as mudanças de documentação desta tarefa. Todas as condições estão atendidas. Nenhuma está aberta (Requisito 12.5). A declaração de conclusão fica com o mantenedor no checkpoint final (tarefa 16).

| Condição | Evidência | Estado |
| --- | --- | --- |
| Zero achados críticos e altos no `npm audit`, salvo No_Fix_Findings documentados | `npm audit` e `npm audit --omit=dev`: 0 achados de qualquer severidade (seção 7; tarefas 13.3 e 15.3). Nenhum No_Fix_Finding, `docs/dependency-exceptions.md` sem exceção. `scripts/dependency_audit.py` sai com 0. Trivy fs e imagem sem achado alto ou crítico (seção 8) | atendido |
| Static_Build gerado pelo Toolchain Latest_Stable | Tabela "Toolchain" abaixo, com a saída de `npm outdated`. Todos os pacotes do Toolchain estão na Latest_Stable, exceto `typescript` (6.0.3 em vez de 7.0.2), com justificativa do Requisito 2.3. Build de 2026-12-10: `npm run build` sai com 0, 38 s, 3 hashes de CSP | atendido |
| `svelte-check` com zero erros | `npm run check`: 0 erros e 0 avisos (tarefa 7.6, repetido nas tarefas 9.1 e 15.3). Lint: `npm run lint:frontend` com 0 erros e 3172 avisos de estilo. Inventário: `npm run inventory:svelte:check` sem Legacy_Syntax | atendido |
| Todos os Rocket_Behaviors verificados no navegador (inclusive os três cenários de Org_Branding) | `tests/e2e/test_e2e_rocket_behaviors.py` (19 testes), `test_e2e_org_branding.py` (cenários 1, 2 e 3: diretório ausente, com logo e slides, com arquivo inválido), `test_e2e_csp.py`, `test_e2e_editor_i18n.py`, `test_e2e_domains.py` e `test_e2e_keys.py`. Resultado contra a imagem final: 184 passam e 1 pulado (seção 11 e tarefas 15.1 a 15.3). Ressalva registrada: a transcrição real de fala depende de um motor configurado na implantação e foi verificada com a resposta do servidor simulada (seção da tarefa 15.1) | atendido (com ressalva) |
| Test_Suite e todas as varreduras passando | pytest 1072, frontend 51, E2E 184 e 1 pulado, neutralidade OK (4658 arquivos), Semgrep 0, Trivy fs e imagem 0, pip-audit 0, ZAP 0 FAIL (seção 8 e tarefa 15.3) | atendido |
| Provenance_Check passando | `.venv\Scripts\python.exe scripts/provenance-check.py`: OK (Base_Version 0.6.5), tarefa 15.4. Ver seção 15 | atendido |

### Toolchain: versões e `npm outdated` (Requisitos 2.1, 2.2, 2.4 e 2.8)

Saída de `npm outdated` em 2026-12-10 (Node 24.16.0, npm 11.13.0), só as linhas relevantes:

| Pacote | Instalado | Latest | Situação |
| --- | --- | --- | --- |
| `svelte` | 5.60.2 | 5.60.2 | Latest_Stable (não aparece em `npm outdated`) |
| `@sveltejs/kit` | 3.5.2 | 3.5.2 | Latest_Stable |
| `@sveltejs/adapter-static` | 4.0.1 | 4.0.1 | Latest_Stable |
| `@sveltejs/vite-plugin-svelte` | 7.3.3 | 7.3.3 | Latest_Stable |
| `vite` | 8.4.2 | 8.4.2 | Latest_Stable |
| `svelte-check` | 4.7.9 | 4.7.9 | Latest_Stable |
| `tailwindcss` e `@tailwindcss/postcss` | 4.3.5 | 4.3.5 | Latest_Stable |
| `eslint` e `eslint-plugin-svelte` | 10.16.0 e 3.24.1 | iguais | Latest_Stable |
| `typescript` | 6.0.3 | 7.0.2 | Exceção do Requisito 2.3 (abaixo) |

`npm ls` da árvore de Toolchain sai com 0 e sem pacote inválido. `npm install` e `npm ci` não geram erro de peer dependency.

**Exceção do Requisito 2.3 (`typescript`).** O `@sveltejs/kit` 3.5.2 declara o peer `typescript ^6 || ^7.1`. A versão 7.0.2 não atende a esse peer, então fica a 6.0.3, a última 6.x. Reavaliar quando houver a 7.1 ou posterior.

Outras linhas do `npm outdated`, fora do Toolchain (não são Vite plugins, SvelteKit, Svelte, Tailwind nem verificadores) e sem achado de segurança no `npm audit`: `@azure/msal-browser`, `@types/node` (24.x acompanha o Node 24 da imagem), `codemirror-lang-hcl`, `eventsource-parser`, `html2canvas-pro`, `idb`, `js-sha256`, `marked`, `mermaid`, `prosemirror-view` (correção 1.44.3 dentro da faixa declarada), `undici` e `prettier-plugin-svelte` (4.2.0 aceita `svelte ^5` e `prettier ^3`, então é compatível; é só formatação e não foi atualizado). Atualizá-los não é exigido por esta spec.

**Node.js (Requisito 2.8).** `engines.node` é `>=22.17.0 <25` (mínimo do SvelteKit 3). O Dockerfile constrói o Static_Build em `node:24-alpine`. A máquina de desenvolvimento usa o Node 24.16.0.
## Etapa A, tarefa 3.2: correções do compilador e svelte-check

Correções exigidas pelo Svelte 5 e pelo Vite 8 (Rolldown):

- `src/lib/apis/index.ts`: o parâmetro `type?: string = 'web_search'` (opcional e com valor padrão) virou `type: string = 'web_search'`.
- `src/lib/components/chat/Chat.svelte`: os parâmetros `chatId` de `chatCompletedHandler` e `chatActionHandler` sombreavam o store `chatId` usado como `$chatId` (`store_invalid_scoped_subscription`). Foram renomeados para `_chatId`.
- `src/lib/components/layout/Sidebar/RecursiveFolder.svelte`: havia `<button>` dentro de `<button>` (`node_invalid_placement`). O botão externo virou `<div role="button" tabindex="0">`, com tratamento de Enter e Espaço, e o contêiner do menu virou `<div role="presentation">`.
- `src/app.d.ts`: declarações de `APP_VERSION`, `APP_BASE_VERSION`, `APP_BUILD_HASH`, `google`, `gapi` e dos módulos `file-saver` e `sortablejs`. `@types/node` 24 entrou em `devDependencies`.

Resultado: `npm run build` sem erros. O `svelte-check` passou de 3880 erros (antes) para 3862 erros e 212 avisos (eram 3888 antes das declarações).

Erros restantes, por categoria (aproximado): 1274 "Cannot use 'i18n' as a store" (`getContext('i18n')` sem tipo), 679 propriedades inexistentes no tipo, 604 e 219 variáveis com tipo `any` implícito, 467 parâmetros `any` implícitos, 197 valores possivelmente nulos e o restante incompatibilidades de tipos. Todos são ruído de tipagem de código JavaScript sem anotações sob `strict`, já presente na Base_Version. Nenhum vem da sintaxe legada nem da compilação do Svelte 5.

## Checkpoint da Etapa A (tarefa 4, 2026-12-09)

Decisão sobre o `svelte-check`: o resíduo de cerca de 3862 erros de tipagem descrito acima fica aceito até as Etapas C e D. Neste checkpoint, "`svelte-check` passando" significa nenhuma categoria de erro nova em relação à linha de base e nenhum erro vindo da compilação do Svelte 5. A tarefa 7.6 continua com a meta de zero erros, e o item do checklist final segue aberto.

Portões, no commit `9517d8a`:

| Portão | Resultado |
| --- | --- |
| `npm run build` | sem erros |
| `npm run test:frontend` | 37 passaram, 0 falharam |
| `.venv\Scripts\python.exe -m pytest tests/unit tests/property -q` | 959 passaram, 0 falharam (12 min 55 s) |

Conferência no navegador (Chromium do Playwright) com `scripts/dev.ps1` (Vite em 17100, uvicorn em 17101), Postgres e Keycloak do compose, contêiner `app` parado durante o teste. Login pelo SSO com o usuário `administrador`. Todos os passos passaram:

- introdução com a frase de abertura e a seta Continuar;
- seletor de idioma com pt-BR selecionado por padrão;
- botão SSO, login no Keycloak e volta ao chat com sessão de `administrador@example.com` (papel admin);
- editor rico do chat: digitação e atalho Markdown de negrito funcionando (sem modelo configurado, o envio não gera resposta);
- painel Controles de Chat (paneforge) abre e fecha;
- modal Configurações;
- Administração > Configurações > Geral com o campo Allowed_Domains.

Capturas e log: `.audit-reports/svelte5/stageA/` (fora do Git). A mesma verificação contra a imagem Svelte 4 (`rocket-web:0.1.0-owui0.6.5`) está em `.audit-reports/svelte5/stageA-container/`.

Mensagens do console do navegador, comparadas com a imagem Svelte 4:

| Mensagem | Svelte 4 (imagem) | Svelte 5 (dev) | Tratamento |
| --- | --- | --- | --- |
| `console.error` "Assertion failed!" em `paneforge` (`dist/internal/utils/assert.js`), uma vez ao abrir o chat | não aparece | aparece | Nova. O `paneforge` 0.0.6 é uma biblioteca de Svelte 4. O painel abre, fecha e redimensiona normalmente. Fica para a tarefa 5.2 (versão do `paneforge` para Svelte 5) |
| `[tiptap warn]: Duplicate extension names found: ['codeBlock']` | aparece | aparece | Já existia. Fica para a tarefa 5.4 (Tiptap 3) |
| CSP bloqueia imagens de `img.shields.io` em Administração > Geral | aparece | não aparece (o Vite de desenvolvimento não envia CSP) | Já existia (seção 8). Fica para a tarefa 15.1 |

As requisições canceladas durante o redirecionamento do login (módulos do Vite carregados por antecipação) são efeito da navegação e não indicam erro.

Observação de ambiente: um processo filho órfão do `uvicorn --reload` de uma execução anterior do `dev.ps1` continuava ocupando a porta 17101 e respondia ao `/health`, o que fazia o callback do SSO falhar com "Não foi possível entrar". Encerrado esse processo, o login funcionou. No Windows, se o SSO falhar no modo de desenvolvimento, confira com `netstat -ano | findstr :17101` se não sobrou processo antigo na porta.

## Etapa B, tarefa 5.1: bits-ui 2

Guia oficial consultado: guia de migração do bits-ui (bits-ui.com, v0 para v1) e documentação do bits-ui 2.
Versão: `bits-ui` ^0.22.0 para ^2.24.0 (2.24.0, peer `svelte` ^5.33.0). O `@melt-ui/svelte` aninhado (peer `svelte` < 5) saiu da árvore; `npm ls` sem pacote inválido.

Camada de encapsulamento em `src/lib/components/common/bits/`: `index.ts` exporta `DropdownMenu`, `Select`, `Switch` e `Pagination`. Nenhum componente fora dessa pasta importa `bits-ui` diretamente (19 arquivos migrados).
| Wrapper | Função |
| --- | --- |
| `MenuRoot.svelte` | `DropdownMenu.Root` com `open` vinculável, `onOpenChange`, e as opções antigas `closeFocus` (vira `onCloseAutoFocus` com `preventDefault`) e `typeahead` (aceita e ignora) |
| `MenuContent.svelte` e `MenuSubContent.svelte` | Conteúdo com `forceMount` e snippet `child`, mantendo a transição `flyAndScale` (prop `transition`) |
| `DropdownMenu.Item`, `Trigger`, `Sub`, `SubTrigger` | Repassados do bits-ui |

Mudanças de comportamento e de API:
- `on:click` em `DropdownMenu.Item` e `SubTrigger` virou `onclick` (56 usos); o bits-ui 2 não usa mais eventos de componente.
- A prop `transition` do conteúdo deixou de existir no bits-ui; a transição agora é aplicada pelo wrapper.
- `common/Selector.svelte` (sem uso no momento) foi reescrito em runes para a API nova de `Select` (`type="single"`, `bind:value`, `Select.Portal`); o `Select.Value` foi trocado por texto do item escolhido.
- `Pagination.svelte`: `let:pages` virou snippet `children({ pages })`.
- `Switch.svelte`: sem mudança além do import.
- `typeahead` não existe no menu do bits-ui 2; a busca por letra do teclado nos menus segue o padrão da biblioteca.
- `svelte-check`: 3863 erros (linha da etapa A: 3862); saíram erros de props antigas e entraram 4 de parâmetros sem tipo em arquivos legados, sem categoria nova.

Verificação: `npm run build` sem erros, `npm run test:frontend` 37 passaram. Navegador (Playwright, `scripts/dev.ps1`, `.audit-reports/svelte5/stageB1/`): seletor de modelos abre e fecha com Escape, menu do usuário, Configurações, menu de item de conversa na barra lateral, tooltip (tippy) e Administração > Geral funcionam. Console: só as duas mensagens já registradas no checkpoint da Etapa A (paneforge, tarefa 5.2; tiptap, tarefa 5.4). O submenu "Baixar" não foi exercitado pelo script.

## Etapa B, tarefa 5.2: svelte-sonner, paneforge e @xyflow/svelte

Guias oficiais consultados: documentação do svelte-sonner (README do pacote), documentação do Paneforge 1.x (paneforge.com) e guia de migração do Svelte Flow para Svelte 5 (svelteflow.dev, "Migrate to Svelte Flow 1.0"), conferidos contra os tipos publicados em `node_modules`.

Versões: `svelte-sonner` ^0.3.19 para ^1.2.3, `paneforge` ^0.0.6 para ^1.0.2 e `@xyflow/svelte` ^0.1.19 para ^2.0.3 (a Latest_Stable é a 2.x, que mantém a API do 1.x com runes). `npm install` sem erro de peer dependency.

Mudanças:

- `svelte-sonner`: a API `toast(...)` (88 arquivos) não mudou. O `<Toaster>` de `src/routes/+layout.svelte` continua com `theme`, `richColors` e `position`, aceitos pela 1.x. Nenhum arquivo alterado.
- `paneforge` 1.x: os componentes `PaneGroup`, `Pane` e `PaneResizer` e as props `defaultSize`, `collapsible`, `onResize` e `onCollapse` continuam. A API imperativa (`resize`, `collapse`, `expand`, `getSize`, `isExpanded`) passou a ser exportada pelo componente, então `bind:pane` virou `bind:this={pane}` em `ChatControls.svelte`. `Chat.svelte` e `workspace/Knowledge/KnowledgeBase.svelte` não precisaram de mudança. O `console.error` "Assertion failed!" do paneforge 0.0.6 (checkpoint da Etapa A) não aparece mais.
- `@xyflow/svelte` 2.x: `nodes` e `edges` deixaram de ser stores e viraram `$state.raw` com `bind:nodes` e `bind:edges`. `useStore` saiu: largura e altura vêm de `useSvelteFlowStore()`, e `useNodesInitialized()` devolve `{ current }`. O evento `on:nodeclick` virou o callback `onnodeclick({ node, event })`. Os três arquivos do Overview foram escritos inteiros em runes (sem `export let`):
  - `chat/Overview.svelte`: `$props()` com `history`, `onclose` e `onnodeclick`; `$effect` com `untrack` no lugar dos `$:` e das assinaturas de store. O callback `onnodeclick` repassa `{ detail: { node } }` para manter o contrato usado em `ChatControls.svelte`.
  - `chat/Overview/Flow.svelte`: `$bindable` para `nodes` e `edges`, `colorMode` em `$derived`.
  - `chat/Overview/Node.svelte`: `let { data }: NodeProps = $props()`. Como os nós são `$state.raw`, mudar `data.message.favorite` não redesenha o nó; o coração usa um `$state` local e continua gravando em `data.message.favorite`, como antes.
  - `ChatControls.svelte` (ainda com sintaxe legada) passa `onnodeclick` e `onclose` para o `Overview`.

Verificação: `npm run build` sem erros, `npm run test:frontend` 37 passaram, `pytest tests/unit tests/property` 959 passaram, neutralidade OK. `svelte-check`: 3862 erros e 213 avisos (tarefa 5.1: 3863), sem categoria nova e sem erro nos arquivos alterados. Navegador (Playwright, `scripts/dev.ps1`, `.audit-reports/svelte5/stageB2/`): o painel de Controles abre (339 px), redimensiona arrastando o divisor (339 para 493 px) e fecha; o Overview de uma conversa com 3 mensagens mostra 3 nós e 2 arestas, o arraste move a viewport e o clique no nó funciona; salvar Administração > Geral mostra o toast "Configurações salvas com sucesso!". Console: só o aviso do tiptap (`Duplicate extension names found: ['codeBlock']`), já registrado no checkpoint da Etapa A, para a tarefa 5.4.
## Etapa B, tarefa 5.3: pacotes sem uso e substituídos

- `@sveltejs/svelte-virtual-list`: nenhum import em `src/` (inclusive dinâmico, verificado com `git grep`). Removido sem criar `VirtualList.svelte`. O aviso do `vite-plugin-svelte` sobre o campo `svelte` sem condição em `exports` some junto.
- `svelte-confetti`: removido, com o efeito de confete em `ChangelogModal.svelte` (único uso; não é um Rocket_Behavior). O modal não tem outra mudança.
- `@sveltejs/adapter-auto` e `@sveltejs/adapter-node`: sem import (`svelte.config.js` usa `adapter-static`). Removidos.
- `@pyscript/core` e `@mediapipe/tasks-vision`: já tinham saído na tarefa 7.2 do hardening. `vite-plugin-static-copy`: também removido lá e não é usado em `vite.config.ts`. A tarefa 9.1 só precisa confirmar que continua sem necessidade.
- `uv.lock`: arquivo herdado da Base_Version, sem uso (o Dockerfile instala `backend/requirements.txt`). Apagado, junto com a exceção dele em `scripts/neutrality-allowlist.json`. Isso tira os 25 críticos, 261 altos, 248 médios e 68 baixos de falso positivo do Trivy fs. Os caminhos `uv.lock` nos filtros de `.github/workflows` ficam, pois só disparam fluxos.
- Resultado: `npm install` sem erro de peer, build, `test:frontend` (37 testes) e `check-neutrality` passando.

## Etapa B, tarefa 5.4: Tiptap 3

Guia oficial consultado: guia de atualização do Tiptap 2 para 3 (tiptap.dev), conferido contra os tipos publicados em `node_modules`.

Versões: todos os `@tiptap/*` (`core`, `pm`, `starter-kit`, `extension-code-block-lowlight`, `extension-highlight`, `extension-placeholder`, `extension-typography`) de ^2.x para ^3.35.2. `npm install` sem erro de peer dependency (`lowlight` 3.3 já atendia a `^2 || ^3`).

Mudanças de comportamento e de código:

- `RichTextInput.svelte`: `StarterKit` passou a `StarterKit.configure({ codeBlock: false })`. O `CodeBlockLowlight` substitui o bloco de código padrão. Isso elimina o aviso `[tiptap warn]: Duplicate extension names found: ['codeBlock']` que aparecia no console desde a Etapa A. Nenhuma outra linha do componente mudou: `Editor`, `Highlight`, `Typography`, `Placeholder` e a extensão `AutoCompletion.js` (API de `Extension` e plugins ProseMirror) funcionam sem alteração.
- O `StarterKit` 3 inclui agora `link`, `underline` e `listKeymap`. Elas não eram usadas como extensões separadas aqui, então não há duplicata. Efeito: `Ctrl+U` sublinha e links colados ou digitados viram `<a>` no editor. O conteúdo continua passando por `sanitizeEditorContent` (`rocketSanitize`) antes de `setContent` e antes da criação do `Editor`, o que o teste estático de `tests/frontend/markdown-components.test.mjs` confere.
- `@tiptap/extension-placeholder` 3.x só reexporta o `Placeholder` de `@tiptap/extensions`. O import atual continua válido. Trocar o import fica para uma revisão futura.
- Colar markdown: sem mudança em relação à versão 2. Texto com `# `, `- ` colado é inserido como parágrafos de texto, e só negrito e código inline em linha viram formatação (regras de colagem do Tiptap). A conversão completa de markdown em `setContent` (via `marked`) continua como antes.

Verificação: `npm run build` sem erros, `npm run test:frontend` 37 passaram, `svelte-check` 3859 erros (antes 3862), sem categoria nova. Navegador (Playwright, `scripts/dev.ps1`, `.audit-reports/svelte5/stageB3/editor_check.py`): digitar, `Ctrl+B` (`<strong>`), `Shift+Enter` (`<br>`), colar markdown, `/` mostra a sugestão de prompt, bloco de código com realce, e console sem avisos do tiptap. O `#` não mostrou sugestão de base de conhecimento com uma base recém-criada, e o resultado é idêntico com o código anterior (testado com `git stash`), então não é regressão desta tarefa; fica anotado para a revisão da Etapa C (`Commands/Knowledge.svelte`).

## Etapa B, tarefa 5.5: i18next 27

Guia oficial consultado: guia de migração do i18next (i18next.com/misc/migration-guide, 23 até 27). A versão estável mais recente é a 27.x, então o salto passa pelas mudanças de padrão da 26 e da 27.

Versões: `i18next` ^23.10.0 para ^27.2.2 (instalada 27.2.11), `i18next-browser-languagedetector` ^7.2.0 para ^8.3.1, `i18next-resources-to-backend` ^1.2.0 para ^1.3.0 (última). `npm install` sem erro de peer dependency. O `i18next-cli` 1.97.0 (já na última) traz o próprio `i18next` 27.2.2 aninhado, usado só pelo comando `i18n:parse`.

Mudanças do guia avaliadas contra `src/lib/i18n/index.ts`, que **não precisou de alteração**:
- `fallbackLng` passa a ser `false` por padrão: o código já define `fallbackLng` (`DEFAULT_LOCALE` ou `en-US`).
- `returnEmptyString` passa a ser `false`: o código já usava `false`.
- Código de idioma sem região vira minúsculo (`EN` vira `en`): os diretórios de `locales/` já são minúsculos (`ar`, `bg-BG`, etc.).
- O escape de `/` mudou: `escapeValue: false` já está ativo, pois o Svelte escapa na saída.
- Mudanças só de tipos (`strictInterpolationChecks`): o projeto não tipa os recursos.
- `i18next-browser-languagedetector` 8: a API de `detection` (`order`, `caches`, `lookupQuerystring`, `lookupLocalStorage`) continua igual.

Regra de persistência mantida: `caches: []` impede que o detector grave o idioma; só `changeLanguage(lang, true)` grava `localStorage.locale`. O idioma padrão continua vindo de `DEFAULT_LOCALE` (`backendConfig.default_locale`, pt-BR).

`i18n:parse` (`i18next-cli extract`): roda com o i18next 27 e termina com sucesso (1048 chaves, executado com `--dry-run`; nenhum arquivo de tradução alterado).

`npm audit`: nenhum achado de `i18next` (o achado médio da 23 saiu). Resta o achado de `i18next-cli` por `minimatch` (ferramenta de desenvolvimento, fora do build; fica para a tarefa 13.3).

Verificação: `npm run build` sem erros, `npm run test:frontend` 37 passaram, `svelte-check` 3859 erros (igual à tarefa 5.4). Navegador (Playwright, `scripts/dev.ps1`, `.audit-reports/svelte5/stageB5/i18n_check.py`): navegador novo (locale do navegador en-US, sem localStorage) abre com a frase de abertura em pt-BR, `html lang` pt-BR e login "Faça login em Rocket" / "Continuar com SSO", sem gravar `locale`. Trocar para English na tela de login muda os textos ("Sign in to Rocket", "Continue with SSO") e grava `locale=en-US`; recarregar mantém inglês; limpar o localStorage volta ao pt-BR. Em Configurações > Geral, trocar para English e voltar para pt-BR funciona e grava o idioma. Console sem erros nem avisos.

## Etapa B, tarefa 5.6: teste de navegador do editor e dos idiomas
Arquivo novo: `tests/e2e/test_e2e_editor_i18n.py` (pytest + Playwright). Pula com o motivo quando o Playwright, o Chromium, o Rocket Web (`ROCKET_E2E_BASE_URL`, padrão `http://localhost:17100`) ou o login SSO não estão disponíveis, e falha com `ROCKET_WEB_E2E_STRICT=1`. A senha vem de `ROCKET_E2E_PASSWORD` ou `ROCKET_PASSWORD_ADMIN` (ambiente ou `.env`) e nunca é impressa.
- Idiomas: para cada diretório de `src/lib/i18n/locales/` (54), grava `localStorage.locale`, recarrega o login e confere que o botão do SSO tem exatamente o texto da chave `Continue with {{provider}}` do catálogo. Texto esperado: valor do catálogo, senão o do idioma base (`ar-BH` usa `ar`, como o i18next), senão a chave. Um contexto de navegador é reaproveitado. Teste extra: o padrão é pt-BR sem gravar `locale`, e o seletor `#rocket-login-lang` troca e grava.
- Catálogos corrigidos: `id-ID` e `lt-LT` traziam `{{penyedia}}` e `{{tiekėju}}` no lugar de `{{provider}}`, o que mostrava o texto cru na tela. Agora usam `{{provider}}`. Um teste estático por catálogo confere o nome do placeholder.
- Editor (logado no SSO): digitar, `Ctrl+B` (`<strong>`), `Ctrl+I` (`<em>`), `Shift+Enter` (um `<br>` no mesmo parágrafo), colar texto com negrito e código inline, colar texto em várias linhas, colar HTML com `<img onerror>` e `<script>` (nada executa), cerca de código (` ```js `), `/` mostra o prompt criado pela API (removido no fim), `#` lista a base de conhecimento criada pela API (removida no fim), `#zzbase` filtra pelo nome, e `Enter` envia sem inserir parágrafo (sem modelo, aparece um aviso).
- O `#` "sem sugestão" da tarefa 5.4 não era defeito do componente: o contêiner `#commands-container` aparece primeiro com um indicador de carregamento, e a checagem anterior olhava cedo demais. Com a espera pelo texto, `#` e `#nome` funcionam também no código atual. Não há pendência para a Etapa C.
- Um rascunho do teste anterior é restaurado do `localStorage` (`chat-input-*`) e quebrava o teste seguinte. Os testes limpam essas chaves antes de abrir a página.
- Execução: pilha de desenvolvimento (`scripts/dev.ps1`), pois o contêiner ainda roda a imagem Svelte 4. 121 testes passaram, em 3 execuções seguidas. O contêiner `rocket-web-app-1` foi restaurado depois.

## Checkpoint da Etapa B (tarefa 6, 2026-12-09)
Portões, no commit `c09b097` (sem alteração de código neste checkpoint):
| Portão | Resultado |
| --- | --- |
| `npm run build` | sem erros |
| `npm run test:frontend` | 37 passaram, 0 falharam |
| `.venv\Scripts\python.exe -m pytest tests/unit tests/property -q` | 959 passaram, 0 falharam (13 min 56 s) |
| `npm ls` | sai com 0, sem pacote inválido nem erro de peer dependency |
| `npm run check` (`svelte-check`) | 3859 erros e 213 avisos em 181 arquivos (Etapa A: 3862 erros), sem categoria nova, sem erro vindo do compilador do Svelte 5 |
| `npm audit --omit=dev` | 7 achados: 6 baixos e 1 alto. O alto é o `@sveltejs/kit` 2.x (`<=3.1.0`) e o `cookie` que ele traz; a correção é o SvelteKit 3 da tarefa 9.1. O `katex` aninhado em `mermaid` fica para a tarefa 13.3 |
| E2E contra a pilha de desenvolvimento (`scripts/dev.ps1`): `test_e2e_editor_i18n.py` e `test_e2e_preservation.py` | 128 passaram, 1 pulado, 1 falhou (abaixo) |
A falha é `test_security_headers_and_cors_on_running_stack`: ele espera `X-Frame-Options: DENY` em `/health`, mas esses cabeçalhos vêm de variáveis do `docker-compose.yaml` (`XFRAME_OPTIONS`, `CONTENT_SECURITY_POLICY`) que o `dev.ps1` não define. O `/health` direto no uvicorn (17101) também não os envia. É limite do ambiente de desenvolvimento, não regressão da migração; o teste vale contra o contêiner e é reexecutado na tarefa 15.2.
Procedimento: contêiner `rocket-web-app-1` parado, `dev.ps1` em execução, depois processos nas portas 17100 e 17101 encerrados e o contêiner reiniciado. Logs em `.audit-reports/svelte5/stageB/` (fora do Git).

## Etapa C, tarefa 7.1: common/ e icons/ para runes
Ferramenta: `migrate()` de `svelte/compiler` (a mesma do `npx sv migrate svelte-5`, aplicada por arquivo), com revisão manual de cada arquivo. 84 ícones e 37 componentes de `common/` (mais `bits/`) sem sintaxe legada. Os `run()` de `svelte/legacy` viraram `$derived`, `$effect` ou `$effect.pre`.

Contratos que mudaram (os chamadores fora de `common/` foram atualizados no mesmo commit; o valor do callback é o antigo `e.detail`):
| Componente | Antes | Depois |
| --- | --- | --- |
| `Banner` | `on:dismiss` | `ondismiss(id)` |
| `Checkbox` | `on:change` | `onchange(estado)` |
| `Collapsible`, `Dropdown`, `Switch` | `on:change` | `onchange(valor)` |
| `ConfirmDialog` | `on:confirm`, `on:cancel` | `onconfirm(inputValue)`, `oncancel()` (a prop `onConfirm` continua) |
| `Drawer` | `on:close` | `onclose()` |
| `FileItem` | `on:click`, `on:dismiss` | `onclick()`, `ondismiss()` |
| `Folder` | `on:change`, `on:import`, `on:drop` | `onchange`, `onimport`, `ondrop` |
| `Loader` | `on:visible` | `onvisible()` |
| `RichTextInput` | `on:focus`, `on:keyup`, `on:keydown`, `on:paste` (detail `{ event }`) | `onfocus`, `onkeyup`, `onkeydown`, `onpaste` com o mesmo `{ event }` |
| `SlideShow` | `on:done` | `ondone()` |
| `Tags`, `TagList`, `TagInput`, `Valves` | `on:add`, `on:delete`, `on:change` | `onadd(nome)`, `ondelete(nome)`, `onchange()` |

Slots: `children` e `content` (Dropdown, Collapsible) são snippets; os chamadores legados continuam com `slot="content"`, que o Svelte 5 entrega como o snippet `content` (verificado no navegador).

Escolhas e armadilhas:
- `Modal`, `Drawer`, `ConfirmDialog` e `ImagePreview` movem o elemento para `document.body`. O efeito virou `$effect.pre`: com `$effect` o bloco `{#if show}` remove o elemento antes do efeito, e o `overflow` do `body` ficaria em `hidden`.
- `Switch` e `Collapsible` disparavam `change` na inicialização no Svelte 4 antes de existir ouvinte (o evento se perdia). Com callbacks o evento chegaria ao montar e salvaria configurações sem ação do usuário (visto em Administração > Conexões). Agora só notificam mudança real, fora do rastreamento (`untrack`).
- `RichTextInput`: `$head` renomeado (`$` é reservado em runes). `turndownService` deixou de ser `$state`. `panzoom` usa `$state.raw`. `tippy` fica em variável comum.
- `Checkbox` renomeia a prop interna (`state`) porque `$state` conflita com uma variável chamada `state`.

Verificação: `npm run build` sem erros, `npm run test:frontend` 37 passaram, `svelte-check` 3844 erros (antes 3859), nenhum aviso de sintaxe legada em `common/` nem em `icons/`. Navegador (Playwright, `scripts/dev.ps1`, `.audit-reports/svelte5/stageC1/`): tooltip, menu do usuário (Dropdown), Configurações (Modal) com Escape e `overflow` restaurado, painel de Controles e Collapsible, Switch em Conexões (sem salvar ao montar), ConfirmDialog em Documentos com Escape. E2E `test_e2e_editor_i18n.py` e `test_e2e_preservation.py`: 128 passaram, 1 pulado (cabeçalhos de segurança, só valem no contêiner).

## Etapa C, tarefa 7.2: layout/ para runes
Mesmo método da 7.1 (`migrate()` de `svelte/compiler` por arquivo, revisão manual). Os 15 componentes de `src/lib/components/layout/` ficam sem sintaxe legada (inventário: 131 pendentes, 140 migrados no total, antes 147 e 124). Não existe `SearchModal` em `layout/`; a busca é o `Sidebar/SearchInput.svelte`. Também migrado, por ser dependência direta do menu de chat: `chat/Tags.svelte`.

Contratos que mudaram (chamadores atualizados no mesmo commit; o valor do callback é o antigo `e.detail`):
| Componente | Antes | Depois |
| --- | --- | --- |
| `UserMenu` | `on:change`, `on:show` | `onchange(aberto)`, `onshow('archived-chat')` |
| `UpdateInfoToast` | `on:close` | `onclose()` |
| `ArchivedChatsModal` | `on:change` | `onchange()` |
| `ChatItem` | `on:select`, `on:unselect`, `on:change`, `on:tag` | `onselect()`, `onunselect()`, `onchange()`, `ontag({ type, name })` |
| `ChatMenu` | `on:change`, `on:tag` | `onchange()`, `ontag({ type, name })` |
| `FolderMenu` | `on:rename`, `on:export`, `on:delete`, `on:close` | `onrename()`, `onexport()`, `ondelete()`, `onclose()` |
| `Folders`, `RecursiveFolder` | `on:import`, `on:update`, `on:change`, `on:open` | `onimport({ folderId, items })`, `onupdate()`, `onchange()`, `onopen(estado)`; `folders` passa a `bind:folders` |
| `SearchInput` | `on:input` | `oninput()` |
| `chat/Tags` | `on:add`, `on:delete` (detail `{ name }`) | `onadd({ name })`, `ondelete({ name })` |

Escolhas e armadilhas:
- O `migrate()` gerou um `import` quebrado em `RecursiveFolder` (caminho absoluto do próprio arquivo); corrigido para `./RecursiveFolder.svelte`.
- `$:` com valor virou `$derived` (`SearchInput`: `lastWord`, `filteredOptions`, `filteredTags`; `Folders`: `folderList`). `$:` com chamada (`checkPinned`, `loadChat`, carga dos arquivados) virou `$effect` com a chamada em `untrack`, para manter a dependência só no gatilho (`show`, `mouseOver`), como no Svelte 4.
- `RecursiveFolder` altera `folders[...]`; sem `bind:` o Svelte 5 avisava `ownership_invalid_mutation` no console. O `bind:folders` vai de `Sidebar` até `RecursiveFolder` (inclusive na recursão).
- `on:close` do `Tags` no `ChatMenu` nunca era disparado (o `Tags` não emitia `close`); removido.
- `ChatItem`: `chatTitle` começa vazio (só é usado depois de `chatTitle = title` ao iniciar a edição); evita o aviso de captura do valor inicial.
- `stopPropagation` de `svelte/legacy` trocado por `e.stopPropagation()` no `SearchInput`.
- Sem mudança de texto em `Overlay/AccountPending.svelte` (só `$state` e `onclick`).

Verificação: `npm run build` sem erros; `npm run test:frontend` 37 passaram; `svelte-check` 3830 erros e 190 avisos (7.1: 3844; linha de base 3844 no pedido), sem erro novo em `layout/`. Navegador (Playwright em `scripts/dev.ps1`, `.audit-reports/svelte5/stageC2/smoke.py`, fora do Git): abrir e fechar a barra lateral, novo chat, menu do chat (renomear, fixar, arquivar, excluir com cancelar e confirmar), modal de arquivados (listar, Escape e `overflow` restaurado), pasta (criar, renomear pelo menu, arrastar um chat para dentro, excluir com confirmação), busca (`tag:` e texto), menu do usuário (Configurações, Painel do Admin, Sair). Todos passaram; zero avisos `ownership_invalid_mutation` depois do `bind:folders`. A mesma verificação do menu de chat na linha de base (commit anterior) tem o mesmo comportamento: o conteúdo do menu fica dentro do bloco `invisible group-hover:visible`, então o teste usa `dispatch_event("click")` nos itens. E2E `test_e2e_editor_i18n.py` e `test_e2e_preservation.py`: 128 passaram, 1 pulado, `test_security_headers_and_cors_on_running_stack` fora (só vale no contêiner). Contêiner `rocket-web-app-1` reiniciado depois.

## Etapa C, tarefa 7.3: chat/ para runes (em andamento, por blocos)
Mesmo método da 7.1 e 7.2 (`migrate()` de `svelte/compiler` por arquivo, revisão manual). Cada bloco é um commit que constrói e passa em `npm run test:frontend`. O valor do callback é o antigo `e.detail`.

Contratos que mudaram:
| Componente | Antes | Depois |
| --- | --- | --- |
| `Messages/Markdown`, `Markdown/MarkdownTokens` | `on:update`, `on:code` | `onupdate({ raw, oldContent, newContent })`, `oncode({ lang, code })` |
| `Messages/ContentRenderer` | `on:update` | `onupdate(detail)`; o tratamento de `code` (detecção de artefatos) continua dentro dele |
| `Messages/RateComment` | `on:save` | `onsave(detail)` |

Escolhas e armadilhas (bloco 1: Messages/Markdown/*, Citations, CodeBlock, RateComment e folhas):
- `$:` com valor virou `$derived` (`Citations`: `citations`, `showRelevance`, `showPercentage`; `CitationsModal`: `mergedDocuments`; `Source`: `attributes`). `$:` com chamada virou `$effect.pre` com a chamada em `untrack` (`CodeBlock`, `RateComment`), para manter a ordem de execução do Svelte 4 (antes da primeira renderização) e a dependência só no gatilho. `Markdown` usa `$effect.pre` para calcular os tokens antes da primeira renderização.
- `CodeBlock`: `_token` usa `$state.raw` (o token do marked é grande e só é substituído, nunca alterado por dentro), para não criar proxies profundos durante o streaming. `securityLevel: 'strict'` do mermaid e `trust: false` do KaTeX seguem iguais.
- `MarkdownTokens` e `MarkdownInlineTokens` chamam a si mesmos por import em vez de `<svelte:self>`. As chamadas recursivas não repassavam `code`/`update` no Svelte 4 e continuam sem repassar.
- `WebSearchResults`: a variável `state` virou `open` (o migrador não aceita o nome `state`).

## Etapa C, tarefa 7.4: workspace/ e admin/ para runes
Mesmo método (`migrate()` de `svelte/compiler` por arquivo, revisão manual). Os 19 arquivos de `src/lib/components/workspace/` e os 34 de `src/lib/components/admin/` ficam sem sintaxe legada (inventário: 0 pendentes nos dois diretórios). O campo Allowed_Domains de `admin/Settings/General.svelte` não mudou de comportamento (leitura e gravação por `/api/v1/rocket/allowed-domains`, toast de sucesso, valor vale no próximo login).

Contratos que mudaram (chamadores atualizados no mesmo commit; o valor do callback é o antigo `e.detail`):
| Componente | Antes | Depois |
| --- | --- | --- |
| `workspace/Knowledge/ItemMenu`, `admin/Evaluations/FeedbackMenu` | `on:delete` | `ondelete()` |
| `workspace/Knowledge/KnowledgeBase/AddContentMenu` | `on:upload`, `on:sync` | `onupload({ type })`, `onsync({ type })` |
| `workspace/Knowledge/KnowledgeBase/AddTextContentModal` | `on:submit` | `onsubmit({ name, content })` |
| `workspace/Knowledge/KnowledgeBase/Files` | `on:click`, `on:delete` | `onclick(fileId)`, `ondelete(fileId)` |
| `workspace/Models/Knowledge/Selector` | `on:select` | `onselect(item)` |
| `admin/Settings/{Audio,Connections,Documents,Evaluations,Images,Interface}`, `admin/Users/UserList/{AddUserModal,EditUserModal}` | `on:save` | `onsave()` |
| `admin/Settings/Evaluations/ArenaModelModal` | `on:submit`, `on:delete` | `onsubmit(model)`, `ondelete(model)` |
| `admin/Settings/Evaluations/Model` | `on:edit`, `on:delete` | `onedit(model)`, `ondelete()` |

Escolhas e armadilhas:
- `$:` que só calculava valor virou `$derived` (listas filtradas em `Knowledge`, `Models`, `Prompts`, `KnowledgeBase`, `Selector`, `Settings/Models`, `Groups/Users`; `fuse` em `Knowledge` e `KnowledgeBase`). `$:` com chamada virou `$effect.pre` com a chamada em `untrack` (`Users`, `ArenaModelModal`, `ConfigureModelsModal`, `EditGroupModal`).
- `AccessControl`: o `$: onChange(accessControl)` rodava na montagem no Svelte 4, e isso salvava a base de conhecimento sem ação do usuário (o Modal monta o componente ao abrir). Agora só notifica mudanças posteriores à montagem (`$state.snapshot` para acompanhar mudanças internas). O `onChange` das chamadas de montagem fica em `untrack`.
- `Permissions`: o `$:` que preenchia propriedades ausentes lia e escrevia `permissions`, o que no Svelte 5 vira laço. Agora só escreve quando falta alguma propriedade.
- `Connections`: `bind:url` na lista passou a `bind:url={OPENAI_API_BASE_URLS[idx]}` (o Svelte 5 recusa `bind:` no argumento do `{#each}`).
- `Prompts`: `importFiles` começava como `''`, e `bind:files` com texto lança "Failed to convert value to 'FileList'" na renderização. Agora `null` (inclusive ao limpar).
- `ModelEditor` (edição): `bind:value={info.params.system}` com valor `undefined` lança `props_invalid_value` no Svelte 5. O editor passa a normalizar `params.system` e `meta.description` ao carregar o modelo.
- `common/Modal` (achado nesta tarefa, corrigido): (1) o `onDestroy` escrevia `show = false`, e com `bind:show` isso fechava o modal novo quando um `{#key}` recria o componente (editar usuário em Administração > Usuários abria o modal fora do `body`, sem fechar com Escape); agora só limpa. (2) O efeito que move o elemento para o `body` e prende a rolagem passou a `$effect` (depende de `show` e do elemento) e a limpeza ficou em `$effect.pre`.
- Avisos que ficam só em desenvolvimento: `console_log_state` (alguns `console.log` herdados imprimem proxies de `$state`) e `ownership_invalid_binding` em `FileItem`/`FileItemModal` (o modal altera `item` sem o pai declarar `bind:`).

Verificação: `npm run build` sem erros; `npm run test:frontend` 37 passaram; `svelte-check` 3579 erros e 130 avisos (limite 3585); inventário: `admin` e `workspace` com 0 ocorrências; neutralidade OK. Navegador (Playwright em `scripts/dev.ps1`, scripts em `.audit-reports/svelte5/stageC4/`, fora do Git), com os objetos de teste removidos no fim:
- Workspace > Modelos: criar (pelo editor), listar, buscar, editar (nome salvo), excluir pelo menu. Conhecimento: criar, enviar arquivo (listado e gravado no servidor), menu de adicionar conteúdo, excluir pelo menu. Prompts: criar (comando derivado do título), editar, excluir pelo menu.
- Administração > Usuários: lista, modal de chats, modal de edição (abre e fecha com Escape), modal de adicionar usuário, aba Grupos (criar grupo, abrir edição, aba Permissões com os botões renderizados, aba Usuários, excluir). Avaliações: Tabela de classificação. Configurações: as 11 abas renderizam; General: Allowed_Domains alterado, toast de sucesso, valor mantido após recarregar e restaurado ao original (`example.com`).
- Os modelos de base não existem nesta pilha de desenvolvimento (o upstream de OpenAI é um stub), então o teste acrescentou uma opção `stub-model` ao `<select>` de modelo base para poder salvar. Console: sem erros do frontend; restam o `500` de `/openai/models/0` (o stub não responde) em Configurações > Conexões e os avisos de desenvolvimento acima.
- E2E `test_e2e_editor_i18n.py` e `test_e2e_preservation.py`: 128 passaram, 1 pulado, `test_security_headers_and_cors_on_running_stack` fora (só vale no contêiner). Contêiner `rocket-web-app-1` reiniciado depois.


## Etapa C, tarefa 7.5: componentes restantes de src/lib/ e src/routes/ para runes
Mesmo método (`migrate()` de `svelte/compiler` por arquivo, revisão manual). Os 20 arquivos restantes ficam sem sintaxe legada: `AddConnectionModal`, `AddFilesPlaceholder`, `app/AppSidebar`, `ChangelogModal`, `NotificationToast`, `OnBoarding`, `playground/*` (Chat, Chat/Message, Chat/Messages, Completions, Notes), os layouts de `src/routes/` (raiz, `(app)`, `admin`, `home`, `playground`, `workspace`) e as páginas `auth`, `error` e `s/[id]`. O inventário (`npm run inventory:svelte:check`) passa com zero ocorrências em todo o `src/`. `SlideShow.svelte` já estava em runes (7.1, `common/`).

Contratos que mudaram:
| Componente | Antes | Depois |
| --- | --- | --- |
| `OnBoarding` | `on:continue` | `oncontinue()` |
| `NotificationToast` | `dispatch('closeToast')` | prop opcional `onCloseToast()` |
| `AddFilesPlaceholder`, layouts de rota | `<slot>` | snippet `children` (o conteúdo padrão do placeholder fica em `{#if children}...{:else}`) |

Escolhas e armadilhas:
- `$:` com valor virou `$effect.pre` (`s/[id]`: `messages` continua `$state` porque `Messages` o recebe com `bind:`). `$:` com chamada virou `$effect` com a chamada em `untrack` (`AddConnectionModal.init`, `s/[id]` `loadSharedChat`, `playground/Chat` `resizeSystemTextarea`).
- `playground/Chat/Messages` passa a usar `bind:message={messages[idx]}`, porque `Message` edita o conteúdo.
- Os layouts raiz e `(app)` mantêm os tratadores de socket e as regras de segurança da spec de hardening sem mudança.
Verificação: `npm run build` sem erros; `npm run test:frontend` 37 passaram; `svelte-check` 3565 erros e 124 avisos (antes 3579); inventário `--check` com zero ocorrências; neutralidade OK. Navegador (Playwright em `scripts/dev.ps1`, `.audit-reports/svelte5/stageC5/`, fora do Git): falha de login em pt-BR (`/auth#token=invalido` mostra "Não foi possível entrar. Tente novamente."), tela de abertura com a frase em uma única linha, seta Continuar, tela de login escura com logo, seletor de idioma, Web_Credit e sem formulário local, SSO até o chat, página de chat compartilhado `/s/<id>` (título, mensagens e Clonar), Sobre (Web_Credit e versões 0.1.0 e base 0.6.5), Configurações > Conta > Chaves API (mostrar e regenerar, chave nova diferente) e Sair. Rotas `/playground`, `/playground/completions`, `/playground/notes`, `/home`, `/workspace/models` e `/admin/users` carregam sem erro de console. E2E `test_e2e_editor_i18n.py` e `test_e2e_preservation.py`: 128 passaram, 1 pulado, `test_security_headers_and_cors_on_running_stack` fora (só vale no contêiner). Os slides da organização não foram exercitados (a pilha de desenvolvimento não tem Org_Branding); a tela usa o gradiente. O erro de console no Sair (CORS no logout do Keycloak, que a pilha de desenvolvimento serve por um endereço de rede local) vem da configuração da pilha de desenvolvimento, não da migração.
## Etapa C, tarefa 7.6: tipagem do svelte-check (lote 1)

Meta de zero erros segue aberta. Neste lote o `svelte-check` passou de 2283 erros e 67 avisos para 809 erros e 0 avisos (106 arquivos com problemas).

| Passo | Erros depois | Mudança |
|---|---|---|
| Avisos de acessibilidade | 2283 (0 avisos) | 67 botões e links só com ícone ganharam `aria-label` com chaves de i18n existentes (Close, Edit, Delete, Copy, Remove, Confirm, Cancel e outras). Chaves novas, com tradução em pt-BR e chave vazia em en-US: Previous, Next, Scroll to bottom, Chat options, Switch camera. |
| `never[]`, `$state(null)` e `{}` sem tipo | 1695 | Declarações `let x = []`, `$state([])`, `$state(null)` e `{}` ganharam tipo. Tipos compartilhados em `src/lib/types/index.ts` (Message, Chat, Model, FileItem, Knowledge, Prompt, User, Group, Tag, Memory, Folder), todos com assinatura de índice `[key: string]: any`. Onde não há forma clara, `any`. |
| Módulos sem tipos | (incluído acima) | `src/untyped-modules.d.ts` declara `file-saver`, `sortablejs` e `turndown`. As declarações em `app.d.ts` não valiam, porque o arquivo é um módulo. |
| Parâmetros implícitos | 1206 | 514 parâmetros receberam `: any` explícito. 12 componentes que ainda usavam `<script>` passaram a `<script lang="ts">`. |
| Tipos das stores e alvos de eventos | 809 | Assinatura de índice em `Settings`, `AudioSettings`, `Config`, `SessionUser`, `ModelMeta` e `ModelParams`. `e.target.value` e similares viraram `(e.target as any).value` onde o formato é conhecido em tempo de execução. |

Sem mudança de comportamento e sem relaxar o `tsconfig` (`strict` continua ligado). O `any` explícito é dívida de tipagem a apertar nos próximos lotes.

Restante (809): `Property does not exist` 214 (tipos `never`, `{}` e props de objetos de API), `possibly null/undefined` 153 (`$config` 21, elementos `bind:this`, `event.target`), `is of type unknown` 70, atribuição de tipos 82, argumentos 38, variáveis implícitas 37, indexação 31. Arquivos com mais erros: `chat/Chat.svelte` 95, `chat/MessageInput.svelte` 64, `workspace/Models/ModelEditor.svelte` 48, `utils/index.ts` 41, `chat/Messages/ResponseMessage.svelte` 35, `layout/Sidebar.svelte` 34, `workspace/Knowledge/KnowledgeBase.svelte` 30, `chat/Messages.svelte` 23, `layout/Sidebar/RecursiveFolder.svelte` 22, `common/RichTextInput.svelte` 20. Arquivos `.js` (`AutoCompletion.js`) ainda têm parâmetros sem tipo. Verificação: build sem erros, 39 testes de frontend passaram, neutralidade OK.

## Etapa C, tarefa 7.6: tipagem do svelte-check (lote 2, resultado final)
`npm run check` (`svelte-check`): 0 erros e 0 avisos em 1887 arquivos (lote 1: 809 erros; linha de base da migração: 3880 erros e 58 avisos). O `tsconfig` continua com `strict` ligado e não foi relaxado.
| Passo | Erros depois | Mudança |
|---|---|---|
| Estados sem tipo | 703 | `$state()`, `$state(null)`, `$state({})`, `$state([])` e `$state.raw(...)` ganharam parâmetro de tipo (`<any>`, `<any[]>`); `$state({...})` e `$state([...])` com literal também. Mudança só de tipo. |
| Eventos do editor, `| null` e parâmetros | 435 | Callbacks `onkeydown`, `onpaste` e similares do editor rico recebem `(e: any)` (o editor entrega `{ event }`). Cerca de 150 pontos com `X is possibly null/undefined` ganharam `!` (afirmação de não nulo, sem efeito em tempo de execução). Parâmetros e variáveis com `any` implícito ganharam `: any`. |
| Tipos de API e props | 198 | `[key: string]: any` em formulários da API (`ChatActionForm`, `ChatCompletedForm`, `OpenAIConfigForm`, `RAGConfigForm`), em `BaseModel` e `Document` (stores); stores `chats`, `pinnedChats`, `tags`, `appInfo`, `appData` e `MODEL_DOWNLOAD_POOL` como `Writable<any>`; props de Markdown, Messages, Tags, RecursiveFolder, Banner e Loader alargadas; `AutoCompletion.js` virou `AutoCompletion.ts`. |
| Resíduo | 0 | Casts pontuais (`as any`, `as string`, `as HTMLElement`) onde o formato é conhecido em tempo de execução. |
Cinco componentes ainda usavam `<script>` sem TypeScript e passaram a `<script lang="ts">`: `admin/Evaluations`, `admin/Users`, `chat/Messages/Markdown`, `workspace/Knowledge/CreateKnowledgeBase`, `routes/+error`, além de `chat/Overview/Flow` e `routes/watch/+page`.
Correções de nome ou importação que o `svelte-check` apontou como código quebrado (referências a nomes inexistentes):
- `admin/Settings/Connections.svelte`: `onsubmit={preventDefault(submitHandler)}` (função inexistente, resto do modificador `|preventDefault` do Svelte 4) virou um handler que chama `e.preventDefault()` e `submitHandler()`.
- `admin/Settings/General.svelte`: `i18n.t(...)` virou `$i18n.t(...)`.
- `chat/Chat.svelte`: importados `uploadFile` e `WEBUI_API_BASE_URL`; `token` virou `localStorage.token` na mensagem de log do Google Drive.
- `routes/+layout.svelte`: importado `appData` das stores.
- `routes/s/[id]/+page.svelte`: contexto i18n passou a usar `getI18n()`, como os demais componentes (com `getContext` o `$i18n` não era um store).
Props passadas e ignoradas pelo componente de destino (sem efeito antes e agora) foram removidas: `className` em `SensitiveInput` (`AddConnectionModal`), `class` em `Tooltip` (`chat/Overview/Node`), `dir` em `Collapsible` (`MarkdownTokens`), `id` em `Image` (`Collapsible`), `{processing}` e `bind:messages` em `Messages` (`s/[id]`) e `{file}` em `FileItem` (`workspace/Models/Knowledge`). `Tags` (`common/Tags.svelte`) passou a aceitar `bind:tags`.
Comportamento preservado de propósito, mesmo parecendo defeito herdado: `Documents.svelte` (reset do vetor) e `ConfigureModelsModal.svelte` (apagar modelos) testam uma Promise sem `await`, então o toast de sucesso aparece sempre; `onMount(async ...)` com função de limpeza em `admin/Settings/Models`, `workspace/Models`, `CallOverlay` e `routes/+layout` segue sem registrar a limpeza (apenas ajuste de tipo com `as any`). Ficam como dívida do código herdado.
Exceções de tipagem: um único `@ts-expect-error`, em `src/lib/utils/_template_old.ts` (importa `vitest`, que não está instalado; o arquivo é um modelo antigo que nenhuma suíte executa). O `any` explícito segue como dívida de tipagem a apertar depois.
Verificação: `npm run check` 0 erros e 0 avisos; `npm run build` sem erros; `npm run test:frontend` 39 passaram; `python -m pytest tests/unit -q` 807 passaram; `scripts/svelte-inventory.mjs --check` sem Legacy_Syntax; neutralidade OK. Navegador (Playwright em `scripts/dev.ps1`, `.audit-reports/svelte5/stageC6/smoke.py`, fora do Git): login pelo SSO, chat (campo de entrada, digitação, abrir uma conversa existente), Configurações (modal abre e fecha), Administração (Configurações, Usuários, Avaliações) e Workspace (Modelos, Conhecimento, Prompts) carregam sem erro de console. Único aviso: `console_log_state` do Svelte em `/admin/settings` (um `console.log` de objeto `$state`, já existente). Contêiner `rocket-web-app-1` parado durante o teste e reiniciado depois; processos nas portas 17100 e 17101 encerrados.
## Checkpoint da Etapa C (tarefa 8, 2026-12-10)

Portões, depois da correção descrita abaixo:
| Portão | Resultado |
| --- | --- |
| `npm run build` | sem erros |
| `npm run check` (`svelte-check`) | 0 erros e 0 avisos |
| `node scripts/svelte-inventory.mjs --check` | zero Legacy_Syntax |
| `npm run test:frontend` | 39 passaram, 0 falharam |
| `.venv\Scripts\python.exe -m pytest tests/unit tests/property -q` | 959 passaram, 0 falharam (12 min 4 s) |
| `npm ls` | sai com 0 |
| E2E contra `scripts/dev.ps1`: `test_e2e_editor_i18n.py` e `test_e2e_preservation.py` (sem o teste de cabeçalhos) | 128 passaram, 1 pulado |
| Passagem manual com Playwright (rotas, layout, chat, administração, workspace, `.audit-reports/svelte5/stageC5` e `stageC6`) | SSO, chat, configurações, `/admin/*` e `/workspace/*` sem erro de console |

Streaming real, exercitado pela primeira vez: um servidor OpenAI compatível mínimo (`.audit-reports/svelte5/stageC8/stub.py`, porta 17999, SSE com 12 trechos a cada 0,6 s) foi ligado só ao backend de desenvolvimento por uma cópia do `dev.ps1` (`OPENAI_API_BASE_URL(S)` e `ENABLE_PERSISTENT_CONFIG=false` apenas nesse processo; o `.env` não foi tocado). Resultado (`stream.py`, 12 verificações): o botão Parar aparece durante o streaming; o texto cresce em 12 estados sucessivos e termina igual ao texto enviado; o botão Gerar novamente aparece ao final e o regerar faz streaming de novo; Parar no meio do streaming mantém o texto parcial, ele não muda depois e o botão some; o chat é gravado.

Regressões encontradas e corrigidas:
- `RichTextInput.svelte`: o blur do editor durante o desmonte do campo de mensagem disparava `onTransaction` dentro de um efeito de template e lançava `state_unsafe_mutation` (erro não tratado no primeiro envio). Removido `editor = editor` (mesmo objeto, sem efeito no Svelte 5) e a propagação de `value` passou a cair para um microtask, só se o editor ainda existir, quando o Svelte recusa a escrita.
- `Chat.svelte` e `admin/Settings/General.svelte`: `console.log` de estado `$state` gerava o aviso `console_log_state`; agora usa `$state.snapshot`.

Herdado, não corrigido: `window.history.replaceState` em `Chat.svelte` (linha 1770, `/c/<id>` depois do primeiro envio) gera o aviso do SvelteKit no modo de desenvolvimento. O código vem da Base_Version e funciona; a troca por `replaceState` de `$app/navigation` fica fora do escopo desta etapa.

Procedimento: contêiner `rocket-web-app-1` parado, `dev.ps1` (cópia com o stub) e o stub em execução, depois processos nas portas 17100, 17101 e 17999 encerrados e o contêiner reiniciado. Logs em `.audit-reports/svelte5/stageC8/` (fora do Git).

## Etapa D, tarefas 9.1 e 9.2: toolchain e SvelteKit 3 (2026-12-10)
Abordagem: 9.1 e 9.2 num único commit, porque o SvelteKit 3 recusa o `svelte.config.js` (`config_file_unsupported`) e o build não passaria só com a troca de versões.

| Pacote | Antes | Depois |
| --- | --- | --- |
| `@sveltejs/kit` | 2.70.4 | 3.5.2 (corrige CVE-2026-128120) |
| `@sveltejs/adapter-static` | 3.0.11 | 4.0.1 |
| `@sveltejs/vite-plugin-svelte` | 7.3.3 | 7.3.3 (já atendia) |
| `vite` | 8.4.2 | 8.4.2 (Latest_Stable 8.x) |
| `typescript` | 5.9.3 | 6.0.3 (Kit 3 exige `^6 || ^7.1`; a 7.0.2 não atende) |
| `svelte` / `svelte-check` | 5.60.2 / 4.7.9 | sem mudança (Latest_Stable) |
| `tailwindcss`, `@tailwindcss/postcss` | 4.3.5 | sem mudança (Latest_Stable) |
| `vite-plugin-static-copy` | removido | continua fora do projeto |

Peer dependencies (Kit 3.5.2): `vite ^8.0.12`, `svelte ^5.57.1`, `typescript ^6 || ^7.1`, `vite-plugin-svelte ^7`. Node: Kit exige `>=22.17`; `engines.node` passou de `>=22.12.0 <=24.x.x` para `>=22.17.0 <25`; o Dockerfile usa `node:24-alpine`.

Incompatibilidade: `runed@0.35.1` (dependência do `bits-ui@2.24.0`, última versão) declara peer `@sveltejs/kit ^2`, o que fazia o `npm install` falhar com ERESOLVE. Resolvida com `overrides.runed["@sveltejs/kit"] = "$@sveltejs/kit"`. O `runed/kit` não é importado pelo projeto.

Mudanças do guia de migração do SvelteKit 3 aplicadas (feitas à mão, pois `npx sv migrate sveltekit-3` pede entrada interativa):
- `svelte.config.js` apagado. `adapter-static` (`pages`, `assets`, `fallback: 'index.html'`), `preprocess`, `dynamicCompileOptions` (runes só fora de `node_modules`), `onwarn` e `version.pollInterval: 0` foram para `sveltekit({...})` em `vite.config.ts`. O `server` do Vite não mudou.
- `$lib` virou `#lib` em 211 arquivos, com `imports` no `package.json` e extensão em cada import.
- `$app/environment` virou `$app/env`. `$app/stores` (16 arquivos) virou `$app/state`, e `$page` virou `page`.
- `tsconfig.json` estende `$app/tsconfig`, com `include` (`src`, `vite.config.ts`) e `exclude`. Os testes `.mjs` ficam fora do `svelte-check`, como antes.
- TypeScript 6: `generateCompletion` em `AutoCompletion.ts` passou a declarar o parâmetro de texto.
- `tests/frontend/svelte-runes.test.mjs` passou a ler `vite.config.ts`. `advisories.test.mjs` usa `page.url`.

Resultados: `npm run build` ok, `npm run check` 0 erros e 0 avisos, `npm run test:frontend` 39 passaram, `npm ls` limpo, `check-neutrality` ok. `npm audit`: 11 (4 baixas, 7 moderadas), sem altas nem críticas (o Vite e o SvelteKit saíram da lista).

### Tarefa 9.2: conferência com a ferramenta oficial e o guia (2026-12-10)
Ferramenta: `npx sv migrate sveltekit-3 --tasks all --no-git-check --no-install --confirm --files "src/**"` (sv 1.9.0), rodada num `git worktree` descartável sobre o commit da 9.1 (removido depois). Sem `--files`, a tarefa `imports` falha no `scripts/svelte-inventory.mjs` (shebang). Resultado: nenhuma alteração em `src/`, `package.json`, `vite.config.ts` nem `MIGRATION_TASKS.md`. Único resíduo: a tarefa `tsconfig` removia de `compilerOptions` as opções que o `$app/tsconfig` já define (`allowJs`, `checkJs`, `esModuleInterop`, `forceConsistentCasingInFileNames`, `resolveJsonModule`, `skipLibCheck`) e o comentário antigo. Aplicado. `npm run check` continua em 0 erros e 0 avisos.
Checklist do guia de migração do SvelteKit 3:
| Item | Estado |
| --- | --- |
| Dependências atualizadas (Kit, Vite, plugin, TypeScript, Svelte, Node) | Feito (9.1) |
| `svelte.config.js` não suportado, config em `sveltekit({...})` | Feito |
| Opções removidas (`files.lib`, `experimental.*`, `vitePlugin`, `preloadStrategy`, `prerender.origin`) | N/A, o projeto não as usava |
| `csrf.checkOrigin` para `csrf.trustedOrigins` | N/A, SPA estática sem formulários nem remote functions, sem servidor Kit em produção |
| `paths.origin` atrás de proxy reverso (Caddy) | N/A, mesma razão. O FastAPI serve o build estático e o Kit não gera URLs absolutas no servidor |
| Opções alteradas (`version.pollInterval`) | Feito: `pollInterval: 0` |
| `$lib` para `#lib` | Feito (211 arquivos) |
| `$app/environment` para `$app/env` | Feito |
| `$app/stores` para `$app/state` | Feito |
| `$app/forms`, `$app/manifest` | N/A, sem uso |
| `$app/paths`, redirecionamentos externos, shallow routing (`pushState`/`replaceState` do Kit) | N/A, o projeto usa `history.replaceState` do navegador e `goto` |
| Matchers de parâmetros (`src/params`) | N/A, sem `src/params` |
| Service worker (`$service-worker`) | N/A, sem service worker |
| `+error.svelte`, `handleError`, `reroute`, `hooks`, cabeçalhos `Link` | N/A, só `+error.svelte` existe e é compatível. Sem `hooks.*` nem `+server` |
| `$lib`, `$app/environment`, `$app/stores`, `svelte.config` em scripts, docs, Dockerfile, ESLint e Prettier | Conferido com `git grep`: nenhum resto (o `.eslintrc.cjs` fica para a 9.3) |

## Etapa D, tarefa 9.3: ESLint 10 com configuração flat (2026-12-10)

Fontes: documentação oficial do ESLint, do eslint-plugin-svelte e do typescript-eslint.

- Versões: slint 10.16.0, @eslint/js 10.0.1, slint-plugin-svelte 3.24.1, 	ypescript-eslint 8.75.0 (meta pacote, no lugar de @typescript-eslint/parser e plugin), svelte-eslint-parser 1.13.0, slint-config-prettier 10.2, globals 17.15.
- .eslintrc.cjs e .eslintignore foram substituídos por slint.config.js (ignores no lugar do .eslintignore). Também ficam fora do lint .venv/, ackend/, static/, org-branding/, 	ests/fixtures/ e cypress/.
- slint-plugin-cypress foi removido: cypress não é dependência do projeto e os testes de cypress/ são herdados da Base_Version e não rodam. O diretório fica fora do lint.
- Scripts: lint = slint . (via lint:frontend, sem --fix), lint:fix = slint . --fix, lint:types = 
pm run check.
- Resultado: 0 erros e 3170 avisos (linha de base com a configuração antiga: 3684 erros). svelte-check 0/0, build e 	est:frontend (39 testes) passando.

Regras rebaixadas para aviso (o ajuste em massa mudaria muito código já migrado; os avisos continuam visíveis):

| Regra | Avisos | Motivo |
| --- | --- | --- |
| @typescript-eslint/no-explicit-any | ~1213 | Os : any vieram da tipagem da tarefa 7.6, herdada da Base_Version |
| @typescript-eslint/no-unused-vars (ignora prefixo _) | ~693 | Código herdado, sem risco de comportamento |
| @typescript-eslint/no-unsafe-function-type | ~115 | Tipos Function herdados |
| svelte/require-each-key | ~96 | Adicionar chave mexe na identidade dos itens; fica para revisão por componente |
| svelte/no-navigation-without-resolve | ~86 | O app é SPA com adapter-static sem base path |
| svelte/no-useless-mustaches, 
o-unused-svelte-ignore, prefer-svelte-reactivity, prefer-writable-derived | poucos | Estilo; sem efeito no comportamento |
| prefer-const, 
o-useless-assignment, 
o-useless-escape, 
o-empty (catch vazio permitido), 
o-extra-boolean-cast, preserve-caught-error, 
o-unused-expressions (curto-circuito e ternário permitidos) | poucos | Estilo do código herdado |

Desligada só em arquivos específicos: 
o-control-regex em src/lib/utils/index.ts, 
ocketRender.ts, 
ocketSanitize.ts e 	ests/frontend/**, porque os sanitizadores removem caracteres de controle de propósito.

svelte/no-at-html-tags continua como erro. Os 9 usos de {@html} ganharam <!-- eslint-disable-next-line svelte/no-at-html-tags -- motivo -->, todos alimentados por sanitizeHtml, 
enderMarkdownHtml ou KaTeX com 	rust: false, de acordo com 	ests/frontend/html-sinks.test.mjs.

Correções de código (sem mudança de comportamento): config.DEFAULT_MODELS.split sem parênteses com ?. em ConfigureModelsModal.svelte; classe isible fixa no botão de mesclar em MultiResponseMessages.svelte (a condição era 	rue); let pane: any = undefined em KnowledgeBase.svelte; \.role ?? '' no lugar de ! em 
outes/(app)/+layout.svelte; 
o-async-promise-executor suprimido em google-drive-picker.ts com motivo (erros vão para 
eject no 	ry/catch).

## Etapa D, tarefa 9.4: build e servidor (2026-12-10)
- **Estrutura do uild/:** index.html, _app/ (inclui ersion.json), ssets/, static/, udio/, 	hemes/, mais manifest.json, opensearch.xml, 
obots.txt, favicons e logos SVG na raiz, nos mesmos caminhos da linha de base. Tamanhos na seção 10 (o total subiu 7,7%, sobretudo nos mapas de código; o JavaScript caiu 1,7%).
- **Servidor:** imagem 
ocket-web:svelte5-94 construída com docker build (estágio 
ode:24-alpine, 
pm ci && npm run build, sem --legacy-peer-deps). Contêiner temporário em 127.0.0.1:18894 com Postgres pgvector temporário na mesma rede: /health 200 {"status":true}; /, /auth e /c/xyz 200 com o index.html (9118 bytes); /_app/version.json 200 ({"version":"..."}, pollInterval: 0 no cliente); /static/favicon.png 200 image/png; /manifest.json 200 pplication/json; /opensearch.xml 200 pplication/xml; /robots.txt 200; /api/v1/tools 404. Contêineres e rede removidos; 
ocket-web-app-1 não foi tocado.
- **Rede no build:** package.json só tem "build": "vite build", sem prepare, postinstall nem script de pré-build. ite.config.ts e scripts/ não fazem etch nem baixam fontes. A única URL é o proxy do servidor de desenvolvimento (ROCKET_WEB_BACKEND_URL). Fontes e index.html não apontam para URLs externas. Só o 
pm ci precisa do registro npm. Não houve execução com --network none: o 
ode_modules do Windows não serve num contêiner Linux, então a conclusão vem da revisão.
- **Web Workers:** src/lib/workers não existe mais e não há 
ew Worker( nem ?worker em src/ (Kokoro e Pyodide saíram na spec de hardening). Nada a verificar no navegador. A CSP mantém worker-src 'self' blob:, o que a tarefa 11 reavalia.
- **Dockerfile:** sem flags de npm fixadas. Dois avisos do BuildKit (SecretsUsedInArgOrEnv para OPENAI_API_KEY e WEBUI_SECRET_KEY, linha 71) são valores vazios de ambiente e já existiam.

## Checkpoint da Etapa D (tarefa 10, 2026-12-10)

Portões sobre SvelteKit 3.5.2, Vite 8.4.2, TypeScript 6.0.3 e ESLint 10:
| Portão | Resultado |
| --- | --- |
| `npm run build` | sem erros |
| `npm run check` (`svelte-check`) | 0 erros e 0 avisos |
| `npx eslint .` | 0 erros, 3170 avisos (os rebaixados descritos na 9.3) |
| `node scripts/svelte-inventory.mjs --check` | zero Legacy_Syntax |
| `npm run test:frontend` | 39 passaram, 0 falharam |
| `.venv\Scripts\python.exe -m pytest tests/unit tests/property -q` | 959 passaram, 0 falharam (12 min 41 s) |
| `npm ls` | sai com 0 |
| E2E contra `scripts/dev.ps1`: `test_e2e_editor_i18n.py` e `test_e2e_preservation.py` (sem o teste de cabeçalhos) | 128 passaram, 1 pulado |
| Streaming com o stub (`.audit-reports/svelte5/stageC8/stub.py` e `stream.py`, `dev-stub.ps1`) | 12 verificações OK: Parar durante o streaming, texto em 12 estados e igual ao enviado, Gerar novamente, Parar mantém o texto parcial, chat gravado. `FAILED: []` |

Nenhuma regressão encontrada, nenhuma correção de código necessária. O único `console.error` é o aviso já conhecido de `history.replaceState` em `Chat.svelte` (modo de desenvolvimento, herdado).

`npm audit`: 6 achados (4 baixos, 2 moderados), sem altos nem críticos. Para a tarefa 13.3:
| Pacote | Achado | Correção |
| --- | --- | --- |
| `katex` 0.11.0 a 0.18.1 dentro de `mermaid/node_modules` (GHSA-238p-pmpm-9mq7), e `mermaid` que depende dele | contaminação de protótipo que contorna as restrições de confiança | só com `npm audit fix --force`, que instalaria `mermaid@12.4.1` (mudança incompatível) |
| `minimatch` 11.0.6 a 11.0.9 dentro de `i18next-cli` (GHSA-3924-r96c-gp9w), e `i18next-cli` | contornos de chave no cache compartilhado do matcher | só com `--force` (`i18next-cli@1.91.0`, incompatível); ferramenta de desenvolvimento |
| `postcss-selector-parser` <6.1.5 (GHSA-rj75-hqrm-r3gf), e `@tailwindcss/typography` | complexidade quadrática no parser de seletores | só com `--force` (`@tailwindcss/typography@0.5.4`, incompatível); só no build |

Procedimento: `rocket-web-app-1` parado, `dev.ps1` (e depois a cópia com o stub) em execução, processos nas portas 17100, 17101 e 17999 encerrados e o contêiner reiniciado (healthy). `.env` não foi tocado.


## Etapa E, tarefa 11.2: CSP montada no backend (2026-12-10)

Guias consultados: MDN (Content-Security-Policy, `script-src`, hashes) e a documentação do SvelteKit sobre CSP.

**Implementação.** `backend/open_webui/utils/security_headers.py` lê `build/csp-hashes.json` (em `FRONTEND_BUILD_DIR`) uma única vez, na primeira resposta, e acrescenta os hashes ao `script-src` do valor de `CONTENT_SECURITY_POLICY`. Arquivo ausente (desenvolvimento) ou malformado gera um log e nenhuma alteração. Só entradas no formato `'sha256-<base64>'` são aceitas. Sem `script-src` na política, nada é acrescentado.

**CSP padrão (docker-compose.yaml), antes:**

```
default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self' ws: wss:; media-src 'self' data: blob:; worker-src 'self' blob:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'
```

**Depois (valor do compose; o cabeçalho enviado ganha os 3 hashes no `script-src`):**

```
default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self' ws: wss:; media-src 'self' data: blob:; worker-src 'self' blob:; manifest-src 'self'; frame-src 'self' blob:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'
```

Diferenças: saem `'unsafe-inline'` e `'unsafe-eval'` do `script-src`; entram `manifest-src 'self'` e `frame-src 'self' blob:` (o `blob:` é das prévias isoladas em iframe). `connect-src` já existia. Os hashes mudam a cada build e vêm do `build/` da própria imagem.

**`style-src 'unsafe-inline'` permanece.** As transições do Svelte, o Tiptap/ProseMirror, o KaTeX e o Mermaid escrevem estilos inline. Plano de remoção: depende das bibliotecas aceitarem nonce de estilo; reavaliar quando houver suporte.

**Exceções de CSP: nenhuma.** `'unsafe-eval'` e `'wasm-unsafe-eval'` não foram necessários.

**Verificação rápida em navegador (imagem construída, compose, Keycloak de desenvolvimento).** Login pelo SSO, depois `/`, um chat salvo com Mermaid, KaTeX (inline e bloco), código e tabela, `/workspace/models`, `/workspace/knowledge`, `/workspace/prompts`, `/admin/settings`, `/admin/users`, `/admin/evaluations` e o diálogo de configurações: zero eventos `securitypolicyviolation` e zero erros de console. O Mermaid desenhou o diagrama e o KaTeX renderizou. A verificação formal é o teste da tarefa 11.3.

**Achado corrigido.** Em `admin/Settings/General.svelte`, três selos carregados de `img.shields.io` (Discord, X, GitHub) eram bloqueados por `img-src` e iam contra o requisito 7.14 (nada de CDN externo). Viraram links de texto.

Testes: `tests/unit/test_csp_hashes.py` (hashes acrescentados, arquivo ausente, JSON malformado, entradas inválidas descartadas, cabeçalho a partir do ambiente, CSP padrão do compose).

## Etapa E, tarefa 11.3: teste de violações de CSP (2026-12-10)

O teste 	ests/e2e/test_e2e_csp.py roda contra a imagem do compose (
ocket-web-app-1). Um ouvinte de `securitypolicyviolation` (`add_init_script`) grava os eventos em `window.__csp`, e as mensagens de console com "Content Security Policy" ou "Refused to" também são coletadas. Telas: login, chat inicial, chat salvo com Markdown, código, KaTeX, Mermaid e tabela (criado pela API e apagado depois), todas as abas de Configurações e do painel de administração, workspace (modelos, conhecimento, prompts), usuários e avaliações. Resultado: zero eventos e zero mensagens. O teste também confere que o cabeçalho de `/` não tem `'unsafe-eval'` nem `'unsafe-inline'` no `script-src` e contém os hashes do `csp-hashes.json` lido do contêiner, e inclui um controle negativo (`<script>` inline criado na página deve ser bloqueado e reportado). 13 testes passando.

## Org_Branding, tarefa 12.1: logos e SVG (2026-12-10)
O carregador (`backend/open_webui/utils/rocket_branding.py`) lê, na raiz do diretório da organização, `logo-light` e `logo-dark` com extensão `.svg`, `.png` ou `.webp` (nesta ordem de preferência, vale o primeiro arquivo válido). Os logos são processados uma vez na primeira consulta depois do início do contêiner, para um cache com nome por hash do conteúdo. Arquivo inválido é ignorado, com log em inglês (nome e motivo), e os demais continuam valendo. A extensão precisa bater com o conteúdo.

**Limites dos logos (para o guia `docs/org-branding.md`).**

| Item | Limite |
| --- | --- |
| Tamanho de PNG ou WebP | 5 MiB |
| Dimensão de PNG ou WebP | de 32 x 32 até 4096 pixels no maior lado, no máximo 16 milhões de pixels |
| Saída de PNG ou WebP | WebP com transparência, reduzido para caber em 1024 x 512 |
| Tamanho do SVG | 256 KiB |
| Elementos do SVG | até 5000 |
| Dimensões do SVG | `width`, `height` e `viewBox` até 10000, `viewBox` com largura e altura positivas |
| Slides (inalterado) | até 10 arquivos, 25 MiB cada, 60 milhões de pixels, saída em até 1920 x 1200 |

**Política do SVG (`sanitize_svg`).** O XML é lido com `defusedxml`: qualquer DOCTYPE ou entidade rejeita o arquivo (inclusive bomba de entidades e entidade externa). A raiz precisa ser `<svg>` no espaço de nomes SVG. O resultado é reconstruído a partir de uma lista de permitidos, e o que não está nela some: só ficam `svg`, `g`, `defs`, `path`, `rect`, `circle`, `ellipse`, `line`, `polyline`, `polygon`, `text`, `tspan`, `title`, `desc`, `linearGradient`, `radialGradient`, `stop`, `clipPath`, `mask`, `symbol`, `use` e `style`. Ficam de fora `script`, `foreignObject`, `image`, `a`, animações e filtros. Atributos `on*` e qualquer atributo fora da lista são removidos. `href` e `xlink:href` só valem como fragmento do próprio documento (`#id`); um `use` sem referência local é removido. Em `style` e nos atributos de apresentação, `@import`, `expression(`, `javascript:` e qualquer `url()` que não seja `url(#id)` descartam o atributo ou o elemento. Comentários e instruções de processamento não chegam à saída. A função é idempotente.

**Entrega.** `GET /api/v1/rocket/branding` passa a trazer `logos: {light, dark}` (URL relativa da própria origem ou `null`). As rotas `/api/v1/rocket/branding/logos/{name}` só servem nomes do cache (`logo-(light|dark)-<16 hex>.(svg|webp)`). O SVG sai com `Content-Type: image/svg+xml`, `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'`, `X-Content-Type-Options: nosniff` e `Content-Disposition: inline`, e o frontend sempre o mostra por `<img>`. Como as imagens vêm da mesma origem, `img-src 'self'` da CSP final basta e `script-src` não muda (Requisito 13.19). Dependência nova: `defusedxml==0.7.1`.

Testes: `tests/unit/test_rocket_branding_logos.py` (PNG, WebP e SVG válidos e inválidos, extensão diferente do conteúdo, dimensões, arquivos grandes, ataques de SVG com script, `onload`, `foreignObject`, `href` externo, `xlink:href` com `javascript:`, DOCTYPE com bomba de entidade e XXE, `@import`, `use` externo, cabeçalhos da resposta e URLs da mesma origem).

## Org_Branding, tarefa 12.4: manifesto `branding.json` e cores (2026-12-10)
O carregador lê `branding.json` na raiz do diretório da organização uma vez por processo (junto com slides e logos); mudanças valem depois de reiniciar o contêiner, e o log registra isso. Cada campo é validado sozinho: o inválido vira `null` (ou some do mapa `alt`) com um log em inglês com o nome do arquivo e o motivo, e o resto continua valendo. Manifesto ausente, JSON malformado, raiz que não é objeto ou maior que 64 KiB é ignorado inteiro. Campos desconhecidos são ignorados.

**Limites.** `display_name`: texto simples de até 60 caracteres, sem espaços nas pontas, sem caracteres de controle ou de direção de texto, sem `<`, `>` nem entidades HTML. `accent_light` e `accent_dark`: somente `#rrggbb`. `alt`: mapa nome de arquivo para texto de até 200 caracteres (mesmas regras de texto); só valem chaves que sejam arquivos de slide ou de logo existentes. Sem texto, o slide recebe o texto genérico "Imagem institucional".

**Contraste.** A cor de destaque é aceita para um tema somente se a razão de contraste WCAG 2.1 com o texto do tema for de pelo menos 4,5:1. Texto de referência (de `src/rocket-tokens.css`): tema claro `#1A1B1E` (`--color-ink-on-light`), tema escuro `#F5F1E8` (`--color-warm-white`). Ou seja, a cor serve de fundo para o texto do tema. Um teste lê o CSS e confere as constantes do Python. Cor reprovada é ignorada e vale a paleta Rocket.

**Resposta de `GET /api/v1/rocket/branding`:** `{display_name, accent: {light, dark}, logos: {light, dark}, slides: [{url, alt}]}`. `slides` passou de lista de URLs para lista de objetos; `getOrgSlides` (`src/lib/apis/rocket/index.ts`) devolve `{url, alt}` e a tela de login repassa só as URLs ao `SlideShow` (o `alt` será exibido na tarefa 12.7). Funções puras: `parse_manifest`, `contrast_ratio`, `accent_ok`.

Testes: `tests/unit/test_rocket_branding_manifest.py`.

## Org_Branding, tarefa 12.8: amostra neutra e neutralidade (2026-12-10)

- Criada docs/org-branding-sample/ (randing.json, logo-light.svg, logo-dark.svg, slides/slide-1.webp, slides/slide-2.webp, README em pt-BR), com cerca de 15 KB. Acentos #F0C040 (tema claro) e #1A3A6B (tema escuro) passam na regra de contraste.
- scripts/check-neutrality.mjs exporta 	racked_org_branding_violations(paths) e falha (saída 1) quando git ls-files lista arquivo dentro de um diretório org-branding/ em qualquer nível. A amostra fica fora da regra por ter outro nome de diretório.
- .gitignore: /org-branding/ virou org-branding/ (qualquer nível). .env.example mantém só o caminho ./org-branding.
- Testes: 	ests/unit/test_org_branding_untracked.py.

## Org_Branding, tarefa 12.7: identidade da organização no frontend (2026-12-10)

- Carga única de `GET /api/v1/rocket/branding` no layout raiz (`getOrgBranding`, store `orgBranding`). Falha ou diretório ausente: só a identidade Rocket, sem erro no console e sem imagem quebrada. `parseOrgBranding` aceita só caminhos do mesmo domínio (`/x`), cores `#rrggbb` e nome de até 60 caracteres.
- Logo: `OrgLogo.svelte` renderiza as duas variantes e alterna pela classe `dark` (segue o tema e o login escuro forçado). Aparece na tela de login (abaixo do logo Rocket), na barra lateral (`OrgBrandBar`) e na barra superior do chat quando a barra lateral está fechada. Logo Rocket, nome Rocket e crédito Web_Credit permanecem. Título da página continua "Rocket".
- Nome: texto puro, exibido como `Rocket · <nome>`, nunca com `{@html}` (teste de código-fonte em `tests/frontend/org-branding.test.mjs`).
- Slides: `SlideShow` usa `<img>` com o `alt` do backend (texto genérico em pt-BR quando falta). Com `prefers-reduced-motion: reduce` (ou uma só imagem) mostra uma imagem estática, sem temporizador nem transição.
- Contraste do texto de abertura sobre slides: camada preta de 60% sobre toda a tela (mais o gradiente). Pior caso, imagem branca: fundo `#666666`, texto branco, 5,7:1 (mínimo 4,5:1; basta 53,5% de opacidade). Tela de login: camada de 86%, fundo no pior caso `#242424`, mais de 15:1.
- Acento: `--rocket-accent` (token já existente em `rocket-theme.css`, usado por `::selection`) é sobrescrito por tema via `<style id="rocket-org-accent">` com cores validadas; o backend já descarta cores sem contraste.
- Verificação no navegador (Playwright, dev, amostra neutra em cópia temporária): (a) logo da organização, logo Rocket, crédito e slides com alt no login e no chat; (b) sem diretório, só Rocket; (c) `reduced_motion="reduce"`: uma imagem estática; (d) capturas em `.audit-reports/svelte5/orgbranding/`. Console sem erros e sem respostas HTTP >= 400.

## Org_Branding, tarefa 12.11: E2E dos três cenários (2026-12-10)

`tests/e2e/test_e2e_org_branding.py` sobe, para cada cenário, um contêiner isolado da imagem (pgvector próprio, rede própria, porta livre em 127.0.0.1 e Mock_OIDC). A pilha local e o `org-branding/` real não são tocados. Os diretórios de teste são cópias temporárias da amostra neutra `docs/org-branding-sample/`, montadas somente leitura. Imagem usada: `rocket-web:svelte5-orgbranding`, construída do commit `25cdfff` (a imagem `0.1.0-owui0.6.5` local era anterior à tarefa 12.7). Sem imagem com o frontend de Org_Branding, o teste pula com o motivo (ou falha com `ROCKET_WEB_E2E_STRICT=1`).

| Cenário | Requisito | Resultado |
|---|---|---|
| 1. Diretório ausente | 13.26 | Passou. Só a identidade Rocket: gradiente da marca (sem slides), sem `#org-identity`, sem barra da organização, sem `Rocket ·`, sem estilo de acento, nenhuma imagem quebrada, console sem erros nem respostas HTTP >= 400, logo Rocket e Web_Credit visíveis, chat sem logo da organização. |
| 2. Logo, slides e manifesto | 13.27, 13.10 | Passou. Logo da organização (uma variante visível por tema), logo Rocket, Web_Credit, `Rocket · Organização Exemplo`, dois slides com o `alt` do manifesto, logo da organização no chat após o login por SSO. Com `prefers-reduced-motion: reduce`: um único slide estático, sem rotação. |
| 3. Arquivos inválidos misturados com válidos | 13.28 | Passou. Ignorados, com linha de log em inglês e nome do arquivo: slides `bad-content.png` e `truncated.jpg`, logos `logo-dark.svg` (DOCTYPE com entidade) e `logo-dark.png` (PNG corrompido), campos `accent_light` (contraste) e `accent_dark` (formato), `alt` com marcação e `alt` de arquivo desconhecido. `notes.txt` é pulado sem log. O SVG com `<script>` e `onload` é servido já sanitizado. Slides válidos mostrados (o de `alt` inválido com o texto genérico), logo claro como único logo, nenhuma imagem quebrada, console limpo. |

Resultado final: 4 testes passando em 3 min. Contêineres, redes e diretórios temporários removidos ao fim de cada módulo.

## Dependências, tarefa 13.1: função evaluate (2026-12-10)

Em `scripts/dependency_audit.py`, `evaluate(audit_json, exceptions, pip_report=None)` devolve `(código, [(ecossistema:pacote, motivo)])`. Falha com 1 quando há achado high/critical sem exceção e quando há exceção para achado com correção publicada (npm: `fixAvailable` verdadeiro ou objeto; pip: `fix_versions` não vazio). A tabela de `docs/dependency-exceptions.md` ganhou a coluna de controle compensatório. Relatórios em `.audit-reports/` (ignorado pelo Git).

## Dependências, tarefa 13.3: achados restantes do `npm audit` (2026-12-10)

Antes desta tarefa (checkpoint da Etapa D): 6 achados, 4 baixos e 2 moderados, sem altos nem críticos. Os três achados de origem tinham correção publicada, mas só em versões transitivas que os pacotes pais ainda não declaram. O `npm audit fix --force` propunha rebaixar ou trocar pacotes de forma incompatível. A correção foi feita com três `overrides` no `package.json`, cada um restrito à menor faixa necessária:

| Achado | Pacote pai | Override | Resultado |
| --- | --- | --- | --- |
| `katex` 0.16.47 aninhado em `mermaid/node_modules` (GHSA-238p-pmpm-9mq7, corrigido a partir da 0.18.2) | `mermaid` 11.17.2, que declara `katex ^0.16.47` | `"mermaid": { "katex": "$katex" }`: o `mermaid` usa o mesmo `katex` declarado pelo projeto (0.19.1) | Uma única cópia do `katex` (0.19.1, deduplicada). A cópia aninhada e o `commander` que só ela usava saíram do lockfile |
| `minimatch` 11.0.9 em `i18next-cli` 1.97.0 (GHSA-3924-r96c-gp9w, corrigido na 11.0.10) | `i18next-cli` (desenvolvimento, só para `npm run i18n:parse`), que fixa `minimatch` 11.0.9 | `"minimatch": "^11.0.12"` | Todas as cópias em 11.0.12, a mesma versão que o `eslint` e o `typescript-eslint` já usavam |
| `postcss-selector-parser` 6.0.10 (GHSA-rj75-hqrm-r3gf, corrigido na 6.1.5) | `@tailwindcss/typography` 0.5.20 (a mais recente), que fixa a 6.0.10 | `"@tailwindcss/typography": { "postcss-selector-parser": "^6.1.5" }` | 6.1.6, mesma linha 6.x (sem troca de versão maior). O `svelte-eslint-parser` continua com a 7.2.1 |

Por que não atualizar os pais: o `mermaid` 12.x (12.4.1 é a `latest`) é versão maior nova, com mudanças de API e de renderização que ficam fora do escopo desta tarefa; a linha 11.x não tem versão que declare `katex` corrigido. O `i18next-cli` 1.97.0 e o `@tailwindcss/typography` 0.5.20 já são as versões mais recentes. Os `overrides` podem sair quando os pais declararem as versões corrigidas; basta remover a entrada e conferir o `npm audit`.

Para o `katex`, o lockfile guardava a entrada aninhada mesmo depois do override. Ela foi removida do `package-lock.json` (junto com o `commander` que só ela usava) e o `npm install` regenerou a árvore. `npm ls katex` mostra `mermaid@11.17.2 └── katex@0.19.1 deduped`, e `npm ls --all` não acusa pacote inválido nem ausente (só dependências opcionais de outras plataformas).

Resultado:

| Verificação | Resultado |
| --- | --- |
| `npm audit` (completo) | 0 achados |
| `npm audit --omit=dev` | 0 achados |
| `npm ls sharp @huggingface/transformers kokoro-js pyodide --all` | vazio (nenhum dos quatro está na árvore) |
| `scripts/dependency_audit.py` com o `npm audit --json` e o pip-audit da imagem | código de saída 0 |
| pip-audit 2.10.1 (`uvx`), 323 pacotes instalados na imagem reconstruída, sufixo local `+cpu` removido de `torch`, `torchaudio` e `torchvision` para a consulta | 0 achados, nenhum pacote pulado |
| Trivy fs 0.77.0 (`aquasec/trivy:latest`) nos manifestos copiados para um diretório temporário (`package.json`, `package-lock.json`, `pyproject.toml`, `backend/requirements*.txt`) | 0 achados de qualquer severidade em `package-lock.json` e em `backend/requirements.txt` |
| `uv.lock` | não existe mais no repositório (apagado na tarefa 5.3); `git ls-files` não o lista |
| `docs/dependency-exceptions.md` | nenhuma exceção ativa, e a tabela ganhou a coluna de controle compensatório que faltava. O texto da regra de 13.1 tinha caracteres de controle (form feed) no lugar do "f" de `fixAvailable` e `fix_versions`; foi corrigido |

Verificação do build e dos testes: `npm install` sem erro de peer dependency; `npm run build` sem erros (3 hashes de script inline); `npm run check` 0 erros e 0 avisos; `npx eslint .` 0 erros (3172 avisos); `npm run test:frontend` 51 passaram; `.venv\Scripts\python.exe -m pytest tests/unit tests/property -q` 1070 passaram (13 min 8 s); neutralidade OK.

Navegador, porque o `katex` do `mermaid` mudou de 0.16 para 0.19: imagem reconstruída com `docker compose --profile app up -d --build app` (contêiner `rocket-web-app-1` recriado, volumes mantidos, healthy em 20 s). `tests/e2e/test_e2e_csp.py`: 13 passaram, inclusive o chat com Markdown, código, KaTeX, Mermaid e tabela sem violação de CSP. Uma verificação extra fora do Git (`.audit-reports/svelte5/task13.3/test_mermaid_katex_check.py`, captura `mermaid-katex.png`) usa um diagrama com rótulo matemático (`A["$$x^2$$"]-->B`), que é o caminho em que o `mermaid` chama o `katex`: a imagem do diagrama carrega (largura natural maior que zero), o SVG gerado contém a marcação do KaTeX, o KaTeX do Markdown renderiza a fórmula em linha e a de bloco, e não há evento de violação de CSP.

## Checkpoint 14: CSP, Org_Branding e dependências (2026-12-10)

Verificado no commit `45a75f71` (nenhuma correção de código foi necessária).

| Verificação | Resultado |
| --- | --- |
| `npm run build` | passou (3 hashes de script inline em 1 HTML) |
| `npm run check` | 0 erros, 0 avisos |
| `npx eslint .` | 0 erros (3172 avisos, nenhum bloqueante) |
| `node scripts/svelte-inventory.mjs --check` | zero Legacy_Syntax |
| `npm run test:frontend` | 51 passam, 0 falham |
| `pytest tests/unit tests/property -q` | 1070 passam |
| `scripts/dependency_audit.py` | saída 0 (`npm audit`: 0 vulnerabilidades; pip-audit sobre os 323 pacotes instalados na imagem: nenhuma vulnerabilidade conhecida) |
| Neutralidade, procedência, licenças | OK (4656 arquivos varridos; Base_Version 0.6.5) |
| E2E contra o contêiner `rocket-web-app-1` (`http://localhost:17100`, imagem reconstruída do HEAD) | `test_e2e_csp`, `test_e2e_preservation` (incluindo cabeçalhos), `test_e2e_editor_i18n` e `test_e2e_domains`: 146 passam, 1 pulado (sem usuário do realm fora de `OAUTH_ALLOWED_DOMAINS`; coberto por `test_e2e_domains`) |
| E2E isoladas (`ROCKET_WEB_E2E_IMAGE` e `ROCKET_WEB_IMAGE` com a imagem atual) | `test_e2e_keys` e `test_e2e_org_branding`: 9 passam |

Observações:
- A imagem do contêiner era anterior ao HEAD e foi reconstruída com `docker compose --profile app up -d --build app`.
- Os E2E com SSO precisam de `localhost` (não `127.0.0.1`) porque o issuer do Keycloak usa esse nome.
- O `pip-audit` não resolve o `backend/requirements.txt` (dependências sem versão fixa); a auditoria usou as versões instaladas na imagem.

## Verificação final, tarefa 15.1: E2E dos Rocket_Behaviors (2026-12-10)

Arquivo novo: `tests/e2e/test_e2e_rocket_behaviors.py`. Roda num contêiner isolado (pgvector próprio, rede própria, porta livre em 127.0.0.1, Mock_OIDC como provedor e backend OpenAI simulado que transmite uma resposta em Markdown aos poucos). A pilha local não é tocada. O primeiro usuário que entra vira administrador, então a mesma sessão cobre chat, Configurações e administração. Sem Docker, imagem ou Playwright, os testes são pulados com o motivo (Requisito 9.8). Uma checagem que falha reprova o teste e o pytest sai com código diferente de zero, mostrando a checagem (Requisito 9.9).

Ajustes de apoio: `tests/fixtures/mock_openai.py` ganhou `chunk_delay` (pausa entre os pedaços do streaming) e `tests/e2e/helpers_sso.py` ganhou `Stack.extra_env` (variáveis extras do contêiner).

| Rocket_Behavior | Teste | Resultado |
| --- | --- | --- |
| Nome "Rocket" na interface e no título, nunca "Rocket web" (login, chat, todas as abas de Configurações, Sobre, todas as abas da administração) | `test_name_is_rocket_and_never_rocket_web` | passou |
| Marca, paletas `rocket-tokens.css`/`rocket-theme.css`, fontes Fraunces, Hanken Grotesk e JetBrains Mono de arquivos locais (`document.fonts` e requisições a `/assets/fonts/`) | `test_brand_palette_and_local_fonts` | passou |
| Contraste de pelo menos 4,5:1 do texto do chat (parágrafo, item de lista, título) nos modos claro e escuro | `test_body_text_contrast_light_and_dark[light]`, `[dark]` | passou |
| Web_Credit no login e em Sobre, com a versão do Rocket e "Open WebUI v0.6.5" | `test_web_credit_on_login_and_about` | passou |
| Só o botão SSO no login (sem campo, sem cadastro; `/api/v1/auths/signin` e `/signup` recusados) | `test_login_offers_only_the_sso_button` | passou |
| Falha do SSO: mensagem em pt-BR "Não foi possível entrar. Tente novamente." e nenhuma sessão | `test_sso_failure_shows_ptbr_message_without_session` | passou |
| Domínio fora da Allowed_Domains | `tests/e2e/test_e2e_domains.py` | coberto (Checkpoint 14) |
| Campo Allowed_Domains: lê, altera, salva com confirmação e restaura | `test_allowed_domains_field_saves_with_confirmation` | passou |
| Novo valor vale no próximo login sem reiniciar | `tests/e2e/test_e2e_domains.py` | coberto (Checkpoint 14) |
| Chave de API pessoal gerada em Configurações > Conta e aceita por `/api/v1/rocket/key-status` | `test_personal_api_key_is_generated_and_works` | passou |
| Sem popup de changelog no primeiro login e sem requisição ao GitHub (inclusive ao clicar em "Verificar atualizações" em Sobre e ao abrir Administração > Geral) | `test_no_changelog_popup_and_no_github_request` | passou |
| Frase de abertura numa única linha (mesmo topo das três partes), seta Continuar | `test_intro_phrase_single_line_and_continue_arrow` | passou |
| Login escuro com logotipo vertical, seletor de idioma e botão SSO | `test_dark_login_after_continue` | passou |
| Gradiente sem slides; slides uma vez com transição | `tests/e2e/test_e2e_org_branding.py` (cenários 1, 2 e 3) | coberto (tarefa 12.11) |
| Idioma inicial pelo `DEFAULT_LOCALE` (pt-BR), nada gravado no navegador | `test_default_language_is_ptbr_and_not_saved` | passou depois da correção abaixo |
| Troca de idioma no login e em Configurações, gravada no navegador | `test_language_switch_on_login_and_in_settings_is_saved` | passou |
| Fala para texto no campo do chat | `test_speech_to_text_inserts_transcribed_text` | passou (ver limite abaixo) |
| Streaming com Markdown (título, negrito, lista, tabela), bloco de código e cópia para a área de transferência | `test_chat_streams_markdown_with_code_block_and_copy` | passou |
| Console sem erro e sem resposta HTTP >= 400 em chat, Configurações (todas as abas) e administração | `test_no_console_errors_on_chat_settings_and_admin` | passou |
| Nenhuma requisição a host externo em login, chat, Configurações e administração, e em todo o módulo | `test_no_external_requests_across_pages`, `test_zz_no_external_request_in_the_whole_run` | passou |
| Violações de CSP em todas as telas | `tests/e2e/test_e2e_csp.py` | coberto (tarefa 11.3) |
| Editor rico e catálogos de idioma | `tests/e2e/test_e2e_editor_i18n.py` | coberto (tarefa 5.6) |

Correção encontrada pelo teste (Requisito 7.12): numa base de dados nova, o `DEFAULT_LOCALE` do ambiente era ignorado e a interface abria no idioma do navegador. Causa: o `DEFAULT_CONFIG` de `backend/open_webui/config.py` trazia `ui.default_locale = ""`, e o `PersistentConfig` trata o texto vazio como valor gravado. A chave saiu do `DEFAULT_CONFIG`; um valor realmente gravado na tabela `config` continua tendo prioridade. Teste: `tests/unit/test_default_locale_config.py` (falha sem a correção). A pilha local não mostrava o problema porque a base dela já tinha o valor gravado.

Botão "Verificar atualizações" e links do upstream em Administração > Geral: continuam na tela, mas são inertes. A verificação é respondida pelo próprio servidor (`/api/version/updates` devolve `current` igual a `latest`, sem chamar o GitHub) e os links (GitHub, Discord, X, documentação) só abrem se o usuário clicar. O teste confirma que nenhuma requisição sai para esses hosts.

Limites (verificação manual necessária):

- Fala para texto: o teste usa o microfone simulado do Chromium e intercepta `POST /api/v1/audio/transcriptions` para devolver um texto fixo, porque a imagem de teste não tem motor de transcrição configurado (o Whisper local exige o download do modelo, sem rede no teste). Ficam verificados o botão, a permissão do microfone, a gravação, o envio do áudio ao servidor e a inserção do texto no campo. A transcrição real por um motor configurado (Whisper local ou OpenAI) precisa de verificação manual na implantação.
- Contraste: medido nos textos do chat (parágrafo, item de lista e título) sobre o fundo efetivo calculado pelos estilos. O fundo de página do `body` não entra porque o texto do chat fica sobre as superfícies do layout, não sobre o `body`.

Execução (imagem `rocket-web:0.1.0-owui0.6.5` reconstruída do HEAD com a correção; contêiner `rocket-web-app-1` recriado com `docker compose --profile app up -d app`, volumes mantidos):

| Verificação | Resultado |
| --- | --- |
| `test_e2e_rocket_behaviors.py` | 19 passam |
| `test_e2e_csp.py`, `test_e2e_preservation.py` e `test_e2e_rocket_behaviors.py` juntos | 40 passam, 1 pulado (sem usuário do realm fora da Allowed_Domains; coberto por `test_e2e_domains`) |
| `test_e2e_org_branding.py` e `test_e2e_sso_brand_network.py` (usam o `helpers_sso` alterado) | 11 passam |
| `pytest tests/unit tests/property -q` | 1072 passam |
| `npm run test:frontend` | 51 passam |
| Neutralidade | OK |

## Etapa 15.2: imagem e pilha com o Keycloak de desenvolvimento (2026-12-10)

Imagem construída do `main` (`docker compose --profile app build app`) com `COMPOSE_PROFILES=keycloak,app` e volumes mantidos: `rocket-web:0.1.0-owui0.6.5`, ID `sha256:bbe66fbd44e6…`, 6,84 GB. Referências de tamanho ainda no Docker local: `svelte5-94` 6,97 GB (antes da remoção de pacotes) e `svelte5-orgbranding` 6,84 GB. A imagem Svelte 4 da linha de base (`sha256:81e1433a7045…`) não existe mais no Docker local, então não há tamanho anterior para comparar.

| Verificação | Resultado |
| --- | --- |
| `/health` 200 contado de `docker compose up -d` do contêiner `app` | 32,8 s (limite: 120 s) |
| Usuário do processo (`docker exec rocket-web-app-1 id`) | uid 1000 (`app`), não root |
| Porta interna | 8080 (publicada em `127.0.0.1:17100`) |
| Volume de dados | `rocket-web_rocket-web-data` em `/app/backend/data`, mantido |
| Login SSO real (administrador e usuario1) até o chat, com sessão do e-mail do usuário | `test_e2e_preservation.py` passa nas duas contas |
| `test_e2e_preservation`, `test_e2e_editor_i18n`, `test_e2e_csp` | 142 passam, 1 pulado (sem usuário do realm fora da Allowed_Domains; coberto por `test_e2e_domains`) |
| `test_e2e_org_branding`, `test_e2e_rocket_behaviors`, `test_e2e_domains`, `test_e2e_keys` | 32 passam |
| Execução | `ROCKET_E2E_BASE_URL=http://localhost:17100`, `ROCKET_WEB_IMAGE` e `ROCKET_WEB_E2E_IMAGE` com a imagem nova, `ROCKET_WEB_E2E_STRICT=1` |

**Interface de variáveis de ambiente (Requisito 10.7).** Comparação com a tag `svelte4-final` (`25b0587`):
- `docker-compose.yaml`: nenhuma variável adicionada, removida ou renomeada. Só mudou o padrão de `CONTENT_SECURITY_POLICY` (saem `'unsafe-inline'` e `'unsafe-eval'` do `script-src`; entram `manifest-src 'self'` e `frame-src 'self' blob:`), documentado na seção 9. Quem define `CONTENT_SECURITY_POLICY` no `.env` mantém o próprio valor.
- `.env.example`: só um comentário/valor de exemplo da mesma variável mudou; nenhum nome novo ou removido.
- `backend/open_webui/` (todos os `.py`): 326 nomes lidos de `os.environ`/`getenv` na linha de base e 326 agora; adicionados: nenhum; removidos: nenhum. `config.py` mudou 3 linhas (padrão de `DEFAULT_LOCALE` na base nova), sem renomear variável. As remoções de variáveis da hardening vieram antes de `svelte4-final` e estão em `docs/env-verification.md`.

**`scripts/dev.ps1`.** Com `rocket-web-app-1` parado: o Vite 8.4.2 escutou em 127.0.0.1:17100 (processo `node`) e o uvicorn em 17101 (`python`). `/health` respondeu 200 nas duas portas (a 17100 pelo proxy, depois da subida do backend; frio levou 113 s, por causa do bundling inicial do Vite e da carga do backend) e `/auth` respondeu 200 por 17100. `test_e2e_editor_i18n.py` passou na pilha de desenvolvimento (121 testes). O dev.ps1 foi encerrado, os processos das portas morreram e o contêiner voltou `healthy` (`/health` 200).

## Verificação final, tarefa 15.3: portões de qualidade (2026-12-10)

Todos os portões rodaram no `main` (HEAD `3792d6c`) contra a imagem `rocket-web:0.1.0-owui0.6.5` reconstruída dele (contêiner `rocket-web-app-1`, saudável). Relatórios em `.audit-reports/svelte5/after/`. Nenhum portão ficou pior que a linha de base, e nenhuma correção de código foi necessária. A tabela completa está na seção 8.

| Portão | Antes | Depois |
| --- | --- | --- |
| pytest unit + property | 959 | 1072 |
| Frontend (`test:frontend`) | 37 | 51 |
| E2E | 35 + 1 pulado | 184 + 1 pulado |
| `svelte-check` | 3880 erros | 0 erros, 0 avisos |
| ESLint | 3684 erros | 0 erros (3172 avisos de estilo) |
| Semgrep | 0 | 0 |
| Trivy fs | 2 altos, 16 médios, 5 baixos | 0 |
| Trivy imagem (com correção) | 0 | 0 |
| pip-audit | 0 | 0 |
| `npm audit` produção | 0 crít., 2 altas, 12 médias, 3 baixas | 0 |
| ZAP baseline | 0 FAIL, 63 PASS, 5 WARN | 0 FAIL, 63 PASS, 5 WARN |

**ZAP (Requisito 8.5).** `ghcr.io/zaproxy/zaproxy:stable` 2.17.1, passivo, 49 URLs, contra `http://host.docker.internal:17100`. Nenhum FAIL. Os cinco avisos:

| Regra | Instâncias | Antes (16.3) | Situação |
| --- | --- | --- | --- |
| 10055 CSP | 6 (eram 12) | `unsafe-eval` e `unsafe-inline` em `script-src`, `connect-src` ausente, `unsafe-inline` em `style-src` | Os avisos de `script-src` sumiram. Restam `connect-src` não definido (cai em `default-src 'self'`) e `style-src 'unsafe-inline'`, ambos documentados na seção 9 |
| 10049 Storable and Cacheable Content | 4 | 5 | Arquivos com hash no nome, esperado |
| 10109 Modern Web Application | 3 | 3 | Informativo |
| 90004 Cross-Origin-Resource-Policy | 5 | 11 (rótulo COEP) | Cabeçalho não enviado, como antes |
| 10027 Suspicious Comments | 1 | ausente | Novo aviso (WARN, não FAIL): o padrão `\bUSER\b` casou com texto dentro do chunk minificado do realce de código (lista de seletores CSS). Falso positivo, sem dado do servidor |
| 10096 Timestamp Disclosure | 0 | 5 | Sumiu |

**Desempenho do login (Requisito 9.10).** Chromium do Playwright, mediana de 5 cargas frias, duas rodadas. `domContentLoaded` e `load` melhoraram (cerca de 5% e 13%). O tempo até a seta Continuar visível piorou cerca de 140 ms (520 para 660 ms) e o do botão SSO cerca de 150 ms, nas duas rodadas. Uma sondagem com `performance.getEntriesByType('resource')` mostra que o módulo da rota `/auth` (`nodes/27.*.js`) começa a carregar só depois de uns 400 ms, quando o layout raiz termina, e a introdução monta logo depois. A janela entre o `load` e a seta cresceu, mas o `load` da página caiu. Não foi corrigido nesta tarefa: o ganho exigiria pré-carregar a rota de login (`data-sveltekit-preload` ou `modulepreload`) e fica como melhoria opcional. O tempo do `npm run build` caiu de 82 s para 35 s.

**Capturas (Requisito 9.6)**, 1440x900, em `.audit-reports/svelte5/after/` (`login.png`, `chat.png`, `admin.png`). Comparação com `before/`:

- Login: idêntico (fundo escuro com a foto, logotipo, "Faça login em Rocket", botão "Continuar com SSO", seletor de idioma e Web_Credit).
- Chat: idêntico, exceto a ordem sorteada das três sugestões.
- Administração > Geral: a linha de base mostrava as imagens quebradas "Discord", "X (formerly Twitter) Follow" e "Github Repo". Agora aparecem como três links de texto (Discord, X, GitHub), sem imagem externa. O restante da tela é igual.

O Trivy fs varreu só os manifestos copiados (`package.json`, `package-lock.json`, `pyproject.toml`, `backend/requirements*.txt`), como na linha de base.

## 15. Procedência, licença e documentação final (tarefa 15.4, 2026-12-10)

**Licença e crédito (Requisito 1.5).**

- `git diff svelte4-final -- LICENSE NOTICE web/LICENSE`: saída vazia (nenhuma alteração). O repositório não tem pasta `web/`; os avisos de licença do projeto base estão em `LICENSE` e `NOTICE` na raiz.
- O Web_Credit "Powered by Open WebUI" vem do componente `src/lib/components/common/WebCredit.svelte`, usado no login (`src/routes/auth/+page.svelte`) e em Sobre (`src/lib/components/chat/Settings/About.svelte`). Os testes `test_web_credit_on_login_and_about` (`tests/e2e/test_e2e_rocket_behaviors.py`) e `tests/e2e/test_e2e_sso_brand_network.py` conferem o texto no navegador, e os cenários de Org_Branding conferem que ele continua visível com a identidade da organização ativa.

**Procedência (Requisitos 1.1, 1.2 e 1.4).**

- `scripts/provenance-check.py`: OK, Base_Version 0.6.5, nenhuma declaração de versão do Open WebUI maior ou igual a v0.6.6.
- Método: os componentes foram migrados a partir do código da Base_Version deste repositório, com a ferramenta oficial `sv migrate` (`migrate()` de `svelte/compiler`) e revisão manual de cada arquivo, e com as páginas de guia oficiais listadas na seção 3. O Open WebUI v0.6.6 e posteriores, incluindo a migração do upstream para Svelte 5, não foi consultado, copiado nem portado. O `package.json` e o histórico Git mostram só dependências de pacotes publicados, nunca código do upstream.

**Guias oficiais (Requisito 1.3).** Seção 3, por etapa.

**Documentação de build (Requisito 11.5).** `docs/desenvolvimento-local.md` descreve Node 22.17 ou superior (recomendado o Node 24, o mesmo do Dockerfile), `npm ci`, `npm run build`, as verificações (`npm run check`, `npm run lint:frontend`, `npm run test:frontend`, `npm run inventory:svelte:check`), o ambiente Python, a URL base dos E2E em `localhost` e a diferença entre recarga a quente e imagem reconstruída.

## 16. Procedimento de reversão: estado final

A seção 13 continua válida. Estado em 2026-12-10: a tag `svelte4-final` aponta para `25b0587` e existe localmente e em `origin`. O intervalo `svelte4-final..HEAD` contém toda a migração (etapas A a E, Org_Branding, dependências e verificação final) e só commits lineares na `main`, sem merges, então o `git revert --no-commit svelte4-final..HEAD` da seção 13 se aplica. Depois de uma reversão, rode `npm ci`, `npm run build`, as suítes e `node scripts/check-neutrality.mjs`. Antes dela, observe que a reversão também desfaz as correções de segurança desta spec (Vite, SvelteKit e CSP) e que o Svelte 4 volta a ter 2 achados altos no `npm audit` (seção 7).