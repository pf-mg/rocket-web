# Pendências

Atualizado em 2026-12-14.

| Item | Situação | Responsável | O que falta |
| --- | --- | --- | --- |
| Provedor OIDC real (tarefa 13 da spec `rocket-web`) | Pendente | TI da instituição | Registrar o Rocket Web como aplicativo no provedor e entregar Client ID, Client Secret e URL do provedor. Até lá vale o Keycloak temporário, que agora roda no servidor do piloto (`local-sso-keycloak.md`). A troca muda só variáveis de ambiente. |
| Keycloak temporário no servidor | Pendente | Dono do repositório | O console de administração fica acessível por HTTP na rede interna. Tirar o Keycloak (contêiner, volume e variáveis `KEYCLOAK_*`) quando o provedor real entrar, ou pôr HTTPS e restringir o acesso ao console enquanto ele existir. |
| Responsável de Segurança do Rocket Web | Pendente | A definir | Nomear a pessoa em `security-advisory-review.md` (seção 7.3). |
| `arena-model` no seletor de modelos | Decidir | Dono do repositório | O modelo de avaliação embutido do Open WebUI aparece para todos os usuários junto dos modelos do Pleiades. Decidir se fica ou se é desligado (`ENABLE_EVALUATION_ARENA_MODELS=false`). |
