# Amostra neutra de Org_Branding

Esta pasta é um exemplo fictício ("Organização Exemplo") do que o Rocket Web aceita como identidade de uma organização. As imagens são formas geométricas geradas por programa e não representam nenhuma organização real. É a única pasta de Org_Branding permitida no Git.

## Conteúdo

- `branding.json`: nome de exibição, cores de destaque (com contraste mínimo de 4,5:1) e textos alternativos dos slides.
- `logo-light.svg` e `logo-dark.svg`: logotipos para o tema claro e o escuro.
- `slides/`: duas imagens 1600x900 para a tela de boas-vindas.

## Como usar

1. Copie esta pasta para `org-branding/` na raiz do repositório (ou para outro caminho local):
   `Copy-Item -Recurse docs/org-branding-sample org-branding`
2. Troque as imagens, o logotipo e os textos pelos da sua organização.
3. Aponte `ROCKET_ORG_BRANDING_DIR` para a pasta (padrão `./org-branding`) e reinicie o servidor.

A pasta `org-branding/` está no `.gitignore`. Nunca versione arquivos reais da organização. Os formatos, limites e o manifesto estão em `docs/org-branding.md`.
