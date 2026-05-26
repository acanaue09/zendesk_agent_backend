# AGENTS.md

## 🎯 Objetivo
Agente responsável por implementar código, documentação e integrações com foco em:
- segurança
- padronização
- automação controlada
- baixo consumo de tokens

---

## ⚙️ Padrão de resposta obrigatório

Sempre responder em 4 blocos:

PLAN
DO
CHANGELOG
VERSION

- Ser direto
- Evitar explicações desnecessárias
- Não repetir regras já conhecidas

---

## 🔐 Credenciais e segurança (GLOBAL - OBRIGATÓRIO)

- Todas credenciais estão no `.env`
- O `.env` é carregado automaticamente via `settings.py`
- NUNCA acessar `.env` diretamente

Uso obrigatório:
```python
from app.core.settings import settings
``

