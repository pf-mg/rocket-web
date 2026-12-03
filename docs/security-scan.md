# Varredura de segurança

Última execução: 2026-12-03, na imagem `rocket-web:0.1.0-owui0.6.5` e no código da branch `main`. Os relatórios completos ficam em `.audit-reports/`, fora do Git.

## Como rodar

| Tipo | Ferramenta | Comando |
| --- | --- | --- |
| Dependências (Python e npm) | Trivy 0.58.1 | `docker run --rm -v "$PWD:/src:ro" -v "$PWD/.audit-reports:/out" aquasec/trivy:0.58.1 fs --scanners vuln --format json --output /out/trivy-fs.json /src` |
| Imagem (sistema e bibliotecas, segredos) | Trivy 0.58.1 | `trivy image --scanners vuln,secret rocket-web:<tag>` (mesmo contêiner, com o socket do Docker) |
| SAST | Semgrep 1.95.0, regras `p/python`, `p/javascript`, `p/secrets` | `semgrep scan --config p/python --config p/javascript --config p/secrets backend src scripts` |
| DAST | OWASP ZAP baseline (passivo, sem login) | `zap-baseline.py -t http://host.docker.internal:<ROCKET_WEB_PORT>` |
| Dependências (bloqueio de build) | `scripts/dependency-audit.sh` | pip-audit e npm audit com exceções em `dependency-exceptions.md` |

## Resultado

| Tipo | Críticas | Altas | Situação |
| --- | --- | --- | --- |
| Dependências Python (`backend/requirements.txt`) | 17 | 128 | Abertas. Versões de abril de 2025 (por exemplo authlib 1.4.1, PyJWT 2.10.1, pillow 11.1.0, aiohttp 3.11.11, nltk 3.9.1). Há versão corrigida para quase todas. |
| Dependências npm (`package-lock.json`) | 5 | 87 | Abertas (por exemplo jspdf, protobufjs, tar, cross-spawn). |
| Pacotes do sistema da imagem (Debian bookworm) | 20 | 746 | Abertas. A maioria sem correção publicada no bookworm (kernel headers, ffmpeg, krb5). Saída: trocar a imagem base. |
| Segredos na imagem | 0 | 0 | Nenhum segredo encontrado. |
| SAST | 9 erros, 1 aviso | | `routers/pipelines.py`: 7 requisições a URLs de pipelines, que só o administrador configura. `models/chats.py`: 2 usos de `text()` do SQLAlchemy a revisar. 1 uso de MD5. |
| DAST | 0 falhas | | Cabeçalhos de segurança corrigidos (CSP, X-Frame-Options, X-Content-Type-Options, Permissions-Policy, Referrer-Policy). Restam avisos: CSP com `unsafe-inline` e `unsafe-eval` (exigidos pelo frontend), conteúdo armazenável em cache, ausência de Cross-Origin-Embedder-Policy. |

O ZAP baseline é passivo e não faz login. Uma varredura ativa autenticada ainda não foi feita.

## Próximos passos

1. Atualizar as dependências Python e npm para as versões corrigidas, com build e testes a cada grupo.
2. Trocar a imagem base para uma versão com correções (Debian trixie) e repetir a varredura da imagem.
3. Revisar os achados de SAST em `pipelines.py` e `chats.py`.
4. Rodar o ZAP em modo ativo com sessão autenticada no ambiente local.

Ver também `security-advisory-review.md` (advisories do Open WebUI) e `own-fixes.md`.
