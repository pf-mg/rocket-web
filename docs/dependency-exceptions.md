# Exceções do Dependency_Audit

Vulnerabilidades `high`/`critical` só deixam de bloquear o `scripts/dependency-audit.sh`
se o pacote estiver listado na tabela abaixo. Só entram aqui achados sem correção publicada
(No_Fix_Findings). Cada exceção exige o achado, a justificativa, o controle compensatório,
o responsável e o prazo de revisão. Use `pip:<pacote>` ou `npm:<pacote>` para limitar ao
ecossistema; sem prefixo, vale para ambos. Nota: o `pip audit` não informa severidade, então
todo achado de pip é tratado como `high`.

Não pode existir exceção para achado que já tem correção publicada (`fixAvailable` no npm,
`fix_versions` no pip): o script sai com código 1 e lista o pacote. Relatórios em
`.audit-reports/` (ignorado pelo Git).

## Situação em 2026-12-10 (tarefa 13.3 da migração para Svelte 5)

Não há nenhuma exceção ativa. O `npm audit` (completo e `--omit=dev`) e o `pip-audit` do
`backend/requirements.txt` não acusam nenhum achado, de nenhuma severidade, e não existe
No_Fix_Finding a registrar. Os achados que restavam tinham correção publicada e foram
resolvidos com `overrides` no `package.json` (ver `docs/svelte5-migration.md`, tarefa 13.3).

| Pacote | Advisory | Justificativa | Controle compensatório | Responsável | Prazo de revisão |
| --- | --- | --- | --- | --- | --- |
