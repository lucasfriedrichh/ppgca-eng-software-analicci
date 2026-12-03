---
name: relatorio-jasper
description: Passo a passo para criar ou alterar relatórios PDF Jasper do Analicci (backend/app/templates/relatorios_jasper) — nova seção/subrelatório no Relatório do Método, novo relatório no catálogo, parâmetros e flags, campos ligados ao SQL, .gitignore dos .jasper e verificação estática dos JRXML. Use sempre que mexer em .jrxml, em startup_relatorios.py, nos parâmetros de admin_relatorio_* ou quando uma ferramenta nova precisar aparecer no PDF.
---

# Relatório Jasper

As regras completas estão no agent `.claude/agents/reports.md` ("Como a geração funciona" e "Regras e convenções"). Esta skill é a sequência de trabalho e a verificação.

Lembre da divisão: o **layout, parâmetros, campos e catálogo** são do agent reports; **toda consulta SQL** (`<queryString>` e funções que leem dados para o relatório) é do agent database; **cálculos estatísticos** são do backend.

## A. Nova seção no Relatório do Método (ferramenta/subferramenta)

1. **Pasta e arquivos**: `relatorio_metodo/<ferramenta>/<subferramenta>/<ferramenta>_<subferramenta>.jrxml` (cartas sem valor de referência também têm `_chart` e `_table`). Copie o irmão mais parecido e ajuste.
2. **`.gitignore`** na pasta com `*.jasper` (ou `/<nome>.jasper` por arquivo, como nas pastas existentes).
3. **Parâmetros** do subrelatório como `java.lang.String` (ids, textos) ou `java.lang.Boolean` (flags). Declare `SUBREPORT_DIR` com default `""` se ele tiver subrelatórios próprios.
4. **Consulta**: escreva o contrato (campos com nome e classe Java, parâmetros, filtro por `metodo_id`, ordenação) e peça ao agent database:
   ```markdown
   ### Pedido para o agent database
   - **Motivo**: seção <ferramenta>/<sub> no Relatório do Método.
   - **O que fazer**: <queryString> em <arquivo.jrxml>.
   - **Contrato esperado**: campos `repeticao` (Integer), `valor` (Double)...; parâmetro `$P{metodo_id}` (String, cast ::int); ordem por repeticao.
   - **Bloqueia minha tarefa?** Sim — o template precisa dos campos.
   ```
5. **Encaixe no principal** (`relatorio_metodo.jrxml`): nova banda/subreport com `printWhenExpression` usando a flag da subferramenta; repasse `metodo_id`, `REPORT_CONNECTION` e, se houver aninhamento, `SUBREPORT_DIR` apontando para a pasta da seção (veja o padrão de `branco/carta_controle_sem_val_ref`).
6. **Flags e textos**: a flag e o id da config vêm de `build_relatorio_metodo_params` (consulta → database); textos estatísticos de carta vêm de `montar_parametros_carta` e do loop em `_montar_parametros_estatisticos` (adicione o prefixo novo lá).

## B. Novo relatório no catálogo

1. Pasta `relatorios_jasper/<nome_template>/` com `<nome_template>.jrxml` (o nome da pasta = nome do arquivo principal = `nome_template`).
2. Entrada em `start_relatorios()` (`app/core/startup_relatorios.py`). Para renomear um existente sem perder `id` e permissões, use `TEMPLATES_LEGADOS`.
3. Parâmetros por `nome_template` em `_montar_parametros_relatorio` (`admin_relatorio_routes.py`), mantendo a verificação de permissão, perfil e tenant **antes** da geração (regras de permissão do backend têm prioridade).
4. ADMIN/SUPORTE recebem o relatório automaticamente no startup; os demais perfis via `admin_relatorio_perfil`.

## C. Verificação estática (sempre)

```bash
python .claude/skills/relatorio-jasper/scripts/verificar_jrxml.py [nome_template]
```

Corrija todo **ERRO** (UTF-16/XML inválido, `$P!{}`, parâmetro não declarado, subrelatório sem `.jrxml`). **AVISO** de `.jasper` fora do git: adicione o `.gitignore` da pasta. **AVISO** de `<field>` que não aparece no SQL: confirme o contrato com o agent database.

O script não compila nem gera o PDF — isso exige JRE e banco. Deixe para o usuário o roteiro de teste manual: gerar o relatório para um método com a ferramenta ligada e desligada e comparar o PDF com a tela.

## Saída

Arquivos alterados, resultado do `verificar_jrxml.py`, contrato de dados pedido ao database, pendências para outros agents e o roteiro de teste manual.
