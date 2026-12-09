# Guia de identidade visual da organização (Org_Branding)

O Rocket Web mostra a identidade do Rocket por padrão. O administrador de cada organização pode acrescentar uma camada própria (logotipos, nome, cor de destaque e fotos), que fica só no servidor e nunca vai para o repositório. Este guia descreve os arquivos aceitos, os limites, como ativar, como conferir e o que fazer quando algo é ignorado.

Uma pasta de exemplo neutra ("Organização Exemplo") está em `docs/org-branding-sample/`. Copie-a como ponto de partida.

## O que a organização pode fornecer

Tudo é opcional. Cada item ausente ou inválido volta ao padrão do Rocket, sem erro na tela.

```text
org-branding/
├── logo-light.svg | .png | .webp   logotipo para o tema claro
├── logo-dark.svg  | .png | .webp   logotipo para o tema escuro
├── branding.json                   nome, cores de destaque e textos alternativos
└── slides/
    ├── 01-primeira.jpg             fotos da tela de entrada (JPEG, PNG ou WebP)
    └── 02-segunda.webp
```

### Limites por tipo de arquivo

| Tipo | Nomes e formatos | Tamanho máximo | Dimensões |
| --- | --- | --- | --- |
| Logotipo raster | `logo-light` e `logo-dark` com `.png` ou `.webp` | 5 MiB (5242880 bytes) | de 32 a 4096 px em cada lado e até 16 milhões de pixels (16 Mpx). A saída cabe em 1024 × 512, com transparência |
| Logotipo SVG | `logo-light.svg` e `logo-dark.svg` | 256 KiB (262144 bytes) | até 5000 elementos; `width`, `height` e `viewBox` até 10000 |
| Slides (fotos) | `slides/*` em `.jpg`, `.jpeg`, `.png` ou `.webp` | 25 MiB (26214400 bytes) por arquivo | até 60 milhões de pixels (60 Mpx). A saída cabe em 1920 × 1200 |
| Quantidade de slides | | no máximo 10 (os demais são ignorados, na ordem alfabética) | |
| Manifesto | `branding.json` | 64 KiB (65536 bytes) | |
| `display_name` | texto do manifesto | 60 caracteres | |
| `alt` (cada texto) | texto do manifesto | 200 caracteres | |

Para cada tema vale o primeiro arquivo válido na ordem `.svg`, `.png`, `.webp`. O tipo é conferido pelo conteúdo, não pela extensão: um `.png` que não é PNG é recusado. Links simbólicos e arquivos que não são regulares são ignorados.

### Manifesto `branding.json`

```json
{
  "display_name": "Organização Exemplo",
  "accent_light": "#F0C040",
  "accent_dark": "#1A3A6B",
  "alt": {
    "01-primeira.jpg": "Descrição da imagem para leitores de tela"
  }
}
```

- `display_name`: nome somado a "Rocket" (por exemplo, `Rocket · Organização Exemplo`). Sem markup (`<`, `>`, entidades) nem caracteres de controle.
- `accent_light` e `accent_dark`: cor no formato `#rrggbb`, uma por tema. A cor substitui o destaque do Rocket (`--rocket-accent`) naquele tema, onde ela serve de fundo para texto e de marcação de foco. Por isso só é aceita se tiver contraste de pelo menos 4,5:1 (WCAG 2.1) com a cor de texto do tema: `#1A1B1E` no claro e `#F5F1E8` no escuro. Cor abaixo disso é descartada e o destaque do Rocket continua.
- `alt`: objeto que liga o nome de um arquivo (slide ou logotipo) ao texto alternativo. Chaves de arquivos que não existem são ignoradas. Slide sem texto usa "Imagem institucional".
- Cada campo é validado sozinho: um campo inválido volta ao padrão e os outros valem. JSON malformado, grande demais ou que não seja um objeto faz o manifesto inteiro ser ignorado.

### Política de sanitização do SVG

O SVG nunca é servido como veio. Ele é lido com `defusedxml` e reconstruído a partir de uma lista de elementos e atributos permitidos.

- Recusados por inteiro: XML malformado, `DOCTYPE` ou entidades, raiz que não seja `<svg>` no espaço de nomes SVG, mais de 5000 elementos, dimensões acima de 10000, arquivo acima de 256 KiB.
- Removidos em silêncio: `<script>`, `<foreignObject>`, `<image>`, `<a>`, animações, atributos `on*`, comentários, instruções de processamento e qualquer elemento ou atributo fora da lista.
- Referências: `href` só para fragmentos locais (`#id`); `url()` só para fragmentos locais; `@import`, `javascript:`, `expression()` e `behavior` fazem o valor ser descartado.
- O SVG é servido com CSP restritiva, `X-Content-Type-Options: nosniff` e `inline`.

Fotos e logotipos raster são lidos pelo conteúdo, girados pelo EXIF, reencodados em WebP e ficam sem metadados (local, câmera, autor).

## Como preparar os arquivos

1. Exporte os logotipos em SVG simples (sem texto convertido em fonte externa, sem imagens embutidas). Se usar PNG ou WebP, exporte com fundo transparente, com pelo menos 32 px no menor lado e proporção próxima de 2:1.
2. Faça uma versão para o tema claro e outra para o escuro. Se só houver uma, o outro tema usa o logotipo do Rocket.
3. Para os slides, use fotos sem dados pessoais. Nomeie com prefixo numérico (`01-...`, `02-...`), porque a ordem é a alfabética do nome (sem diferenciar maiúsculas).
4. Escolha cores de destaque que passem no contraste de 4,5:1 e confira com uma ferramenta de contraste antes de gravar.
5. Escreva o `branding.json` com UTF-8 e valide o JSON.

## Como ativar

1. Crie a pasta e copie os arquivos. A pasta padrão é `./org-branding` na raiz do projeto. Para começar pela amostra: `Copy-Item -Recurse docs/org-branding-sample org-branding`.
2. No `.env`, aponte para a pasta (use um caminho local seu; o valor abaixo é só um modelo):

   ```text
   ROCKET_ORG_BRANDING_DIR=./org-branding
   ```

3. No Docker Compose a pasta entra no contêiner somente para leitura, em `/app/org-branding` (`${ROCKET_ORG_BRANDING_DIR:-./org-branding}:/app/org-branding:ro`). O Rocket Web nunca escreve nela. O cache processado fica no volume de dados.
4. Reinicie, porque a leitura acontece uma vez por processo:
   - produção ou Compose: `docker compose up -d --force-recreate app`;
   - desenvolvimento: pare e rode de novo `scripts/dev.ps1`.

Sem a variável, ou com a pasta ausente ou vazia, o Rocket funciona só com a própria identidade.

## Como conferir

1. Consulte a API (sem login): `GET /api/v1/rocket/branding`. A resposta traz `display_name`, `accent`, `logos` (`light` e `dark`) e `slides` (cada um com `url` e `alt`). Com a pasta ausente, os campos vêm vazios (`null` e lista vazia).
2. Leia o log do servidor (`docker compose logs app` ou a janela do `scripts/dev.ps1`) e procure linhas com `org-branding:`. A linha `N slide(s) available` mostra quantas fotos valeram.
3. Tire capturas e confira:
   - [ ] login no tema claro e no escuro, com o logotipo da organização ao lado do logotipo Rocket;
   - [ ] fotos atrás do painel de login, passando uma vez, e a tela escura de entrada por cima;
   - [ ] tela de boas-vindas do chat com logotipo e nome somado a "Rocket";
   - [ ] cor de destaque nos dois temas, com texto legível;
   - [ ] texto alternativo das imagens (inspecione o `alt` no navegador);
   - [ ] Sobre, com a atribuição "Powered by Open WebUI" visível.

## Comportamento

| Situação | Resultado |
| --- | --- |
| Pasta ausente, variável vazia ou pasta vazia | Só a identidade Rocket, sem erro nem imagem quebrada |
| Arquivo inválido | O arquivo é ignorado e registrado no log; os válidos continuam |
| Manifesto inválido | Campos inválidos voltam ao padrão; manifesto ilegível é ignorado por inteiro |
| Mudança nos arquivos | Só vale depois de reiniciar |
| Fotos | Passam uma única vez, cerca de 1 s cada, com transição suave (cross-fade); na tela de login a última permanece levemente visível no fundo |
| Movimento reduzido (`prefers-reduced-motion`) | Só uma foto estática, sem troca nem transição |
| Sobreposição escura sobre as fotos | Mantém contraste de 4,5:1 do texto |
| Identidade Rocket | O logotipo, o nome "Rocket" e o Web_Credit continuam sempre visíveis; a organização é somada, nunca substitui |

As fotos são servidas pelo próprio Rocket Web, com nome derivado do conteúdo e cache de um ano no navegador. Só a primeira é baixada ao abrir a página no modo de rotação contínua; no modo de passagem única, as imagens são pequenas e carregadas de uma vez.

## Mensagens de log do carregador

Todas as mensagens são em inglês e usam o prefixo `org-branding:`.

| Mensagem (padrão) | Nível | Significado e o que fazer |
| --- | --- | --- |
| `org-branding: image rejected (<Erro>)` | aviso | A imagem está corrompida, truncada, grande demais em pixels ou em formato não aceito. Reexporte o arquivo |
| `org-branding: ignored slide <arquivo>` | aviso | O slide foi recusado (tipo real fora de JPEG, PNG e WebP, mais de 25 MiB ou mais de 60 Mpx). Use outro arquivo |
| `org-branding: ignored logo <arquivo> (<motivo>)` | aviso | Motivos: `unsupported extension`, `not a regular file`, `file too large`, `unreadable`, `invalid or unsafe SVG`, `content does not match extension`, `dimensions too large`, `not a valid image`, `image rejected (dimensions or corrupt)` |
| `org-branding: <N> slide(s) available (read at start; restart to apply changes)` | info | Quantidade de fotos válidas. Zero significa só o gradiente do Rocket |
| `org-branding: logos unavailable (<Erro>)` | aviso | A pasta não pôde ser lida (permissão ou caminho). Confira o volume e as permissões |
| `org-branding: branding.json ignored (not text)` | aviso | O manifesto não é texto |
| `org-branding: branding.json ignored (larger than 65536 bytes)` | aviso | O manifesto passa de 64 KiB |
| `org-branding: branding.json ignored (malformed JSON)` | aviso | JSON inválido. Valide o arquivo |
| `org-branding: branding.json ignored (top level is not an object)` | aviso | O JSON precisa começar com `{` |
| `org-branding: branding.json ignored (unreadable)` | aviso | Erro de leitura do arquivo |
| `org-branding: branding.json field display_name ignored (invalid text)` | aviso | Vazio, com mais de 60 caracteres, markup ou caracteres de controle |
| `org-branding: branding.json field accent_light ignored (not #rrggbb)` | aviso | Formato de cor errado (vale também para `accent_dark`) |
| `org-branding: branding.json field accent_light ignored (contrast below 4.5:1)` | aviso | Contraste insuficiente com o texto do tema (vale também para `accent_dark`) |
| `org-branding: branding.json field alt ignored (not an object)` | aviso | `alt` precisa ser um objeto |
| `org-branding: branding.json alt entry ignored (unknown file)` | aviso | A chave não corresponde a nenhum slide nem logotipo |
| `org-branding: branding.json alt for <arquivo> ignored (invalid text)` | aviso | Texto vazio, com mais de 200 caracteres, markup ou caracteres de controle |

## Solução de problemas

| Sintoma | Causa provável | Como resolver |
| --- | --- | --- |
| Nada aparece | Variável não definida, pasta errada ou servidor não reiniciado | Confira `ROCKET_ORG_BRANDING_DIR`, o volume `:ro` e reinicie |
| Logotipo ignorado | Mensagem `ignored logo` no log | Veja o motivo na tabela acima e reexporte |
| SVG recusado (`invalid or unsafe SVG`) | `DOCTYPE`, mais de 5000 elementos, mais de 256 KiB ou raiz errada | Simplifique o SVG e exporte como "SVG simples" |
| PNG ou WebP recusado | Lado menor que 32 px, maior que 4096 px, mais de 16 Mpx ou mais de 5 MiB | Ajuste as dimensões e o tamanho |
| Foto não aparece | `ignored slide` no log, mais de 10 fotos ou extensão fora de `.jpg`, `.jpeg`, `.png`, `.webp` | Reduza para 10 fotos e confira o formato |
| Cor de destaque não muda | `contrast below 4.5:1` ou `not #rrggbb` | Escolha uma cor com contraste suficiente |
| Nome não aparece | `display_name ignored` no log | Use texto simples de até 60 caracteres |
| Texto alternativo genérico | A chave de `alt` não é o nome exato do arquivo | Use o nome do arquivo, com a extensão |
| Mudei o arquivo e nada mudou | Leitura única por processo | Reinicie o servidor |

## O que não vai para o Git

A pasta `org-branding/` está no `.gitignore`, em qualquer nível. A verificação de neutralidade (`node scripts/check-neutrality.mjs`) falha se qualquer arquivo versionado estiver em um diretório `org-branding/`, e o teste `tests/unit/test_org_branding_untracked.py` confere o mesmo. A única exceção é a amostra neutra `docs/org-branding-sample/`. Não coloque fotos, logotipos ou nomes da organização em nenhum outro lugar do projeto, nem nos registros de modificações.
