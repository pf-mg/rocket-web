# Exceções do Dependency_Audit

Vulnerabilidades `high`/`critical` só deixam de bloquear o `scripts/dependency-audit.sh`
se o pacote estiver listado na tabela abaixo. Cada exceção exige justificativa, responsável
e prazo de revisão. Use `pip:<pacote>` ou `npm:<pacote>` para limitar ao ecossistema; sem
prefixo, vale para ambos. Nota: o `pip audit` não informa severidade, então todo achado de
pip é tratado como `high`.

| Pacote | Advisory | Justificativa | Responsável | Prazo de revisão |
| --- | --- | --- | --- | --- |
