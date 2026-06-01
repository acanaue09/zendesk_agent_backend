## 2026-06-01 - Teste controlado por ticket de ativação
- Adicionar `--ticket-id` ao monitor para validar um chamado específico sem alterar a busca contínua por novos chamados da fila Ativação.
- O processamento específico reaproveita o mesmo fluxo do monitor: extrai e-mail do contato, aplica a macro e bloqueia atualização quando não há e-mail.

## 2026-06-01 - Macro interna no monitor de ativação
- Reutilizar o e-mail já extraído do bloco de contato técnico para preencher o usuário do painel na macro `26911854494612`.
- Usar o endpoint Zendesk de aplicação de macro ao ticket para obter o payload resultante e só então atualizar o ticket via API.
- Forçar o comentário como interno (`public=false`) e não atualizar o ticket quando o e-mail de contato não for encontrado.

## 2026-05-26 - Assunto Zendesk sem prefixo T
- Aceitar também assuntos iniciados diretamente pelo ID do cliente, como `23026 - [SKYMAIL] ...`.
- Extrair campos do contato técnico por rótulos (`Nome`, `Email`, `Telefone`) para tolerar linhas em branco no corpo do chamado.

## 2026-05-26 - Monitoramento por status new
- O monitor de tipo Skymail deve usar `status:new` na fila Ativação, pois a triagem começa antes do chamado ficar `open`.
- O bloco `Contato técnico` ou `Contato principal/técnico` deve ser extraído do corpo do chamado e impresso junto ao cliente.

## 2026-05-26 - Monitor de tipo Skymail por assunto Zendesk
- Extrair o ID do cliente do assunto com o padrão `T - <id> - <nome>`, como `T - 29612 - Forte de Vaz`.
- Monitorar apenas novos chamados após a carga inicial por padrão, evitando reprocessar a fila já aberta.
- Imprimir somente dados operacionais: chamado, assunto, ID do cliente, tipo classificado e indicador `basic`.
