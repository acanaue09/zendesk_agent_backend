## 0.8.1 - 2026-06-01
- Adicionada opção `--ticket-id` no monitor de ativação para processar um chamado específico, como `558279`, sem alterar o monitor padrão.
- Adicionados testes para validar busca do ticket específico, uso do e-mail capturado e bloqueio da atualização quando o e-mail não existe.

## 0.8.0 - 2026-06-01
- Estendido monitor de ativação Skymail para aplicar a macro Zendesk `26911854494612` em chamados processados com e-mail de contato válido.
- Adicionado ajuste do comentário da macro para nota interna e substituição de `Usuário: xxxxxxxxxx` pelo e-mail capturado do contato técnico.
- Adicionados testes para extração do e-mail, montagem do payload da macro e bloqueio de atualização quando não há e-mail válido.

## 0.7.2 - 2026-05-26
- Corrigida extração de ID do cliente para aceitar assunto iniciado por número, como `23026 - [SKYMAIL] ...`.
- Corrigida extração do contato técnico quando Nome, Email e Telefone vêm separados por linhas em branco.

## 0.7.1 - 2026-05-26
- Alterado monitor Skymail para acompanhar chamados `new` da fila Ativação em vez de `open`.
- Adicionada impressão do `Contato técnico` extraído do corpo do chamado.

## 0.7.0 - 2026-05-26
- Adicionado monitor da fila Ativação para extrair ID do cliente pelo assunto e consultar o tipo na Skymail.
- Adicionados testes para extração do ID, classificação `basic` e monitoramento apenas de chamados novos.
