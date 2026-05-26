## 2026-05-26 - Mapeamento de tipo Skymail
- Interpretar `client_type=REVENUE` como `revenda`, pois é o valor bruto retornado pela API para cliente revendedor.
- Exibir apenas campos operacionais não secretos no CLI: ID, nome, status, tipo bruto e tipo classificado.

## 2026-05-26 - Endpoint oficial da API Skymail
- Usar `https://api.skymail.net.br/v1/client/{clientId}` para consulta por ID, conforme documentação pública Apiary.
- Gerar o Bearer JWT com payload `jti` retornado por `/auth/login` e assinatura HS256 usando a chave privada base64 do painel.

## 2026-05-26 - Consulta segura de cliente Skymail
- Carregar variáveis Skymail apenas via `settings.py`, mantendo a regra de não acessar `.env` diretamente.
- O script de consulta imprime somente status, ID e tipo identificado, evitando payloads e credenciais em logs.
- Tentar endpoints comuns do painel/API Skymail até a documentação oficial do endpoint estar disponível.

## 2026-05-25 - Variações de produto SkyMail
- Considerar elegíveis chamados cujo texto contenha `SkyMail` seguido de qualquer descrição e uma quantidade em `GB`.
- Exemplos aceitos: `SkyMail 25GB`, `SkyMail Premium 50GB` e variações com espaço antes de `GB`.

## 2026-05-25 - Filtro Skymail GB
- Antes de imprimir ou monitorar um chamado, verificar se o texto do ticket/comentários contém `Skymail ...GB`.
- Chamados abertos da fila "Ativação" sem essa informação são ignorados pelo relatório.

## 2026-05-25 - Monitoramento de novos chamados Ativação
- O script de contatos passa a monitorar continuamente a fila "Ativação" por padrão, usando polling configurável.
- A carga inicial marca chamados já abertos como conhecidos para evitar reprocessamento; novos chamados são impressos em blocos separados.
- Manter `--once` para execução pontual e `--include-existing` para imprimir a fila atual ao iniciar.

## 2026-05-25 - Caminho absoluto para .env
- Resolver o caminho do `.env` a partir de `settings.py`, evitando falha de configuração quando scripts são executados fora da raiz do projeto.
- Continuar usando `settings.py` como único ponto de acesso a credenciais.

## 2026-05-25 - Execução direta de scripts
- Permitir que `list_activation_contacts.py` seja executado diretamente por caminho, adicionando a raiz do projeto ao `sys.path` somente nesse modo.
- Manter compatibilidade com execução por módulo (`python -m src.app.scripts.list_activation_contacts`).

## 2026-05-25 - Relatório de contatos da fila Ativação
- Criar script CLI dedicado para buscar tickets abertos da fila "Ativação" e imprimir um bloco por chamado.
- Extrair apenas o bloco `Contato principal/técnico`, `Nome` e `Email`; quando ausente, informar claramente que o contato não foi encontrado no chamado.
- Reutilizar `ZendeskClient` e `settings.py` para manter credenciais centralizadas e fora de logs.

## 2026-05-25 - Cliente Zendesk com httpx
- Usar `httpx` como transporte padrão do `ZendeskClient` e manter `test_connection()` assíncrono para validação simples do endpoint `/api/v2/users/me.json`.
- Centralizar o header Basic em `get_auth_header()` para chamadas baseadas em `settings.py`, preservando a regra de não imprimir tokens.
- Ignorar variáveis extras no `settings.py` para permitir `.env` compartilhado com outras integrações sem quebrar a configuração Zendesk.

## 2026-05-25 - Autenticação Basic Zendesk explícita
- Montar o header `Authorization` no `ZendeskClient` com `Basic base64(email/token:token)` para alinhar com o formato esperado pela API Zendesk.
- Manter credenciais carregadas exclusivamente via `settings.py` e não registrar valores sensíveis.

## 2026-05-22 - Automação de chamados abertos
- Usar auditorias do ticket para identificar a última transição para `open`; se não existir auditoria, usar `updated_at` ou `created_at` como fallback.
- Usar o primeiro comentário do ticket para identificar o contato da abertura e buscar o nome do autor pela API de usuários.
- Exibir relatório em texto para permitir execução via CLI sem expor credenciais.

## 2026-05-22 - Integração Zendesk
- Usar `requests` com autenticação Basic `email/token` + API token carregado por `settings.py`.
- Buscar tickets pela API `/api/v2/search.json` com query `type:ticket status:open group:"Ativação"` para manter o filtro no Zendesk.
- Não registrar nem imprimir credenciais; erros de configuração usam mensagem genérica.
