# Contrato de validação de chave de API (Key_Contract)

Este documento define como o Pleiades valida a chave de API pessoal (API_Key_Personal) de um usuário no Rocket_Web e identifica o usuário pelo e-mail, para aplicar cotas por pessoa. Todos os valores de host e URL abaixo são placeholders.

## 1. Endpoint de validação

| Item | Valor |
|---|---|
| Método | `GET` |
| Caminho | `/api/v1/rocket/key-status` |
| Cabeçalho obrigatório | `Authorization: Bearer <chave>` |
| Corpo da requisição | nenhum |
| Origem | adição própria do Rocket_Web (`web/backend/open_webui/routers/rocket_key.py`), registrada no `CHANGELOG.rocket.md` |

A rota aceita somente a chave no cabeçalho `Authorization`. Ela não lê cookies, não aceita sessão de navegador e não define cookie de sessão na resposta.

Exemplo (placeholders):

```bash
curl -sS -H "Authorization: Bearer <chave>" \
  http://<host-interno-rocket-web>:8080/api/v1/rocket/key-status
```

### Resposta de sucesso

HTTP `200`, corpo JSON:

```json
{
  "id": "<id-do-usuario>",
  "name": "<nome>",
  "email": "usuario@example.com",
  "role": "user"
}
```

- `email` é o identificador que o Pleiades usa para a cota.
- `role` é `user` ou `admin`.

### Respostas de erro

HTTP `401`, sem dados de usuário. O corpo traz apenas uma mensagem genérica (`{"detail": "invalid key"}`) e não distingue o motivo. O Pleiades deve tratar qualquer `401` como chave inválida.

A resposta é `401` quando:

- o cabeçalho `Authorization` está ausente ou não usa o esquema `Bearer`;
- a chave não começa com `sk-`;
- a chave nunca foi emitida, foi apagada ou foi substituída;
- o usuário dono da chave foi removido ou está com papel `pending` (inativo);
- `ENABLE_API_KEY` está desligado no Rocket_Web.

Falhas de rede ou respostas `5xx` não significam chave inválida. O Pleiades decide a política para esse caso (recomendado: negar, sem gravar a falha no cache).

## 2. Formato da chave

A chave tem o prefixo `sk-` seguido de um identificador hexadecimal aleatório de 32 caracteres (UUID sem hífens), por exemplo `sk-<32-caracteres-hex>`. Para quem consome a chave (Pleiades e Rocket_Desktop), ela é uma **string opaca**: não analise nem derive informação do conteúdo, e não dependa do tamanho. Só o Rocket_Web interpreta a chave, pela consulta ao banco.

## 3. Revogação e rotação

- Cada usuário tem **uma chave por vez** (coluna única `api_key`). Gerar uma nova chave **substitui** a anterior, sem histórico.
- O usuário apaga ou regenera a chave em Configurações > Conta > Chaves de API no Rocket_Web.
- A partir desse momento o endpoint rejeita a chave antiga com `401`, pois a consulta é feita diretamente no banco a cada chamada. Não há atraso do lado do Rocket_Web.

### Cache de validação no Pleiades

Se o Pleiades guardar o resultado de validações em cache, a chave revogada continua aceita até o cache expirar.

**Pergunta em aberto:** o tempo máximo de vida desse cache ainda não foi decidido. O valor deve ser definido na spec do Pleiades (Requirement 12) e registrado aqui. Até lá, o contrato exige apenas que o cache tenha um tempo máximo finito e documentado, e que um `401` nunca seja guardado como sucesso. Valor atual: `<a definir, em segundos>`.

## 4. Usuário removido ou desativado

- **Removido:** na Base_Version a exclusão do usuário apaga a linha, e a chave vai junto. A consulta não encontra dono e o endpoint responde `401`.
- **Desativado (`pending`):** o endpoint responde `401`, mesmo que a chave ainda exista.

Em ambos os casos a chave do usuário deixa de ser aceita, sujeita ao tempo de cache do Pleiades da seção 3.

## 5. Rede

O Pleiades chama o Rocket_Web pela rede interna da Stack (por exemplo `http://<host-interno-rocket-web>:8080`). O endpoint não deve ser exposto à internet pública além do que o acesso do navegador e do Rocket_Desktop já exige. Se houver proxy reverso público, não publique `/api/v1/rocket/key-status` nele quando o Pleiades usar a rede interna.

## 6. Restrição de endpoints para chaves de API

Quando `ENABLE_API_KEY_ENDPOINT_RESTRICTIONS=True`, a Base_Version só aceita chaves `sk-` nos caminhos listados em `API_KEY_ALLOWED_ENDPOINTS` (lista separada por vírgula). Inclua a rota de validação:

```env
ENABLE_API_KEY=True
ENABLE_API_KEY_ENDPOINT_RESTRICTIONS=True
API_KEY_ALLOWED_ENDPOINTS=/api/v1/rocket/key-status,<outros-caminhos-necessarios>
```

Observação: a rota própria faz a validação da chave por conta própria e não passa pela checagem de `get_current_user`. Mesmo assim, mantenha-a na lista para que a configuração documentada fique coerente com o uso real e com eventuais mudanças futuras.

## 7. O que o Pleiades não deve usar

- `GET /api/v1/users/user/status` **não existe** na Base_Version (v0.6.5). Verificado nas rotas de `routers/users.py`: existem `/user/settings` e `/user/info`, mas nenhuma rota `status`. Por isso o Rocket_Web fornece `GET /api/v1/rocket/key-status` como adição própria (Requisito 7.4).
- O Pleiades **não deve** usar `GET /api/v1/auths/`. Esse endpoint é feito para sessão de navegador, define um novo cookie de sessão JWT a cada chamada e não é um contrato de validação de chave. Use somente `/api/v1/rocket/key-status`.

## 8. Passos do usuário: gerar a chave e colar no Rocket_Desktop

1. Entre no Rocket (`https://<url-publica-rocket-web>`) com a sua conta institucional (SSO).
2. Abra o menu do seu perfil e vá em **Configurações > Conta**.
3. Na seção **Chaves de API**, gere a chave. Se a seção não aparecer, a funcionalidade está desligada (`ENABLE_API_KEY`) ou o seu usuário não tem permissão; fale com o administrador.
4. Copie a chave exibida (começa com `sk-`). Guarde-a como uma senha: quem tem a chave usa a sua cota.
5. Abra o Rocket_Desktop, vá às configurações de conexão com o provedor de inferência gerenciada e cole a chave no campo de chave de API. Salve.
6. Pronto. O Rocket_Desktop envia a chave como `Authorization: Bearer <chave>` e o Pleiades a valida neste contrato.

Regras para o usuário:

- Você tem **uma chave por vez**. Gerar uma nova chave **substitui** a anterior, que para de funcionar. Atualize a chave no Rocket_Desktop depois de gerar outra.
- Para revogar, apague a chave na mesma tela. Se suspeitar de vazamento, gere uma nova.
- Nunca compartilhe a chave nem a publique em repositórios ou mensagens.

Este documento descreve apenas a chave que o Rocket_Desktop recebe; a implementação do Rocket_Desktop está fora do escopo desta spec.
