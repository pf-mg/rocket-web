# TODO

Updated on 2026-12-14.

| Item | Status | Owner | What is left |
| --- | --- | --- | --- |
| Institutional OIDC provider | Pending | Institution IT | Register Rocket Web as an application and hand over client ID, client secret and provider URL ([sso.md](sso.md)). Until then the temporary Keycloak on the pilot server is used. The switch changes only environment variables. |
| Temporary Keycloak on the server | Pending | Repository owner | The admin console is reachable over HTTP on the internal network. Remove Keycloak (container, volume and `KEYCLOAK_*` variables) when the real provider arrives, or add HTTPS and restrict the console while it exists. |
| Rocket Web security owner | Pending | To be defined | Name the primary and deputy owner of the security process ([security.md](security.md#maintenance-process)). |
| Scans of the current image | Pending | Repository owner | Run Trivy, pip-audit, Semgrep and ZAP on `rocket-web:1.0.0` (Docker Hardened Images base) and record the result in [security.md](security.md#scans). Also run an authenticated active ZAP scan once. |
| `arena-model` in the model selector | Decide | Repository owner | The built-in Open WebUI evaluation model is listed for every user next to the Pleiades models. Keep it or turn it off (`ENABLE_EVALUATION_ARENA_MODELS=false`). |
