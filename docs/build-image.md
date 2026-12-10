# Build local da imagem

`scripts/build-image.sh` constrói a Rocket_Web_Image na máquina do mantenedor. Não há push para registry; a Stack usa a Local_Image_Tag no campo `image` do serviço Open_WebUI.

## Passos

1. `provenance-check.py`, `license-check.py` e `neutrality-scan.sh`. Se um falhar, o build aborta.
2. Tag `rocket-web:<versão>`, calculada por `scripts/image_tag.py` (`compute_tag`). A versão vem de `ROCKET_WEB_VERSION` ou do arquivo `VERSION`.
3. `docker build` local, com `ROCKET_WEB_VERSION` e `BASE_VERSION` como únicos `--build-arg` (nenhum segredo).
4. Varredura de vulnerabilidades da imagem.
5. Tag, digest e resultado da varredura impressos no fim do build.

## Imagens base

Só imagens oficiais:

| Imagem | Origem | Uso |
| --- | --- | --- |
| `node:24-alpine` | Docker Official Image | build do frontend (não vai para a imagem final) |
| `dhi.io/python:3.14-dev` | Docker Hardened Images (Docker, gratuita) | instalação das dependências Python e do pandoc |
| `dhi.io/python:3.14` | Docker Hardened Images | imagem final: sem shell, sem gerenciador de pacotes, sem compiladores e sem o programa ffmpeg (o áudio usa PyAV) |
| `postgres:19-trixie` | Docker Official Image | base de `rocket-web-postgres` (`deploy/postgres/Dockerfile`), com o pgvector do repositório oficial do PostgreSQL, rodando como `postgres` |
| `caddy:2.11.9` | Docker Official Image | proxy |

Antes do primeiro build, entre no registro da DHI com o seu Docker ID (conta gratuita): `docker login dhi.io`.

## Levar a imagem para o servidor

O servidor não precisa de login na DHI nem de compilar nada. Exporte e carregue as imagens:

```bash
docker save rocket-web:1.0.0 rocket-web-postgres:1.0.0 | gzip -1 > imagens.tar.gz
# copie para o servidor e, lá:
gunzip -c imagens.tar.gz | docker load
docker compose up -d --no-build
```

## Digest

Sem push, a imagem não tem `RepoDigest`. O registro usa o ID da imagem local (`docker image inspect --format '{{.Id}}'`), que é o sha256 da configuração da imagem.

## Varredura de vulnerabilidades da imagem (requisito 9.12)

Ferramenta: `trivy image --severity HIGH,CRITICAL --scanners vuln`, quando instalada. O relatório vai para `.audit-reports/image-scan-<versão>.txt` (fora do Git). O resultado é impresso no fim do build: "sem vulnerabilidades HIGH/CRITICAL", "achados HIGH/CRITICAL" ou "não executada". Achados HIGH/CRITICAL não abortam o build; devem ser tratados pelo Security_Maintenance_Process ou registrados em `dependency-exceptions.md`. `SKIP_IMAGE_SCAN=1` pula a etapa e registra "não executada".

## Neutrality_Scan no build

`scripts/check-neutrality.mjs` varre o repositório inteiro, mas a imagem só contém ``. O build decide pelos achados cujo caminho começa com `` (`NEUTRALITY_SCOPE`). Achados fora de `` são contados e avisados, sem aprovar nem esconder nada. O relatório completo fica em `.audit-reports/neutrality-scan.txt`.

Dentro de ``, arquivos importados do upstream geram achados genéricos (e-mails de exemplo, IPs privados em documentação e testes). Tratamento:

- Achados genéricos de arquivo do upstream: entrada exata (caminho + regra) em `scripts/neutrality-allowlist.json`, com `comment` explicando por que é inofensivo. Nenhum curinga existe nesse formato. Arquivos próprios do Rocket (`rocket_admin.py`, `docs/`, `scripts/`) nunca entram no allowlist.
- Achados de termo (`rule=term`): o allowlist nunca os remove. Cada um precisa de correção no arquivo, ou de revisão do termo na lista do mantenedor se for falso positivo.
- Sem lista de termos, só os padrões genéricos rodam e o scanner avisa resultado parcial.
