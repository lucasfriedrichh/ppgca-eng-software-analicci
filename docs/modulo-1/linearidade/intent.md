# Intent — Linearidade (Módulo 1 · Validação)

**Origem:** aba `Linearidade` do FORLAB385 (MANLAB001, rev. 02 de 31/05/2024) e PDF "Validação de Métodos", seções 4.1 a 4.11 (pp. 5–14). Referência normativa: DOQ-CGCRE-008 (Inmetro).

**Decisões do usuário (25/11/2026):**
- Onde o Excel está errado, o sistema **corrige pelas fórmulas do PDF**. Onde está certo, mantém o mesmo cálculo.
- Níveis e replicatas são **configuráveis**, com mínimo de 7 níveis × 3 replicatas.
- O que o PDF pede e o Excel não tem fica fora desta versão (ver "Fora do escopo").
- Em qualquer divergência, **prevalece o PDF**. Os textos das mensagens das seções 5 e 6 estão aprovados.

---

## 1. Para que serve

Demonstrar que a resposta do instrumento (sinal ou área) é diretamente proporcional à concentração do analito dentro da faixa de trabalho.

O modelo é a regressão linear por mínimos quadrados ordinários: `y = intercepto + inclinação · x`, com x = concentração nominal e y = sinal. Além do ajuste (R²), a ferramenta avalia duas premissas da regressão:
- **homocedasticidade**, pelo teste de Cochran;
- **independência dos resíduos**, pelo teste de Durbin-Watson.

Ela também calcula a **incerteza da curva**, que depois entra no orçamento de incerteza do ensaio.

A Efeito Matriz reaproveita a curva em solvente desta ferramenta (ver o intent de Efeito Matriz). A ferramenta LQ usa o menor nível desta curva (ver o intent de LQ).

## 2. Configuração (por método)

| Campo | Tipo | Padrão | Limites | Observação |
|---|---|---|---|---|
| Unidade de concentração | texto | `µg/L` | obrigatório | Só exibição (gráfico, tabelas, relatório). |
| Quantidade de níveis (k) | inteiro | 7 | 7 a 12 | Mínimo de 7 pelo PDF 4.2. O máximo é proposta. |
| Quantidade de replicatas por nível (r) | inteiro | 3 | 3 a 6 | Curvas independentes, cada uma injetada uma vez. O máximo é proposta. |
| R² mínimo | decimal | 0,98 | 0,90 a 1,00 | PDF 4.11: "≥ 0,99 (ou ≥ 0,98)". O planejamento do FORLAB usa 0,98. |
| Concentração de interesse para a incerteza (x₀) | decimal | menor nível da curva | > 0 | Ponto em que a incerteza da curva é calculada. |
| Leituras da amostra (m) | inteiro | 1 | 1 a 10 | Termo `1/m` da fórmula de incerteza do PDF. |

O nível de significância do Cochran é **fixo em α = 5%**, como na tabela usada pelo PDF.

Mudar k ou r redimensiona a grade de lançamento. Mudar qualquer campo **recalcula todos os resultados salvos**. (O Teste T do M1 hoje não recalcula ao mudar a config; esse erro não deve se repetir aqui.)

## 3. Lançamento de dados

A grade tem k linhas (níveis) × r colunas (curvas):

| Nível | Concentração nominal | Curva 1 | Curva 2 | … | Curva r |
|---|---|---|---|---|---|
| 1 | 25 | sinal | sinal | … | sinal |
| … | … | … | … | … | … |

- A concentração é digitada **uma vez por nível** e vale para todas as curvas. No Excel, as curvas 2 e 3 copiam a concentração da curva 1.
- O sinal é a área do pico (ou a razão de área, quando há padrão interno).
- Validações propostas:
  - concentração > 0, sem repetição e em ordem crescente entre os níveis;
  - sinal numérico > 0.
- O cálculo só roda com a grade **completa**. Com a grade incompleta, a tela mostra "Lance todos os sinais para calcular" e não exibe nenhum resultado parcial.
- Campo opcional de observação da curva. No Excel, por exemplo: "Curva de calibração utilizada com padrão interno."
- Nenhum arredondamento entra no cálculo. As casas decimais só afetam a exibição.

## 4. Cálculos (nesta ordem)

Notação: N = k · r pontos; xᵢ e yᵢ ordenados **nível → curva** (nível 1 curva 1, nível 1 curva 2, …, nível k curva r). Essa ordem importa para o Durbin-Watson.

| # | Grandeza | Fórmula |
|---|---|---|
| 1 | Inclinação | `Σ(x − x̄)(y − ȳ) / Σ(x − x̄)²` (MQO, sem ponderação) |
| 2 | Intercepto | `ȳ − inclinação · x̄` |
| 3 | R² | quadrado do coeficiente de correlação de Pearson entre x e y |
| 4 | Sinal previsto | `ŷᵢ = inclinação · xᵢ + intercepto` |
| 5 | Resíduo (em sinal) | `eᵢ = yᵢ − ŷᵢ` |
| 6 | Concentração calculada | `x̂ᵢ = (yᵢ − intercepto) / inclinação` |
| 7 | Resíduo padronizado | `zᵢ = (eᵢ − ē) / s_e`, com s_e = desvio padrão **amostral** (N − 1) dos resíduos |
| 8 | Erro padrão da regressão | `Sy/x = √( Σeᵢ² / (N − 2) )` |
| 9 | Sxx | `Σ(xᵢ − x̄)²` sobre os N pontos |
| 10 | Erro padrão da inclinação | `S_incl = Sy/x / √Sxx` |
| 11 | Erro padrão do intercepto | `S_int = Sy/x · √( Σxᵢ² / (N · Sxx) )` |
| 12 | Variância por nível | `s²ⱼ` das r replicatas do nível j. O divisor (r − 1 ou r) não altera C, porque é o mesmo para todos os níveis. |
| 13 | Cochran calculado | `C = max(s²ⱼ) / Σⱼ s²ⱼ`, somando os **k** níveis |
| 14 | Cochran crítico | `C_crít = 1 / [1 + (k − 1) / F⁻¹(1 − α/k; r − 1; (k − 1)(r − 1))]`, com α = 0,05. Para k = 6 e r = 3, dá 0,6161, o valor citado no PDF. Para k = 7 e r = 3, dá 0,5612. |
| 15 | Durbin-Watson | `DW = Σᵢ₌₂ᴺ (eᵢ − eᵢ₋₁)² / Σᵢ₌₁ᴺ eᵢ²`. O valor é o mesmo com resíduos em sinal ou em concentração. |
| 16 | Incerteza da curva | `u(x₀) = (Sy/x / inclinação) · √( 1/m + 1/N + (x₀ − x̄)² / Sxx )`, na unidade de concentração (PDF pp. 11–12) |

O cálculo autoritativo fica no backend (`app/utils/`). O frontend só exibe os resultados e, no máximo, uma prévia.

## 5. Critérios e resultado

| Critério | Regra | Aprovado | Reprovado |
|---|---|---|---|
| Ajuste | `R² ≥ R² mínimo` | "R² atende ao critério" | "R² abaixo do mínimo" |
| Homocedasticidade (Cochran) | `C ≤ C_crít` (PDF 4.4) | "Variâncias homogêneas (homocedástico)" | "Heterocedasticidade no nível de {concentração}" |
| Independência (Durbin-Watson) | `1,0 ≤ DW ≤ 3,0` (PDF p. 10 e 4.11) | "Resíduos independentes" | "Indício de autocorrelação dos resíduos" |

**Resultado geral:**
- **"Linear na faixa de {menor} a {maior} {unidade}"** quando os três critérios são atendidos;
- **"Não linear"** quando algum falha, junto com a lista dos critérios que falharam.

O resíduo padronizado e a concentração calculada aparecem **só como informação**, sem critério. O critério de ±2/±3 está fora do escopo.

## 6. O que a tela mostra

- **Tabela por ponto:** nível, curva, concentração, sinal, sinal previsto, resíduo, resíduo padronizado e concentração calculada.
- **Tabela por nível:** concentração, média dos sinais, desvio padrão e variância.
- **Resumo da regressão:** inclinação, intercepto, equação `y = {inclinação}x + {intercepto}`, R², Sy/x, S_incl, S_int, Sxx e x̄.
- **Testes:** Cochran (C, C_crít, nível de maior variância, conclusão), Durbin-Watson (DW, faixa 1–3, conclusão) e R².
- **Incerteza da curva** u(x₀), com x₀ e m.
- **Gráfico:** dispersão concentração × sinal com todos os pontos, a reta ajustada, e a equação e o R² na legenda, como no gráfico do Excel. O gráfico usa os dados **desta** validação; no Excel, ele lia um arquivo externo.

## 7. Exemplo de referência (teste de aceitação)

**Entradas** (FORLAB385, Deoxinivalenol em cevada): k = 7, r = 3, unidade µg/L, R² mínimo 0,98, x₀ = 25, m = 1.

| Nível | Conc. | Curva 1 | Curva 2 | Curva 3 |
|---|---|---|---|---|
| 1 | 25 | 34916.074 | 34047.039 | 29731.014 |
| 2 | 50 | 44054.457 | 44420.906 | 44592.934 |
| 3 | 100 | 73189.906 | 73411.953 | 78321.734 |
| 4 | 300 | 180002 | 179721.922 | 199611.094 |
| 5 | 500 | 311629.625 | 313281.906 | 339208.469 |
| 6 | 1000 | 632915.375 | 631070.875 | 608767.063 |
| 7 | 2000 | 1264223.25 | 1255859.125 | 1221878.625 |

**Saídas esperadas** (precisão total; tolerância relativa sugerida de 1e-9):

| Grandeza | Valor |
|---|---|
| Inclinação | 616.4464073449848 |
| Intercepto | 11606.282781478832 |
| R² | 0.999251949785585 → atende (≥ 0,98) |
| x̄ | 567.8571428571429 |
| Sxx | 9287678.571428573 |
| Sy/x | 11792.339867953237 |
| S_incl | 3.869424695414582 |
| S_int | 3383.771836311309 |
| Média dos resíduos | ≈ 0 (1,0e-11) |
| DP amostral dos resíduos | 11493.75115370319 |
| Resíduo padronizado (mín / máx) | −1.9680670104085627 / 1.716076176070372 |
| Cochran C | 0.4704424780010499 (nível 2000) |
| Cochran C_crít (k = 7, r = 3) | 0.5611541517167815 → homocedástico |
| Durbin-Watson | 1.9576552284654016 → independentes |
| u(x₀ = 25; m = 1) | 19.874011089560963 µg/L |
| Resultado geral | Linear na faixa de 25 a 2000 µg/L |

## 8. Diferenças em relação ao Excel (intencionais)

| Item | Excel FORLAB385 | Sistema | Motivo |
|---|---|---|---|
| Sinal previsto | `(y − a) − b`; o resíduo depois subtrai esse valor da concentração | `inclinação · x + intercepto`; resíduo = `y − ŷ` | Fórmula errada no Excel (PDF p. 8) |
| Média e DP dos resíduos | Média sobre 18 pontos e DP sobre 21 | Todos os N pontos | Intervalos inconsistentes |
| Resíduo padronizado | Tendência de +0,43 a −2,50 (consequência do erro acima) | −1,97 a +1,72 no exemplo | Consequência da correção |
| "Sxx" | `SOMAQUAD` das concentrações previstas | `Σ(x − x̄)²` | Fórmula errada |
| Cochran C | `max(H)² / ΣH`, com o 7º nível fora do denominador (0,418) | `max s² / Σ s²` sobre todos os níveis (0,470) | PDF 4.4 |
| Cochran crítico | Texto fixo 0,6161 (que é o valor de k = 6) | Calculado para k e r (0,5612 para 7 × 3) | O Excel usava a linha errada da tabela |
| Cochran "p-value" | `DIST.QUIQUA(max H; 4)` | Removido | Não corresponde a nenhum p-valor de Cochran |
| Decisão Cochran | Só cor no Relatório, com `<` | `C ≤ C_crít`, com texto | PDF 4.4 (≤) |
| Durbin-Watson | Comparado com 0,05, como se fosse p-valor | Faixa 1,0 a 3,0 | PDF p. 10 |
| R² | `> 0,98` | `≥ R² mínimo` (padrão 0,98) | PDF 4.11; o Relatório do Excel já pinta de verde em = 0,98 |
| Incerteza da curva | Inclinação e intercepto trocados, s = mediana de quadrados, só a curva 3 (0,596) | Fórmula do PDF com os N pontos (19,874) | PDF pp. 11–12 |
| u(a), u(b), u(y), r(b0,b1), "Sx-resíduo", medianas H43/I43, a/b | Calculados | Não existem; S_incl e S_int fazem esse papel | Só serviam à incerteza errada |
| Anderson-Darling | Todo `#REF!` | Não existe nesta versão | Quebrado no Excel; o PDF não descreve |
| Tamanho | Fixo 7 × 3 | k de 7 a 12, r de 3 a 6 | Decisão do usuário |

## 9. Fora do escopo desta versão

Estes itens estão no PDF ou no DOQ, mas não estão implementados no Excel:
- erro relativo (%) por ponto e por nível, com critério de ±15% (±20% no menor nível);
- critério de ±2/±3 para os resíduos padronizados;
- gráfico de resíduos;
- teste t do intercepto (no exemplo, t = 3,43);
- ANOVA da regressão e falta de ajuste;
- outliers na curva (Grubbs/Jacknife);
- normalidade dos resíduos;
- remoção de pontos;
- regressão ponderada.

Para incluir algum deles, é preciso uma nova decisão.

## 10. Encaixe no sistema (proposta para os agents)

- Flag `fm_linearidade` no `M1Metodo`; prefixo `m1_lin_`; programa `m1_linearidade`; rótulo "Linearidade" na navegação do M1 (`ferramentasNavValidacao.ts`).
- Persistir os sinais e os resultados calculados, como o Teste T do M1 faz com `t_calculado` e similares, para o relatório e a atividade recente.
- Permissões nas mesmas camadas das demais ferramentas do M1 (programa, tenant e vínculo com o método).
- Auditoria com `gerar_log`.
- Seção própria no Relatório do Método – Validação, com tabela, testes, gráfico e conclusão. Página na wiki em "Validação (Módulo 1)".

## 11. Pontos resolvidos

1. **Máximos de 12 níveis e 6 replicatas.** O PDF só define o mínimo de 7 níveis. Os máximos são um limite técnico do sistema e podem ser aumentados depois, sem mudar o cálculo.
2. **Operador do Cochran: `C ≤ C_crít`.** O PDF diz `≤` na seção 4.4, que descreve o teste, e `<` no resumo da 4.11. Vale a seção que descreve o teste. Na prática, um C exatamente igual ao crítico não acontece com dados reais.
3. **A incerteza da curva fica nesta ferramenta.** O PDF a descreve dentro da seção de Linearidade (pp. 11–12).
4. **Textos das mensagens:** aprovados.
