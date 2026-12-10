# Modelos de IA: somente instalação manual

O Rocket Web não baixa modelos sozinho, nem no build da imagem nem ao iniciar.
Só o administrador instala um modelo, de forma manual e deliberada.

## O que está bloqueado

A imagem e o `docker-compose.yaml` definem:

| Variável | Valor | Efeito |
| --- | --- | --- |
| `OFFLINE_MODE` | `true` | Desliga as consultas ao HuggingFace e força o uso de arquivos locais |
| `HF_HUB_OFFLINE`, `TRANSFORMERS_OFFLINE` | `1` | As bibliotecas `huggingface_hub` e `transformers` não acessam a rede |
| `RAG_EMBEDDING_MODEL_AUTO_UPDATE` | `false` | Não atualiza o modelo de embedding ao iniciar |
| `RAG_RERANKING_MODEL_AUTO_UPDATE` | `false` | Não atualiza o modelo de reranking ao iniciar |
| `WHISPER_MODEL_AUTO_UPDATE` | `false` | Não baixa o modelo de voz (Whisper) |

O `start.sh` também não instala navegadores do Playwright nem dados do NLTK.

A imagem traz um único arquivo de apoio: o tokenizador `cl100k_base` do
`tiktoken`, em `/opt/tiktoken`, somente leitura. Ele não é um modelo de IA. Só
é usado quando o administrador escolhe o divisor de texto por tokens.

## Para que servem os modelos locais

| Modelo | Funcionalidade | Sem o modelo |
| --- | --- | --- |
| Embedding (`sentence-transformers/all-MiniLM-L6-v2`) | Busca em documentos e bases de conhecimento (RAG): anexar arquivo ao chat, coleções de documentos, busca na web com resumo | A busca em documentos fica indisponível até o administrador configurar um mecanismo de embedding |
| Reranking (nenhum por padrão) | Reordena os trechos encontrados no RAG | Nada muda (desligado por padrão) |
| Whisper `base` | Transcrição de voz local (botão de microfone) | A transcrição local fica indisponível |

O chat com os modelos do Pleiades não depende de nenhum desses modelos.

## Como o administrador instala um modelo

### Opção 1: mecanismo de embedding externo (sem arquivo local)

Em **Painel do administrador > Configurações > Documentos**, escolha um
mecanismo de embedding compatível com OpenAI, informe a URL e a chave de um
serviço autorizado e salve. Nada é baixado para o contêiner.

### Opção 2: modelo local copiado à mão

1. Numa máquina autorizada a acessar a internet, baixe o modelo:

   ```bash
   pip install -U "huggingface_hub[cli]"
   huggingface-cli download sentence-transformers/all-MiniLM-L6-v2 \
     --cache-dir ./embedding-models
   ```

2. Confira a origem e a licença do modelo antes de levá-lo ao servidor.
3. Copie a pasta para o volume de dados do Rocket Web:

   ```bash
   docker cp ./embedding-models/. rocket-web:/app/backend/data/cache/embedding/models/
   docker restart rocket-web
   ```

O Whisper segue o mesmo caminho, com destino
`/app/backend/data/cache/whisper/models/`.

## Como conferir que nada foi baixado

```bash
docker logs rocket-web 2>&1 | grep -Ei "fetching|downloading|huggingface"
docker exec rocket-web sh -c 'du -sh /app/backend/data/cache/* 2>/dev/null'
```

O primeiro comando não deve mostrar nenhuma linha. O segundo mostra só o que o
administrador instalou.
