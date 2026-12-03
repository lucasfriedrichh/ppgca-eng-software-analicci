---
name: pagina-wiki
description: Passo a passo para criar ou atualizar páginas da wiki do usuário final do Analicci (wiki/, MkDocs Material) — modelo de página de ferramenta/subferramenta, levantamento do comportamento real no código, entrada no nav do mkdocs.yml, links e imagens, verificação e lista de capturas de tela pendentes. Use sempre que uma tela, critério, limite ou fluxo visível ao usuário mudar, ou quando pedirem para documentar uma ferramenta, relatório ou área administrativa.
---

# Página da wiki

As regras de redação e estrutura estão no agent `.claude/agents/wiki.md`. Esta skill é a sequência de trabalho.

O leitor é analista ou gestor da qualidade de laboratório. Ele usa a wiki para saber o que fazer na tela e como interpretar o resultado diante da ISO/IEC 17025 — então cada número e rótulo precisa bater com o sistema, e nada de detalhe técnico de implementação.

## Sequência

1. **Levante o comportamento real** antes de escrever:
   - tela: `frontend/src/pages/...` — rótulos exatos de botões, campos, abas e diálogos;
   - regras: services e utils do backend — limites (mín./máx.), α, critérios, mensagens de interpretação.
   Anote a origem de cada regra; ela vai para a resposta final.

2. **Escolha o lugar**: uma pasta por página com `index.md`, em kebab-case sem acento, dentro da seção certa (`ferramentas/<ferramenta>/<subferramenta>/`, `relatorios/...`, `admin/...`). Módulo 1 (Validação) ganha seção própria no nav — não misture com as ferramentas do Módulo 2 (Garantia).

3. **Escreva no modelo** (subferramenta):

   ```markdown
   # <Ferramenta> - <Subferramenta>

   <Abertura: o que é, com link para a [<Ferramenta>](../index.md).>

   ## Quando utilizar
   ## Interpretação geral
   ## Critério ...            (se houver; link para a Referência técnica)
   ## Como funciona a tela    (rótulos em **negrito**, limites reais: "de 1 a 15 repetições")
   ## Imagem                  (frase explicando a imagem + ![texto alternativo](images/<nome>_1.png))
   ```

   Fórmulas e tabelas da ISO 17025: reutilize `docs/assets/iso-17025/*.png`. Decimais com vírgula (α = 0,05).

4. **Atualize o `nav`** em `wiki/mkdocs.yml` e os links da página-mãe ("Visão geral" da ferramenta) e da referência técnica, se aplicável.

5. **Imagens**: você não captura telas. Não referencie imagem que ainda não existe — deixe a seção "Imagem" para quando a captura chegar e liste o pendente na resposta.

6. **Verifique**:

   ```bash
   python .claude/skills/pagina-wiki/scripts/verificar_wiki.py
   ```

   Corrija todo ERRO (nav ou link/imagem quebrados) e trate os AVISOS de página fora do nav. Se o MkDocs estiver instalado (`wiki/.venv`), rode também `python -m mkdocs build --strict` em `wiki/` e apague a pasta `site/` gerada se ela não existia.

## Saída

- Páginas criadas/alteradas (incluindo `mkdocs.yml`) e, para cada regra documentada, o arquivo de código que a confirma.
- Capturas pendentes: caminho, nome do arquivo e o que deve aparecer.
- Divergências entre wiki e sistema, com `### Pedido para o agent backend|frontend` quando parecer bug.
