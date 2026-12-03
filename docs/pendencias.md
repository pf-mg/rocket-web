# Pendências

| Item | Situação | Responsável | O que falta |
| --- | --- | --- | --- |
| Provedor OIDC real (tarefa 13 da spec) | Pendente | Responsável de TI da instituição | Registrar o Rocket Web como aplicativo no provedor e entregar Client ID, Client Secret e URL do provedor. Enquanto isso, o SSO é testado com o Keycloak local (`local-sso-keycloak.md`). |
| Responsável de Segurança do Rocket Web | Pendente | A definir | Nomear a pessoa em `security-advisory-review.md`. |
| Controles compensatórios de segurança | Pendente | Responsável de Segurança | Aplicar e verificar os itens de `own-fixes.md` (prazo alto: 2026-12-17). |
| Achados do Neutrality_Scan em `build-image.sh` | Pendente | Dono do repositório | Decidir os achados genéricos do upstream (allowlist exata) e corrigir os de termo institucional. O build aborta até lá. |