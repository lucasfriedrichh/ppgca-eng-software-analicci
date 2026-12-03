---
name: nova-ferramenta
description: Coordena, na sessão principal, a criação de uma ferramenta ou subferramenta nova no Analicci (Módulo 1 Validação ou Módulo 2 Garantia) de ponta a ponta entre os agents database, backend, reports, frontend e wiki — banco e migration, API e permissões, seção no Relatório do Método, tela e navegação, documentação. Use sempre que o pedido for adicionar uma ferramenta, subferramenta, carta de controle, teste estatístico ou tipo de análise a um método, mesmo que o usuário cite só uma das camadas.
---

# Nova ferramenta / subferramenta

Uma ferramenta atravessa todas as camadas do Analicci e cada camada tem um agent dono (veja "Agents" no `CLAUDE.md`). Esta skill é o roteiro da **sessão principal**: delegar na ordem certa, repassar os `### Pedido para o agent ...` entre eles e garantir que nada fique pela metade. Os agents não chamam uns aos outros — você é o elo.

## 0. Definir antes de delegar

Confirme com o usuário (ou extraia do pedido) e registre num bloco que será passado a todos os agents:

- **Módulo**: `m1_` (Validação) ou `m2_` (Garantia) — nunca os dois na mesma tabela.
- **Ferramenta nova ou subferramenta** de uma ferramenta existente (flag `fm_*` no método × flag na config da ferramenta).
- **Nomes**: prefixo/abreviação (`<mod>_<ferr>_<sub>`), rota (`/m2-xxx`), programa (`prefixo` exato), rótulo de tela.
- **Dados**: o que o usuário lança (repetições, colunas, datas, comentários), limites mín./máx., parâmetros de config.
- **Cálculo e critério**: qual estatística, α, critério de aceitação, mensagens de interpretação.
- **Entra no Relatório do Método?** e **na wiki?** (normalmente sim para os dois).

Se algo essencial estiver indefinido (cálculo, critério, limites), pergunte — inventar regra de qualidade é pior que atrasar.

## 1. database — schema

Delegue: model(s) em `models.py` (config 1:1 + dados, constraints nomeadas, `usuario_id` de autoria) + migration (skill `nova-migration`). Para ferramenta nova, a flag `fm_*` no `<mod>_metodo`.
Saída esperada: tabelas/colunas, `revision`, pedidos para backend.

## 2. backend — API, permissões e cálculo

Delegue com o resultado do passo 1:
- schemes (um para cada interface que o frontend vai usar — skill `contrato-api`), service, routes, registro em `app/main.py`;
- programa novo em `app/core/startup_programas.py` e entrada em `SUBFERRAMENTAS_POR_FERRAMENTA` (util de config do módulo) e em `FERRAMENTAS` do `<mod>_metodo_routes.py` (atividade recente);
- cálculo em `app/utils/` (autoritativo), auditoria com `gerar_log`;
- **permissões nas 5 camadas** — rode a skill `revisar-permissoes` no router novo antes de concluir.

## 3. Em paralelo, depois do passo 2

- **frontend**: `src/types` (espelho exato dos schemes), `src/api`, página em `pages/Ferramentas/...` ou `pages/Validacao/...`, entrada em `ferramentasNav.ts`/`ferramentasNavValidacao.ts`, flags do formulário de método (`types/metodos/...`, `pages/Metodos/`), limites espelhados (skill `espelho-calculo`), atividade recente.
- **reports** (+ **database** para a consulta): seção no Relatório do Método (skill `relatorio-jasper`), flag/id em `build_relatorio_metodo_params`, textos estatísticos se for carta.

## 4. wiki — por último

Delegue com o comportamento final (rótulos e limites já implementados): página da subferramenta, visão geral da ferramenta e `nav` (skill `pagina-wiki`). As capturas de tela ficam como pendência para o usuário.

## Repasse entre agents

- A cada resultado, procure blocos `### Pedido para o agent <nome>`; delegue ao agent indicado com o bloco literal + contexto.
- Pedido marcado como bloqueante → depois que o destino responder, devolva a resposta ao agent que pediu (continue o mesmo agent com SendMessage) para ele integrar.
- Se dois agents divergirem sobre um contrato, ou o mesmo pedido for e voltar mais de duas vezes, pare e pergunte ao usuário.

## Checklist final (antes de dizer que terminou)

- [ ] migration com head única e downgrade; model = migration
- [ ] router registrado em `main.py`; programa em `startup_programas.py`; `SUBFERRAMENTAS_POR_FERRAMENTA` e `FERRAMENTAS` atualizados
- [ ] `revisar-permissoes` sem falta confirmada no router novo
- [ ] `contrato-api` sem divergência entre types e schemes
- [ ] `espelho-calculo` sem divergência de limites
- [ ] `verificar_jrxml.py` sem erro; seção aparece só com a flag ligada
- [ ] `npm run check` e `ruff check` passando
- [ ] página da wiki no `nav`; `verificar_wiki.py` sem erro
- [ ] nenhum pedido entre agents em aberto

Entregue ao usuário: o que foi feito por camada, pendências (capturas de tela, `alembic upgrade head`) e um roteiro de teste manual (criar método com a ferramenta, lançar dados, conferir cálculo, gerar PDF, testar com usuário sem permissão no método).
