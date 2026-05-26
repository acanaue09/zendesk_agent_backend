## 2026-05-26 - Monitor de tipo Skymail por assunto Zendesk
- Extrair o ID do cliente do assunto com o padrão `T - <id> - <nome>`, como `T - 29612 - Forte de Vaz`.
- Monitorar apenas novos chamados após a carga inicial por padrão, evitando reprocessar a fila já aberta.
- Imprimir somente dados operacionais: chamado, assunto, ID do cliente, tipo classificado e indicador `basic`.
