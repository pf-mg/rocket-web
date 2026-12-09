# Registro da migração para Svelte 5 (Migration_Record)

Este documento registra a migração do Frontend do Rocket Web do Svelte 4, SvelteKit 2 e Vite 5 para Svelte 5, SvelteKit 3 e Vite 8. Ele é atualizado a cada etapa. As seções ainda não executadas estão marcadas como "pendente".

## 1. Proveniência e licença

- A migração é feita só a partir do código da Base_Version (Open WebUI v0.6.5) presente neste repositório e dos guias oficiais listados na seção 3.
- Nenhum código do Open WebUI v0.6.6 ou posterior (inclusive a migração dele para Svelte 5) é consultado, copiado ou portado.
- `web/LICENSE`, o arquivo de avisos (`NOTICE`) e o crédito "Powered by Open WebUI" (Web_Credit) não são alterados por esta migração. Confirmação final: pendente (tarefa 15.4).
- A migração acontece no mesmo repositório, direto na branch `main`.

## 2. Ponto de partida e versões

Estado em 2026-12-08, no commit marcado pela tag `svelte4-final`. "Declarado" vem do `package.json`; "instalado" vem do `package-lock.json`. A coluna "Depois" é preenchida durante a migração.

| Pacote | Declarado | Instalado | Depois |
| --- | --- | --- | --- |
| `svelte` | ^4.2.18 | 4.2.20 | pendente |
| `@sveltejs/kit` | ^2.5.20 | 2.70.4 | pendente |
| `vite` | ^5.4.14 | 5.4.21 | pendente |
| `@sveltejs/vite-plugin-svelte` | ^3.1.1 | 3.1.2 | pendente |
| `@sveltejs/adapter-static` | ^3.0.2 | 3.0.11 | pendente |
| `@sveltejs/adapter-auto` | 3.2.2 | 3.2.2 | pendente (remover se sem uso) |
| `@sveltejs/adapter-node` | ^2.0.0 | 2.1.2 | pendente (remover se sem uso) |
| `typescript` | ^5.5.4 | 5.9.3 | pendente |
| `svelte-check` | ^3.8.5 | 3.8.6 | pendente |
| `eslint` | ^8.56.0 | 8.57.1 | pendente |
| `eslint-plugin-svelte` | ^2.43.0 | 2.46.1 | pendente |
| `tailwindcss` | ^4.0.0 | 4.3.5 | pendente |
| `@tiptap/core`, `@tiptap/pm`, `@tiptap/starter-kit` | ^2.10 / ^2.11.7 | 2.27.3 | pendente (3.x) |
| `i18next` | ^23.10.0 | 23.16.8 | pendente |
| `i18next-browser-languagedetector` | ^7.2.0 | 7.2.2 | pendente |
| `i18next-resources-to-backend` | ^1.2.0 | 1.3.0 | pendente |
| `i18next-cli` | ^1.97.0 | 1.97.0 | pendente |
| `bits-ui` | ^0.19.7 | 0.19.7 | pendente |
| `svelte-sonner` | ^0.3.19 | 0.3.28 | pendente |
| `paneforge` | ^0.0.6 | 0.0.6 | pendente |
| `@xyflow/svelte` | ^0.1.19 | 0.1.39 | pendente |
| `@sveltejs/svelte-virtual-list` | ^3.0.1 | 3.0.1 | pendente (substituir) |
| `svelte-confetti` | ^1.3.2 | 1.4.0 | pendente (remover) |
| `mermaid` | ^11.6.0 | 11.17.2 | pendente |
| `katex` | ^0.19.1 | 0.19.1 | pendente |
| `vite-plugin-static-copy` | não declarado | não instalado | verificar na tarefa 9.1 |

Observações:

- O `package.json` atual não declara `vite-plugin-static-copy`. A spec o trata como dependência a atualizar; a tarefa 9.1 confirma se ele ainda é necessário e registra a decisão aqui.
- Ambiente de build: Node.js v24.16.0 na máquina de desenvolvimento; `engines` exige `>=22.12.0 <=24.x.x`. O SvelteKit 3 exige no mínimo Node 22.17 (a confirmar no guia na tarefa 9.1).

## 3. Guias oficiais consultados por etapa

| Etapa | Guias | Estado |
| --- | --- | --- |
| A: Svelte 5 no SvelteKit 2 | Guia de migração para Svelte 5 (svelte.dev/docs/svelte/v5-migration-guide) | pendente |
| B: bibliotecas | Guias de atualização do Tiptap 3, do i18next e de cada biblioteca Svelte | pendente |
| C: runes | Guia de migração para Svelte 5 e `npx sv migrate svelte-5` | pendente |
| D: SvelteKit 3 e Vite 8 | Guia svelte.dev/docs/kit/migrating-to-sveltekit-3, guia de migração do Vite | pendente |

## 4. Component_Inventory

Os números do design (335 componentes `.svelte`, 267 com `export let`, 90 com `createEventDispatcher`, 142 linhas com `$:`, 48 usos de `<slot>`) foram medidos antes das remoções da spec `rocket-web-hardening` e já não valem. Contagem aproximada após a hardening (2026-12-08): 290 arquivos `.svelte`, 232 com `export let`, 81 com `createEventDispatcher`, 35 com `<slot`. O inventário oficial é gerado pelo `scripts/svelte-inventory.mjs` (tarefa 2) e a tabela entra aqui antes de qualquer componente ser alterado.

Pendente (tarefa 2.1).

## 5. Incompatibilidades e escolhas

Pendente. Cada incompatibilidade de peer dependency, substituição de biblioteca e desvio do plano é registrada aqui com o motivo.

## 6. Avisos de build restantes

Pendente.

## 7. Resultado do `npm audit` (antes e depois)

| Severidade | Antes | Depois |
| --- | --- | --- |
| Crítica | pendente (tarefa 1.2) | pendente |
| Alta | pendente (tarefa 1.2) | pendente |
| Média | pendente (tarefa 1.2) | pendente |
| Baixa | pendente (tarefa 1.2) | pendente |

Achados de motivação: `vite` 5.4.21 (CVE-2026-112942) e `@sveltejs/kit` 2.70.4 (CVE-2026-128120), ambos presos ao Svelte 4.

## 8. Portões de qualidade (antes e depois)

| Portão | Antes | Depois |
| --- | --- | --- |
| `python -m pytest tests/unit tests/property -q` | pendente (tarefa 1.2) | pendente |
| `node --test tests/frontend` | pendente (tarefa 1.2) | pendente |
| `node scripts/check-neutrality.mjs` | pendente | pendente |
| Provenance_Check | pendente | pendente |
| Semgrep | pendente | pendente |
| Trivy (fs e imagem) | pendente | pendente |
| ZAP baseline | pendente | pendente |

## 9. CSP

CSP antes da migração e CSP final, com as diferenças: pendente (tarefa 11.2).

## 10. Tamanho do build e tempo de carga do login

| Medida | Antes | Depois |
| --- | --- | --- |
| Tamanho do Static_Build | pendente (tarefa 1.2) | pendente |
| Tempo de carga da tela de login | pendente (tarefa 1.2) | pendente |

## 11. Rocket_Behaviors verificados no navegador

Resultado de cada item contra a imagem construída: pendente (tarefa 15.1 a 15.3).

## 12. Org_Branding

Limites (tamanhos, número de slides, dimensões) e resultado dos três cenários E2E (diretório ausente, com logo e slides, com arquivo inválido): pendente (tarefas 12.10 e 12.11).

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

| Condição | Evidência | Estado |
| --- | --- | --- |
| Zero achados críticos e altos no `npm audit`, salvo No_Fix_Findings documentados | | aberto |
| Static_Build gerado pelo Toolchain Latest_Stable | | aberto |
| `svelte-check` com zero erros | | aberto |
| Todos os Rocket_Behaviors verificados no navegador (inclusive os três cenários de Org_Branding) | | aberto |
| Test_Suite e todas as varreduras passando | | aberto |
| Provenance_Check passando | | aberto |
