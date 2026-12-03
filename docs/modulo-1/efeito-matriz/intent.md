# Intent — Efeito Matriz (Módulo 1 · Validação)

**Origem:** aba `Efeito Matriz` do FORLAB385 (MANLAB001, rev. 02 de 31/05/2024), incluindo o critério do objeto do Word embutido na aba, e PDF "Validação de Métodos", seções 5.1 a 5.4 (pp. 15–16). Referências: DOQ-CGCRE-008 (Inmetro) e KMELLÁR et al. (2010).

**Decisões do usuário (25/11/2026):**
- Onde o Excel está errado, o sistema **corrige pelo PDF**.
- Níveis e replicatas são **configuráveis**, com mínimo de 7 × 3, e herdados da Linearidade.
- Em qualquer divergência, **prevalece o PDF**. A curva em matriz precisa atender a **todos** os critérios de linearidade (R², Cochran e Durbin-Watson), conforme o PDF 5.3. Os textos das mensagens estão aprovados.

---

## 1. Para que serve

Verificar se componentes da matriz da amostra **suprimem ou realçam** o sinal do analito. Para isso, a ferramenta compara a inclinação de uma curva preparada no **extrato da matriz** com a inclinação da curva em **solvente**. O resultado diz se as curvas de quantificação podem ser preparadas em solvente ou se é preciso usar curva em matriz ou padrão interno marcado.

## 2. Dependência da Linearidade

Como no Excel, a curva em solvente **é a curva da ferramenta Linearidade do mesmo método**:
- concentrações, quantidade de níveis (k) e de replicatas (r);
- sinais em solvente;
- inclinação e testes da curva em solvente.

O usuário não digita esses dados de novo, o que evita a divergência por digitação dupla que existe no Excel.

- O Efeito Matriz só pode ser habilitado em um método que **também tenha Linearidade**.
- Enquanto a Linearidade não estiver completa, a tela mostra "Conclua a Linearidade deste método para avaliar o efeito matriz".
- Alterar níveis, concentrações ou sinais da Linearidade **recalcula** o Efeito Matriz. Se k ou r mudarem, a grade da matriz é redimensionada, preservando os valores dos níveis e curvas que continuarem existindo.

## 3. Configuração (por método)

| Campo | Tipo | Padrão | Observação |
|---|---|---|---|
| Preparo da curva em matriz | opção: "Extrato de amostra branca fortificado após a extração" / "Amostra fortificada antes da extração" | — (obrigatório) | PDF p. 15. Só registro; não altera o cálculo. |

Unidade, k, r e R² mínimo vêm da configuração da Linearidade.

## 4. Lançamento de dados

A grade da curva em matriz tem o mesmo formato da Linearidade: k linhas × r colunas.
- A concentração aparece somente para leitura, vinda da Linearidade.
- O usuário digita só o **sinal na matriz** de cada nível e curva. Validação: número > 0.
- O cálculo só roda com a grade completa.

## 5. Cálculos

Pontos ordenados nível → curva, como na Linearidade. Os mesmos utils de regressão e de testes da Linearidade são reaproveitados no backend.

| # | Grandeza | Fórmula |
|---|---|---|
| 1 | Inclinação no solvente (incl_s) | a da Linearidade (MQO) |
| 2 | Inclinação na matriz (incl_m) e intercepto na matriz | MQO sobre (x, sinal na matriz) |
| 3 | R² na matriz | quadrado da correlação de Pearson |
| 4 | **Efeito matriz (%)** | `EM = (incl_m − incl_s) / incl_s × 100` |
| 5 | Cochran da curva em matriz | `C = max s² / Σ s²` e `C_crít(k, r, α = 5%)`, como na Linearidade |
| 6 | Durbin-Watson da curva em matriz | Como na Linearidade, com os resíduos da regressão na matriz |

## 6. Critérios e resultado

**Linearidade das duas curvas (PDF 5.3: "ambas as curvas devem atender aos critérios estabelecidos para linearidade"):** para a curva em solvente, vale o resultado da Linearidade. Para a curva em matriz, aplicam-se os mesmos critérios:

| Critério (curva em matriz) | Regra |
|---|---|
| Ajuste | `R²_m ≥ R² mínimo` |
| Homocedasticidade | `C_m ≤ C_crít` |
| Independência | `1,0 ≤ DW_m ≤ 3,0` |

**Classificação do efeito (Kmellár, PDF 5.3 e critério do próprio FORLAB):**

| Faixa de EM | Classificação |
|---|---|
| EM < −50 | Forte supressão |
| −50 ≤ EM < −20 | Supressão moderada |
| −20 ≤ EM ≤ 20 | Ausente ou desprezível |
| 20 < EM ≤ 50 | Realce moderado |
| EM > 50 | Forte realce |

**Resultado geral (PDF 5.4):**
- **"Sem efeito matriz significativo. As curvas de quantificação podem ser preparadas em solvente."**: as duas curvas atendem à linearidade e o EM é "Ausente ou desprezível".
- **"Efeito matriz {classificação} ({EM}%). Avaliar curva em matriz, padrão interno marcado ou otimização do preparo."**: as duas curvas atendem e o EM está fora de ±20%. Acompanha a nota do PDF: "A presença de efeito matriz não implica necessariamente na inadequação do método."
- **"Não é possível concluir: a curva {em solvente / em matriz} não atende {critérios}."**: alguma curva falha na linearidade.

## 7. O que a tela mostra

- Tabela com concentração, sinal no solvente e sinal na matriz, por nível e curva.
- Comparação lado a lado de solvente × matriz: inclinação, intercepto, R², Cochran (C / C_crít) e Durbin-Watson, com a conclusão de cada critério.
- EM (%) em destaque, com a classificação e a cor (verde para "Ausente ou desprezível"; âmbar para moderado; vermelho para forte).
- **Gráfico:** dispersão concentração × sinal com duas séries, **"Solvente"** e **"Matriz"**, cada uma com a sua reta, a equação e o R². No Excel, as duas séries apareciam com o nome "25".

## 8. Exemplo de referência (teste de aceitação)

**Solvente:** os dados do exemplo do intent de Linearidade (k = 7, r = 3).

**Matriz:**

| Nível | Conc. | Curva 1 | Curva 2 | Curva 3 |
|---|---|---|---|---|
| 1 | 25 | 34195 | 36566 | 38078 |
| 2 | 50 | 48313 | 49040 | 46496 |
| 3 | 100 | 85468 | 92276 | 94224 |
| 4 | 300 | 247144 | 255614 | 256921 |
| 5 | 500 | 392766 | 393484 | 419039 |
| 6 | 1000 | 711984 | 730596 | 788844 |
| 7 | 2000 | 1380776 | 1437377 | 1423046 |

**Saídas esperadas:**

| Grandeza | Valor |
|---|---|
| Inclinação no solvente | 616.4464073449848 |
| Inclinação na matriz | 699.0126111784047 |
| Intercepto na matriz | 29834.36246178689 |
| R² na matriz | 0.997733661425816 → atende |
| **EM (%)** | **13.393898131230891 → Ausente ou desprezível** |
| Cochran C na matriz | 0.5841002006534499 |
| Cochran C_crít (k = 7, r = 3) | 0.5611541517167815 → **heterocedástica** |
| Durbin-Watson na matriz | 2.217834856859431 → independentes |
| Resultado geral | Não é possível concluir: a curva em matriz não atende a homocedasticidade (Cochran) |

**Atenção:** com estes dados, o Excel e o relatório do FORLAB concluem que não há efeito matriz, porque só verificam o R² da matriz. Pelo critério do PDF 5.3, que o sistema adota, a curva em matriz **falha no Cochran**, e o resultado do sistema é diferente do Excel. Vale avisar o laboratório, porque a validação do Deoxinivalenol em cevada teria essa conclusão revista.

## 9. Diferenças em relação ao Excel (intencionais)

| Item | Excel FORLAB385 | Sistema | Motivo |
|---|---|---|---|
| Dados em solvente | Copiados da aba Linearidade por fórmula | Lidos da Linearidade do método | Mesmo comportamento, sem cópia |
| Faixas de cor | Verde em −20 a 20 e vermelho em < −21 e > 21; ]20; 21] e [−21; −20[ ficavam sem cor. O Relatório usa −20 e 21. | Faixas contínuas da tabela de Kmellár | Lacuna e inconsistência no Excel |
| Classificação moderada/forte (±50%) | Só no texto do critério (Word) e no PDF | Calculada e exibida | É o critério declarado do próprio FORLAB |
| Linearidade da curva em matriz | Só R² > 0,98 | R², Cochran e Durbin-Watson | PDF 5.3 |
| R² | `> 0,98` | `≥ R² mínimo` | Mesmo critério da Linearidade |
| Nomes das séries do gráfico | "25" e "25" | "Solvente" e "Matriz" | Rótulo errado |
| Tipo de preparo da curva em matriz | Não registrado | Campo obrigatório | PDF p. 15 |

## 10. Fora do escopo desta versão

- Comparação estatística das inclinações: teste F das variâncias e teste t das inclinações ou interceptos, abordagem usual do DOQ-CGCRE-008. O Excel e o PDF usam só a razão percentual.
- Efeito matriz por nível de concentração.
- Mais de uma matriz por método.

## 11. Encaixe no sistema (proposta para os agents)

- Flag `fm_efe_mat` no `M1Metodo`, que só pode ser ligada com `fm_linearidade` ativa (validação no backend). Prefixo `m1_efe_mat_`; programa `m1_efeito-matriz`; rótulo "Efeito Matriz".
- Desligar a Linearidade de um método com o Efeito Matriz ativo é **bloqueado** pelo backend, com a mensagem "Desative o Efeito Matriz antes de desativar a Linearidade". Assim nenhum dado é apagado em cascata sem o usuário perceber.
- Persistir os sinais na matriz e os resultados calculados. Auditoria com `gerar_log`. Seção própria no Relatório do Método – Validação. Página na wiki.

## 12. Pontos resolvidos

1. **A curva em matriz é avaliada por R², Cochran e Durbin-Watson** (PDF 5.3). No exemplo real, isso muda a conclusão (ver o item 8).
2. **Limites das faixas de Kmellár:** conforme a tabela da seção 6. O PDF diz "Entre −20% e +20%: ausente ou desprezível", então ±20 ficam em "Ausente ou desprezível". O PDF não define se ±50 entram em "moderado" ou "forte"; ±50 ficam em "moderado".
3. **Desligar a Linearidade com o Efeito Matriz ativo:** é bloqueado (seção 11).
4. **Textos das mensagens:** aprovados.
