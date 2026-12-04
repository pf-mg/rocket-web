# Varredura de segurança

Última execução: 2026-12-04, na imagem `rocket-web:0.1.0-owui0.6.5` e no código da branch `main`. Os relatórios completos ficam em `.audit-reports/`, fora do Git.

## Como rodar

| Tipo | Ferramenta | Comando |
| --- | --- | --- |
| Dependências (Python e npm) | Trivy 0.58.1 | `docker run --rm -v "$PWD:/src:ro" -v "$PWD/.audit-reports:/out" aquasec/trivy:0.58.1 fs --scanners vuln --format json --output /out/trivy-fs.json /src` |
| Imagem (sistema e bibliotecas, segredos) | Trivy 0.58.1 | `trivy image --scanners vuln,secret rocket-web:<tag>` (mesmo contêiner, com o socket do Docker) |
| SAST | Semgrep 1.95.0, regras `p/python`, `p/javascript`, `p/secrets` | `semgrep scan --config p/python --config p/javascript --config p/secrets backend src scripts` |
| DAST | OWASP ZAP baseline (passivo, sem login) | `zap-baseline.py -t http://host.docker.internal:<ROCKET_WEB_PORT>` |
| Dependências (bloqueio de build) | `scripts/dependency-audit.sh` | pip-audit e npm audit com exceções em `dependency-exceptions.md` |

## Resultado

Antes e depois da atualização de dependências de 2026-12-04 (críticas / altas):

| Tipo | Antes | Depois | Situação |
| --- | --- | --- | --- |
| Dependências Python (`backend/requirements.txt`) | 17 / 128 | 2 / 2 | Restam só as do chromadb 1.5.9, sem versão corrigida publicada. O Rocket usa o chromadb embutido (`PersistentClient`), sem servidor HTTP do Chroma exposto. Alternativa: trocar o banco vetorial (`VECTOR_DB`, por exemplo pgvector). |
| Dependências npm (`package-lock.json`) | 5 / 87 | 0 / 5 | Vite 5 e SvelteKit 2: a correção exige Vite 6+ e Kit 3, que pedem a migração do frontend para Svelte 5. O build é estático (`adapter-static`), então as falhas do servidor de desenvolvimento e do SSR não vão para produção. `sharp` (indireto), `@huggingface/transformers` e `kokoro-js`: sem correção publicada. |
| Pacotes do sistema da imagem | 20 / 746 (bookworm) | 10 / 489 (trixie) | Cerca de 400 das altas vêm do ffmpeg e das bibliotecas libav, sem correção no Debian. O ffmpeg é usado pelos recursos de áudio (voz para texto). Compiladores (`build-essential`, `gcc`, `python3-dev`) removidos da imagem final. |
| Pacotes de linguagem na imagem | 17 / 155 | 2 / 9 | chromadb (acima), advisories do próprio Open WebUI 0.6.5 (tratados em `security-advisory-review.md` e `own-fixes.md`) e um setuptools 70.3.0 que não é um pacote instalado: é a linha `setuptools==70.3.0` em `pip/_vendor/vendor.txt`, que registra o trecho `pkg_resources` embutido no pip. As CVEs apontadas estão em partes do setuptools que o pip não embute (`package_index`, build), então não se aplicam; a correção virá numa versão futura do pip. |
| Segredos na imagem | 0 | 0 | |
| SAST | 9 erros, 1 aviso | 0 | `pipelines.py`: endereço vem da lista de conexões do administrador; índice validado, `pipeline_id` codificado, timeout e correção do path traversal no upload (GHSA-j3fw-wc48-29g3). `chats.py`: SQL estático com parâmetro vinculado, sem interpolação (falso positivo, anotado). MD5 trocado por SHA-256. |
| DAST | 0 falhas | 0 falhas | Cabeçalhos de segurança ligados. Avisos restantes: CSP com `unsafe-inline` e `unsafe-eval` (exigidos pelo frontend), conteúdo armazenável em cache, ausência de Cross-Origin-Embedder-Policy. |

O ZAP baseline é passivo e não faz login. Uma varredura ativa autenticada ainda não foi feita.

## Versões principais após a atualização

FastAPI 0.165.1, Starlette 1.10.0, uvicorn 0.55.0, authlib 1.9.11, PyJWT 2.15.1, aiohttp 3.14.5, requests 2.34.2, passlib 1.9.6 com bcrypt 5.1.0, NumPy 2.4.6, pandas 3.1.2, chromadb 1.5.9, langchain 1.5.2 (com `langchain-classic` e `langchain-text-splitters`), pillow 13.0.0, pypdf 7.2.0, nltk 3.10.4, unstructured 0.27.39, sentence-transformers 6.3.0, OpenTelemetry 1.45.3. Imagem base `python:3.11-slim-trixie`. Removidos: `python-jose` (sem uso), `cypress` e `vitest` (sem testes no projeto).

## Próximos passos

1. Migrar o frontend para Svelte 5, o que libera Vite e SvelteKit atuais.
2. Decidir se os recursos de áudio são necessários; sem eles, o ffmpeg sai da imagem.
3. Avaliar trocar o chromadb por pgvector.
5. Rodar o ZAP em modo ativo com sessão autenticada no ambiente local.
6. Planejar a ida para Python 3.12 ou 3.13 (o 3.11 perde suporte de algumas bibliotecas em 2027).

Ver também `security-advisory-review.md` (advisories do Open WebUI) e `own-fixes.md`.
