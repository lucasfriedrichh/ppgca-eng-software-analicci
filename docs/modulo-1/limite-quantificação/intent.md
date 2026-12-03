# Intent — Limite de Quantificação (Módulo 1 · Validação)

**Origem:** aba `LQ` do FORLAB385 (MANLAB001, rev. 02 de 31/05/2024), planejamento da aba `Procedimento de validação e inc` (B26) e PDF "Validação de Métodos", seção 9 (pp. 31–32). Referência normativa: DOQ-CGCRE-008 (Inmetro).

**Decisões do usuário (25/11/2026):**
- Onde o Excel está errado ou incompleto, o sistema **corrige pelo PDF**.
- O LQ tem **entrada própria** de dados e a **confirmação é calculada pelo sistema**, sem LQ digitado.

**Decisões do usuário (pontos confirmados em 25/11/2026):**
- Em caso de divergência, **sempre prevalece o PDF**. A faixa de recuperação vem da tabela do PDF 6.4.
- Nível fortificado abaixo do menor nível da curva **reprova**.
- Mínimo de **7 repetições** (PDF 9.1).

---

## 1. Para que serve

Determinar e **confirmar** a menor concentração do analito que pode ser quantificada com precisão (CV) e exatidão (recuperação) aceitáveis.

O fluxo do PDF tem duas etapas:
1. O LQ é estimado por `10 × DP` das repetições no nível baixo (PDF 9.3).
2. O LQ é confirmado com amostras brancas fortificadas no nível proposto, normalmente o primeiro ponto da curva (PDF 9.1–9.2).

O LQ final é "o menor nível de concentração experimentalmente confirmado que apresente desempenho analítico adequado", e não só o resultado do cálculo estatístico (PDF p. 32).

## 2. Configuração (por método)

| Campo | Tipo | Padrão | Limites | Observação |
|---|---|---|---|---|
| Unidade | opção: `µg/kg`, `ng/g`, `mg/kg` | `µg/kg` | obrigatório | Unidade do resultado na amostra. Para consultar a tabela de recuperação, o valor é convertido para µg/kg (ng/g = µg/kg; mg/kg × 1000). |
| Nível fortificado | decimal | — (obrigatório) | > 0 | Concentração adicionada às amostras brancas. |
| Quantidade de repetições (n) | inteiro | 7 | 7 a 15 | Mínimo de 7 pelo PDF 9.1. O máximo segue o padrão das ferramentas do M1. |
| CV máximo (%) | decimal | 21 | > 0 | Planejamento: "CV ≤ 21 %, de acordo com o critério da repetitividade". |

A **faixa de recuperação não é digitada**. O sistema escolhe a faixa pela concentração do nível fortificado (em µg/kg), conforme a tabela do PDF 6.4 (p. 18, "DOC-CGCRE-008"):

| Nível fortificado (µg/kg) | Recuperação aceita (%) |
|---|---|
| ≤ 1 | 50 a 120 |
| > 1 até 10 | 60 a 120 |
| > 10 até 100 | 70 a 110 |
| > 100 | 80 a 110 |

A tela mostra a faixa aplicada ao lado do nível fortificado.

Mudar qualquer campo **recalcula** os resultados salvos.

## 3. Lançamento de dados

- Uma coluna com n linhas (Repetição I, II, …), cada uma com o **resultado encontrado** (concentração medida na amostra fortificada, na unidade configurada).
- Validação: número ≥ 0.
- O cálculo só roda com as n repetições lançadas.

## 4. Cálculos

| # | Grandeza | Fórmula |
|---|---|---|
| 1 | Média | `x̄ = Σxᵢ / n` |
| 2 | Desvio padrão | `s`, **amostral** (n − 1) |
| 3 | CV (%) | `s / x̄ × 100` |
| 4 | Recuperação (%) | `x̄ / nível fortificado × 100` |
| 5 | LQ estimado | `10 × s` (PDF 9.3) |
| 6 | Faixa de recuperação | Linha da tabela do PDF 6.4 correspondente ao nível fortificado (seção 2) |
| 7 | Menor nível da curva | Menor concentração da Linearidade do mesmo método, se houver |

Nenhum arredondamento entra no cálculo.

## 5. Critérios e resultado

| Critério | Regra | Falha exibida |
|---|---|---|
| Precisão | `CV ≤ CV máximo` | "CV de {cv}% acima do máximo de {cv_max}%" |
| Exatidão | `mínimo ≤ recuperação ≤ máximo` da faixa da tabela (limites inclusivos) | "Recuperação de {rec}% fora da faixa {min}–{max}%" |
| Coerência com a estimativa | `nível fortificado ≥ LQ estimado (10 × s)` | "Nível fortificado abaixo do LQ estimado de {lq_est} {unidade}" |
| Faixa da curva (só quando o método tem Linearidade) | `nível fortificado ≥ menor nível da curva` | "Nível fortificado abaixo da faixa da curva analítica ({menor nível} {unidade da curva})" |

Na comparação com a curva, os números são comparados diretamente, como faz o FORLAB: o primeiro ponto da curva (25 µg/L) corresponde ao LQ de 25 µg/kg. Se o método não tem Linearidade, esse critério aparece como "não avaliado (método sem Linearidade)" e não reprova.

**Resultado:**
- **"LQ confirmado em {nível fortificado} {unidade}"**: todos os critérios aplicáveis são atendidos. **O LQ adotado é o nível fortificado.**
- Quando o LQ estimado é menor que o nível fortificado, a tela acrescenta: "LQ estimado ({lq_est} {unidade}) menor que o nível confirmado; adotado o nível experimentalmente confirmado". Essa é a regra do PDF p. 32 ("adota-se o primeiro ponto, desde que confirmado").
- **"LQ não confirmado em {nível fortificado} {unidade}"**: algum critério falhou. A tela lista os critérios que falharam.

Se o nível fortificado for maior que o menor nível da curva, a tela mostra o menor nível como informação: o LQ poderia ser confirmado mais abaixo.

## 6. O que a tela mostra

- Tabela de repetições.
- Resumo com média, DP, CV, recuperação e LQ estimado (10 × s), ao lado dos critérios configurados e do resultado de cada um.
- Resultado: LQ adotado, ou não confirmado, com os motivos.
- Sem gráfico, como no Excel.

## 7. Exemplo de referência (teste de aceitação)

**Entradas:** unidade µg/kg, nível fortificado 25 (faixa da tabela: 70 a 110%), CV máximo 21%. Menor nível da Linearidade: 25.

O FORLAB tem só **6** repetições, e a tela vai exigir 7. Este exemplo serve para testar o **cálculo** no backend (util e service), não o lançamento pela tela. Para um teste pela tela, peça ao laboratório um conjunto com 7 repetições.

| Repetição | I | II | III | IV | V | VI |
|---|---|---|---|---|---|---|
| Resultado | 28.2 | 28 | 24.4 | 27.9 | 28 | 25.7 |

**Saídas esperadas:**

| Grandeza | Valor |
|---|---|
| Média | 27.03333333333333 |
| Desvio padrão | 1.593319386270897 |
| CV (%) | 5.893906484355969 → atende (≤ 21) |
| Recuperação (%) | 108.13333333333333 → atende (70–110) |
| LQ estimado (10 × s) | 15.93319386270897 → nível fortificado 25 ≥ 15,93 |
| Faixa da curva | 25 ≥ 25 → atende |
| Resultado | LQ confirmado em 25 µg/kg; LQ estimado menor que o nível confirmado |

Esse resultado coincide com a conclusão do FORLAB: "O LQ calculado confirmado em 25 ug/Kg, primeiro ponto da curva."

## 8. Diferenças em relação ao Excel (intencionais)

| Item | Excel FORLAB385 | Sistema | Motivo |
|---|---|---|---|
| LQ final | Digitado (`D27`) | Calculado pela regra de confirmação | Decisão do usuário; PDF p. 32 |
| LQ = 10 × DP | Não calculado | Calculado | PDF 9.3 |
| Recuperação | Não calculada na aba LQ (só em Exatidão, com dados digitados de novo) | Calculada na própria ferramenta | Critério declarado e não aplicado |
| CV máximo e faixa de recuperação | Só texto, sem comparação | Comparados, com conclusão | Idem |
| Faixa de recuperação | Texto fixo "60 - 115%" | Tabela do PDF 6.4 pelo nível fortificado (70–110% para 25 µg/kg) | Decisão do usuário: prevalece o PDF |
| Operador do CV | Rótulo "CV < " | `CV ≤ CV máximo` | Planejamento do FORLAB ("CV ≤ 21 %") |
| Repetições | Fixo em 6 | Configurável de 7 a 15, padrão 7 | PDF 9.1 e decisão do usuário |
| Nível abaixo da curva | Não verificado | Reprova | Decisão do usuário |
| Fortificação | Duplicada (`D9` e `D11`) e não usada em fórmulas | Um único campo, usado na recuperação | Duplicidade no Excel |

## 9. Fora do escopo desta versão

- Limite de detecção (não existe no Excel nem no PDF).
- LQ pela curva (`10 × Sy/x / inclinação`) ou pelo branco (`média + 10 s`).
- Reaproveitar automaticamente o nível baixo da Repetitividade ou de uma futura Exatidão/Recuperação do M1.
- Teste de outliers (Grubbs) nas repetições. No Excel, ele fica nas linhas ocultas da aba Repetitividade, com outros dados.
- CV máximo automático por faixa de concentração. Nesta versão, o CV máximo é configurado por método.

## 10. Encaixe no sistema (proposta para os agents)

- Flag `fm_lq` no `M1Metodo`; prefixo `m1_lq_`; programa `m1_limite-quantificacao`; rótulo "Limite de Quantificação".
- Não depende de outra ferramenta. Se o método tiver Linearidade, a ferramenta lê o menor nível só para o aviso e a informação.
- Persistir as repetições e os resultados. Auditoria com `gerar_log`. Seção própria no Relatório do Método – Validação. Página na wiki.

## 11. Pontos resolvidos

1. **Textos das mensagens** das seções 5 e 6: aprovados (25/11/2026).
