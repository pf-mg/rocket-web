# IP_Allowlist opcional

Restringe o retorno do SSO (`/oauth/*/callback`) a faixas de IP. É uma adição
própria do Rocket Web; o `oauth.py` da Base_Version não foi alterado.

## Padrão: sem restrição

`ENABLE_IP_ALLOWLIST=false` (padrão). Nenhum IP é bloqueado e o middleware não
interfere em nenhuma rota.

## Ativação

```
ENABLE_IP_ALLOWLIST=true
IP_ALLOWLIST_RANGES=192.0.2.0/24,198.51.100.0/24
```

- `IP_ALLOWLIST_RANGES`: CIDR separados por vírgula (IPv4 e IPv6).
- IP dentro de alguma faixa: a requisição segue normalmente.
- IP fora das faixas: resposta `403` antes de chegar ao `oauth.py`; nenhuma
  sessão é criada.
- Falha fechada: IP ausente/inválido, lista vazia ou faixa inválida com o
  recurso ligado resultam em `403` no callback (um erro é registrado no log).
- Só `/oauth/*/callback` é interceptado; as demais rotas não são afetadas.
- A configuração é lida na inicialização; mudanças exigem reiniciar.

## IP do cliente atrás de proxy reverso

O middleware usa o IP da conexão (`request.client.host`) e não confia em
cabeçalhos `X-Forwarded-For` por conta própria. Atrás de um proxy, inicie o
uvicorn com `--proxy-headers` e `--forwarded-allow-ips=<IP do proxy>`.

## Alternativa: aplicar no proxy reverso

Pode-se deixar `ENABLE_IP_ALLOWLIST=false` e restringir no proxy. Exemplo Caddy:

```
@callback path /oauth/*/callback
@blocked not remote_ip 192.0.2.0/24 198.51.100.0/24
handle @callback {
    respond @blocked 403
    reverse_proxy rocket-web:8080
}
```

Em nginx, use `location ~ ^/oauth/[^/]+/callback$ { allow 192.0.2.0/24; deny all; ... }`.

## Testes

A decisão é feita pelas funções puras `parse_ranges`, `is_ip_allowed` e
`should_block` em `rocket_ip_allowlist.py` (usadas pela tarefa 5.10).
