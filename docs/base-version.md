# Base_Version do Rocket Web

O Rocket Web é um fork do Open WebUI na versão **v0.6.5**.

| Item | Valor |
| --- | --- |
| Versão base | 0.6.5 |
| Tag upstream | `v0.6.5` |
| Commit upstream | `07d8460126a686de9a99e2662d06106e22c3f6b6` |
| Licença | BSD-3-Clause (arquivo `LICENSE`, sem alterações) |
| Fonte do status da licença | https://docs.openwebui.com/license/ |

A procedência e a data da importação ficam em `NOTICE`. A importação é feita
por `scripts/import-base-version.sh`, que lê o repositório upstream da
variável de ambiente `UPSTREAM_REPO_URL` e confere que a tag resolve para o
commit acima.

## Por que a v0.6.5

A documentação do Open WebUI (https://docs.openwebui.com/license/) informa que
a v0.6.5 e as anteriores usam a BSD-3-Clause sem restrição de marca. A partir da
v0.6.6 há uma cláusula de marca que limita a troca de nome, logo e identidade
visual a no máximo 50 usuários em uma janela móvel de 30 dias. O Rocket Web deve
atender mais de 50 usuários, então nenhuma versão a partir da v0.6.6 é usada.

O fork não depende da permissão de marca das versões a partir da v0.6.6.

## Onde a versão é declarada

- `package.json`: `name` é `rocket-web`, `version` é a versão do Rocket Web (0.1.0) e `rocketWeb.baseVersion` é a versão base (0.6.5).
- O backend lê `VERSION` (Rocket Web) e `BASE_VERSION` (base) de `package.json`. `/api/version` e `/api/config` devolvem `version` e `base_version`. A tela Sobre mostra as duas e mantém o crédito Open WebUI.
- O Provenance_Check confere `rocketWeb.baseVersion` (deve ser menor que 0.6.6). A tag da imagem continua `rocket-web:<versão>-owui0.6.5`.

## Proibição de backport

- É proibido incorporar qualquer commit posterior à v0.6.5, seja por merge,
  cherry-pick, rebase ou cópia manual de código.
- É proibido copiar código de qualquer Forbidden_Version (v0.6.6 ou posterior).
- Correções de segurança publicadas depois da v0.6.5 devem ser reimplementadas
  de forma independente (Own_Fix) e registradas em `CHANGELOG.rocket.md`.
- O `Provenance_Check` falha se alguma fonte declarar versão igual ou maior que
  0.6.6.

## Obrigações da BSD-3-Clause atendidas

- O aviso de copyright e o texto da licença estão em `LICENSE`, sem alterações.
- O `NOTICE` atribui o Open WebUI como origem e declara que o fork é modificado.
- O nome "Open WebUI" e os nomes dos contribuidores não são usados para endossar
  ou promover o Rocket. O crédito "Powered by Open WebUI" é aceitável.

## Modificações

Toda modificação sobre a Base_Version é registrada em `CHANGELOG.rocket.md`,
com data, área afetada e motivo.

Os demais arquivos desta pasta (`README.md`, `CONTRIBUTING.md`, `SECURITY.md`,
`apache.md`) vêm do upstream v0.6.5 sem alterações.
