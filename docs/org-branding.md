# Identidade visual da organização

O Rocket Web mostra a identidade do Rocket por padrão. O administrador de cada organização pode acrescentar uma camada própria, que fica só no servidor e nunca vai para o repositório.

## Apresentação de fotos

1. Crie a pasta definida em `ROCKET_ORG_BRANDING_DIR` (padrão `./org-branding`, na raiz do projeto) e, dentro dela, a pasta `slides/`.
2. Coloque as fotos em `slides/`. Aceita JPEG, PNG e WebP, até 10 arquivos de até 25 MB cada. A ordem é a alfabética do nome do arquivo (use `01-...`, `02-...`).
3. Reinicie o Rocket Web: `docker compose up -d --force-recreate rocket-web`.

As fotos aparecem atrás do painel de login e na tela de boas-vindas. Sem fotos, vale o gradiente do Rocket.

## Tratamento automático

Na primeira requisição depois de reiniciar, cada foto é:

- validada pelo conteúdo (não pela extensão); arquivos inválidos são ignorados e registrados no log;
- girada conforme o EXIF e sem metadados (local, câmera, autor);
- reduzida para caber em 1920 × 1200 e convertida para WebP com qualidade 78 (em geral 150 a 400 KB);
- servida pelo próprio Rocket Web com nome derivado do conteúdo e cache de um ano no navegador.

Só a primeira foto é carregada ao abrir a página; a seguinte é baixada enquanto a atual está na tela. Quem configurou o sistema com movimento reduzido vê só a primeira foto, sem troca.

## O que não vai para o Git

A pasta está no `.gitignore` e um teste do repositório falha se algum arquivo dela for versionado. Não coloque fotos, logotipos ou nomes da organização em nenhum outro lugar do projeto.
