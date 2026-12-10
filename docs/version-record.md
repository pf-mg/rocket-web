# Version_Record

Relaciona as versões da Rocket_Web_Image, da Base_Version e do Pleiades/LiteLLM
testadas em conjunto, com o resultado das varreduras. As linhas da tabela de
imagens são acrescentadas por `scripts/build-image.sh`.

| Data (UTC) | Tag local | Digest (ID da imagem) | Base_Version | Pleiades/LiteLLM | Dependency_Audit | Varredura da imagem |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-08 | `rocket-web:0.1.0-owui0.6.5` | `sha256:81e1433a704559ba995ac5928e9ba40f94eaf08856be48a7096598316efcb5f8` | 0.6.5 | não testado nesta linha | pip-audit 2.10.1: 0 nos 323 pacotes instalados na imagem. npm audit: 0 críticas, 2 altas (Vite, SvelteKit) | Trivy 0.77.0 (`--ignore-unfixed`, CRITICAL/HIGH/MEDIUM): 0 |
| 2026-12-10 | `rocket-web:1.0.0` | `sha256:e595562f5c9c52d4b4a20acf7aaed62cbf117dabb33cc6d9c8bae4763994b767` | 0.6.5 | não testado nesta linha | não executado nesta linha | Trivy 0.77.0 (base Wolfi, HIGH/CRITICAL, sem `--ignore-unfixed`): 0 |
