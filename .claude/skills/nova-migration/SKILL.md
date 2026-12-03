---
name: nova-migration
description: Passo a passo para criar ou revisar uma migration Alembic do Analicci (backend/alembic/versions) junto com a mudança em backend/app/db/models.py — head correta, nome e docstring no padrão, downgrade simétrico, NOT NULL em tabela com dados, revisão do SQL offline e ajuste das consultas dos relatórios afetadas. Use sempre que for criar, alterar, renomear ou remover tabela, coluna, constraint ou índice, ou ao revisar uma migration gerada por autogenerate.
---

# Nova migration

As convenções completas de modelagem e de migration estão no agent `.claude/agents/database.md` (seções "Convenções de modelagem", "Convenções de migration" e "Consultas dos relatórios"). Esta skill é a sequência de trabalho.

Por que tanto cuidado: o serviço `migrations` roda `alembic upgrade head` automaticamente antes da API subir em produção. Uma migration com duas heads, downgrade quebrado ou `NOT NULL` sem default derruba o deploy; uma coluna renomeada sem ajustar o SQL dos relatórios só quebra quando alguém gera o PDF.

## Sequência

1. **Descubra a head** (sem conectar ao banco):

   ```bash
   python .claude/skills/nova-migration/scripts/cadeia_migrations.py
   ```

   A head listada vira o `down_revision` da nova migration. Se o script apontar mais de uma head ou pai inexistente, pare e resolva isso primeiro (com o usuário).

2. **Altere o model** em `backend/app/db/models.py`, no bloco da área/ferramenta, seguindo o estilo `Column(...)` existente e os nomes `uq_/ck_/ix_<tabela>_...`.

3. **Escreva a migration** em `backend/alembic/versions/<revision>_<verbo>_<descricao>.py`:
   - `revision`: 12 caracteres hexadecimais novos; `down_revision`: a head do passo 1;
   - docstring do módulo explicando **por que** a mudança existe, com `Revision ID` e `Revises`;
   - `upgrade()` e `downgrade()` completos e simétricos (o downgrade desfaz na ordem inversa). Downgrade vazio só com comentário explicando por que não há volta;
   - `NOT NULL` em tabela que já tem dados: `server_default` para preencher e, em seguida, `op.alter_column(..., server_default=None)` com comentário.
   - Se usar `alembic revision --autogenerate`, trate o arquivo como rascunho: renomeie constraints, transforme drop+add de rename em `op.alter_column(..., new_column_name=...)` e remova operações espúrias.

4. **Confira o model contra a migration**: mesmos nomes, tipos, nulidade, defaults, FKs, `ondelete` e constraints.

5. **Procure impacto nos relatórios** quando renomear, remover ou mudar o tipo de algo: busque o nome da tabela/coluna com `Grep` em `backend/app/templates/relatorios_jasper/**/*.jrxml` e em `backend/app/services/administracao/admin_relatorio_*.py`, e ajuste as consultas na mesma entrega (são do agent database).

6. **Revise o SQL gerado** quando a mudança não for trivial — modo offline, não conecta ao banco:

   ```bash
   cd backend && alembic upgrade <head_anterior>:<nova_revision> --sql
   ```

   (precisa de `backend/.env` preenchido, porque `env.py` carrega as settings.)

7. **Rode a cadeia de novo** (passo 1) e confirme uma única head, que é a nova revisão.

8. `ruff check --fix` nos arquivos Python alterados.

Nunca execute `alembic upgrade`/`downgrade` contra o banco sem confirmação explícita do usuário — deixe o comando na resposta para ele rodar.

## Saída

- Model: classes/colunas alteradas.
- Migration: arquivo, `revision`, `down_revision`, resumo do upgrade e do downgrade.
- Impacto: dados existentes, locks em tabelas grandes, consultas de relatório ajustadas.
- Pendências: `### Pedido para o agent backend` (schemes/services/routes) e `### Pedido para o agent reports` (campos de JRXML), se houver.
- Comando para o usuário: `cd backend && alembic upgrade head`.
