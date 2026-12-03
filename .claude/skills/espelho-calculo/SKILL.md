---
name: espelho-calculo
description: Confere se cálculos e limites espelhados entre o backend (Python) e o frontend (TypeScript) do Analicci continuam idênticos — análise de tendência das cartas de controle, limites de formulário (mín./máx. de concentrações, repetições e analistas), fórmulas de erro relativo/normalizado e prévias de carta de controle. Use sempre que alterar tendencia_util.py, analiseTendenciaUtil.ts, constantes MIN_/MAX_ de services, src/constants/ ou utils de formulário do frontend, mesmo que o pedido fale só de um dos lados.
---

# Espelho de cálculo backend ↔ frontend

O backend é a fonte da verdade dos cálculos; o frontend repete parte deles para prévia enquanto o usuário digita e para validar formulários. Se os dois lados divergem, a tela mostra uma coisa e o PDF/API outra — num sistema de evidência ISO 17025 isso é um defeito grave, mesmo que nenhum dos lados "quebre".

## Pares conhecidos

| Backend | Frontend | O que comparar |
|---|---|---|
| `backend/app/utils/tendencia_util.py` | `frontend/src/utils/analiseTendenciaUtil.ts` | constantes **e** a lógica de cada detector (a.1 a b.3) |
| services de ANOVA (`backend/app/services/**/*_anova_service.py`) | `frontend/src/constants/anovaConstants.ts` | mín./máx. de analistas e repetições |
| services de Teste T (`**/*_teste_t_service.py`) | `frontend/src/constants/testeTConstants.ts` | quantidade de analistas, mín./máx. de repetições |
| services de desvio padrão M2 (`garantia/m2_*_desv_pad_service.py`) | `frontend/src/utils/garantia/desvioPadraoFormUtil.ts` | mín./máx. de concentrações e repetições |
| services de desvio padrão M1 (`validacao/m1_*_desv_pad_service.py`) | `frontend/src/utils/validacao/desvioPadraoFormUtil.ts` | idem |
| `m2_err_rel_calc_service.py`, `m2_err_nor_calc_service.py` | `frontend/src/utils/erroCalculoFormUtil.ts` | mín./máx. de repetições |
| `backend/app/utils/erro_calculo_util.py` | `frontend/src/utils/errRelCalcUtil.ts`, `errNorCalcUtil.ts` | fórmulas (média, DP, CV, erro, critério) |
| `backend/app/utils/carta_controle_*_util.py` | `frontend/src/utils/cartaControle*Util.ts` | limites (média ± 2S/3S, LI/LS por faixa) |

Se a mudança envolver um par que não está na tabela, procure o espelho com `Grep` pelo nome da constante ou da função e trate-o da mesma forma.

## Como verificar

1. Para cada par afetado, compare as constantes numéricas com o script (somente leitura):

   ```bash
   python .claude/skills/espelho-calculo/scripts/comparar_constantes.py <arquivo.py> <arquivo.ts>
   ```

   Ele casa nomes iguais ou com prefixo/sufixo de contexto (`MAX_REPETICOES` ↔ `DESVIO_PADRAO_MAX_REPETICOES`). Itens em "SEM PAR" não são erro automático — confira à mão se deveriam ter espelho (ex.: `LIMIAR_*_DESVIOS` no Python pode estar embutido na lógica do TS).
2. Para lógica (detectores de tendência, fórmulas), leia as duas funções lado a lado e confira: mesma ordenação dos pontos, mesmos pontos válidos (nulos ignorados), mesmos limiares, mesmos operadores (`>` vs `>=`), mesmo arredondamento.
3. Textos de interpretação exibidos na tela e no PDF devem ser os mesmos (as constantes de interpretação vivem nos utils do backend).

## O que fazer com divergências

- Backend e frontend são agents diferentes: corrija apenas o seu lado e gere um `### Pedido para o agent <outro>` (formato da seção "Comunicação entre agents" do seu agent) com a constante/função, o valor correto e o arquivo.
- Na dúvida sobre qual lado está certo, o backend vale; se o backend parecer errado, pergunte ao usuário antes de mudar uma regra de cálculo.

## Saída

Liste, por par verificado: arquivos, divergências encontradas (valor de cada lado) e o que foi corrigido ou pedido a outro agent.
