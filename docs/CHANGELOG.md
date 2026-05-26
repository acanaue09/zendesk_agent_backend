## 0.6.2 - 2026-05-26
- Mapeado `client_type=REVENUE` da Skymail para classificação operacional `revenda`.
- Script de consulta passa a imprimir nome, status e tipo bruto do cliente sem expor credenciais.

## 0.6.1 - 2026-05-26
- Corrigida integração Skymail para usar fluxo oficial JWT: `/auth/login` e `/client/{clientId}`.
- Ajustada geração local de token HS256 com secret base64 conforme documentação Skymail.

## 0.6.0 - 2026-05-26
- Adicionada integração Skymail para consultar cliente por ID sem imprimir credenciais.
- Adicionado script `check_skymail_customer.py` para identificar tipo `revenda`, `basic`, `top account` ou `corporate`.

## 0.5.2 - 2026-05-25
- Refinado filtro de produto para aceitar variações `SkyMail ...<n>GB`, como `SkyMail 25GB` e `SkyMail Premium 50GB`.

## 0.5.1 - 2026-05-25
- Adicionado filtro para listar/monitorar apenas chamados cujo corpo contenha `Skymail ...GB`.
- Adicionados testes para validar o filtro antes da impressão do chamado.

## 0.5.0 - 2026-05-25
- Alterado `list_activation_contacts.py` para monitorar continuamente novos chamados open da fila "Ativação".
- Adicionadas opções `--once`, `--interval` e `--include-existing` para controlar execução pontual ou monitoramento.
- Adicionado teste unitário para garantir que o monitor imprime apenas chamados novos após a carga inicial.

## 0.4.2 - 2026-05-25
- Ajustado `settings.py` para carregar `.env` pela raiz do projeto, independente do diretório onde o script é executado.

## 0.4.1 - 2026-05-25
- Ajustado `list_activation_contacts.py` para funcionar ao executar diretamente por caminho com `python src/app/scripts/list_activation_contacts.py`.

## 0.4.0 - 2026-05-25
- Adicionado script `list_activation_contacts.py` para listar chamados abertos da fila "Ativação" e imprimir Nome/Email do contato principal/técnico.
- Incluída mensagem por chamado quando o bloco de contato não é encontrado.
- Adicionados testes unitários para extração e impressão do relatório.

## 0.3.0 - 2026-05-25
- Adicionado helper `get_auth_header()` no cliente Zendesk com `Authorization: Basic base64(email/token:token)` e `Content-Type: application/json`.
- Adicionado `test_connection()` assíncrono com `httpx.AsyncClient` para validar `/api/v2/users/me.json`.
- Alterado transporte padrão do `ZendeskClient` para `httpx`.

## 0.2.1 - 2026-05-25
- Corrigida autenticação do `ZendeskClient` para enviar header `Authorization: Basic base64(email/token:token)`.
- Atualizado teste unitário para validar o header Basic explícito sem expor credenciais reais.

## 0.2.0 - 2026-05-22
- Criada automação para listar chamados abertos da fila "Ativação".
- Adicionado cálculo de tempo em status aberto e identificação do contato da abertura do chamado.

## 0.1.0 - 2026-05-22
- Adicionada integração Zendesk para buscar tickets abertos da fila "Ativação" via API de search.
- Incluídos testes unitários cobrindo query, paginação e validação de credenciais sem expor segredos.
