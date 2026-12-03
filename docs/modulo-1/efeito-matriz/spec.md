# SPEC — Efeito Matriz (Módulo 1 · Validação)

**Comportamento (o quê e por quê):** [intent.md](intent.md). **Pré-requisito:** [SPEC da Linearidade](../linearidade/spec.md). Esta SPEC usa as tabelas `m1_lin_*` e o util `regressao_linear_util.py` definidos lá. As tasks daqui só começam depois que a Linearidade estiver no banco e no backend.

**Decisões que valem para esta SPEC (25/11/2026):**
- Em caso de divergência, prevalece o PDF. A curva em matriz é avaliada por R², Cochran e Durbin-Watson.
- Faixas de Kmellár contínuas.
- **Subferramenta única.**
- A curva em solvente é a da Linearidade do mesmo método.
- Desligar a Linearidade com o Efeito Matriz ativo é bloqueado.
- Itens extras do PDF ficam fora desta versão.

**Molde de código:** Material de Referência → Erro Relativo do M1 (mesmos arquivos citados na SPEC da Linearidade).

---

## 1. Nomes

| Item | Valor |
|---|---|
| Ferramenta (rótulo) | Efeito Matriz |
| Subferramenta única (rótulo) | Comparação de Inclinações |
| Flag no método | `M1Metodo.fm_efe_mat` |
| Flag da subferramenta | `M1EfeMatConfig.comparacao_inclinacoes` |
| Abreviação | `efe_mat` / `efe_mat_incl` |
| Programa (permissão) | `m1_efeito-matriz`, com nome "Efeito Matriz - Validação" |
| Rotas | `/m1-efe-mat-incl-config/{config_id}` e `/m1-efe-mat-incl/{config_id}` |
| Chaves de navegação e atividade recente | ferramenta `efe_mat`, subferramenta `inclinacao` |

## 2. Banco de dados (agent `database`)

### 2.1 Models (`app/db/models.py`)

**`M1Metodo`** recebe a coluna nova `fm_efe_mat = Column(Boolean, default=False, nullable=False)`, com `server_default false`, e a relação `efe_mat_config` (1:1, cascade, `uselist=False`).

**`M1EfeMatConfig`** (`m1_efe_mat_config`):

| Coluna | Tipo | Regra |
|---|---|---|
| id | Integer PK | |
| metodo_id | FK `m1_metodo.id` | NOT NULL, **unique** |
| comparacao_inclinacoes | Boolean | NOT NULL, default False |

**`M1EfeMatInclConfig`** (`m1_efe_mat_incl_config`):

| Coluna | Tipo | Regra / padrão |
|---|---|---|
| id | Integer PK | |
| efe_mat_config_id | FK `m1_efe_mat_config.id` | NOT NULL, **unique** |
| usuario_id | FK `admin_usuario.id` | NULL (responsável pelos lançamentos) |
| preparo_curva | String(30) | NULL. Valores: `extrato_branco` ("Extrato de amostra branca fortificado após a extração") ou `fortificada_antes` ("Amostra fortificada antes da extração"). CHECK nomeada `ck_m1_efe_mat_incl_config_preparo_curva`. |
| *Resultado (recalculado a cada gravação e a cada mudança da Linearidade):* | | |
| completo | Boolean | NOT NULL, default False (Linearidade completa **e** grade da matriz completa) |
| inclinacao_solvente | Float | NULL (cópia da inclinação da Linearidade no momento do cálculo) |
| curva_solvente_linear | Boolean | NULL (cópia de `M1LinCurvaConfig.linear`) |
| inclinacao_matriz, intercepto_matriz, r2_matriz | Float | NULL |
| cochran_c_matriz, cochran_critico_matriz, cochran_nivel_max_matriz | Float | NULL |
| durbin_watson_matriz | Float | NULL |
| atende_r2_matriz, atende_cochran_matriz, atende_dw_matriz, curva_matriz_linear | Boolean | NULL |
| efeito_matriz_pct | Float | NULL |
| classificacao | String(30) | NULL: `forte_supressao`, `supressao_moderada`, `desprezivel`, `realce_moderado` ou `forte_realce` |
| resultado | String(20) | NULL: `sem_efeito`, `com_efeito` ou `inconclusivo` |

**`M1EfeMatIncl`** (`m1_efe_mat_incl`): um sinal na matriz por nível × replicata.

| Coluna | Tipo | Regra |
|---|---|---|
| id | Integer PK | |
| efe_mat_incl_config_id | FK | NOT NULL, `ondelete CASCADE` |
| nivel | Integer | NOT NULL (mesmo índice de `m1_lin_curva_nivel.nivel`) |
| replicata | Integer | NOT NULL |
| sinal | Float | NULL |
| data | DateTime | NULL |

Constraint: `uq_m1_efe_mat_incl_config_nivel_replicata`.

A concentração **não é gravada** aqui. Ela vem sempre de `m1_lin_curva_nivel` pelo `nivel`, para nunca divergir da Linearidade.

### 2.2 Migration

- Uma migration encadeada **depois** da migration da Linearidade. Ela deve:
  - adicionar `m1_metodo.fm_efe_mat` com `server_default false`;
  - criar as 3 tabelas;
  - criar a CHECK de `preparo_curva`;
  - ter `downgrade` simétrico.

## 3. Backend (agent `backend`)

### 3.1 Util: `app/utils/efeito_matriz_util.py` (novo)

Reaproveita `regressao_linear_util.py` (`regressao_linear`, `cochran`, `durbin_watson`).

```python
EM_LIMITE_DESPREZIVEL = 20.0   # |EM| <= 20 -> desprezivel
EM_LIMITE_MODERADO = 50.0      # 20 < |EM| <= 50 -> moderado; > 50 -> forte
```

| Função | Regra |
|---|---|
| `calcular_efeito_matriz(incl_solvente, incl_matriz)` | `(incl_matriz − incl_solvente) / incl_solvente × 100` |
| `classificar_efeito_matriz(em)` | Usa a tabela de Kmellár do intent, seção 6: `EM < −50` → forte_supressao; `−50 ≤ EM < −20` → supressao_moderada; `−20 ≤ EM ≤ 20` → desprezivel; `20 < EM ≤ 50` → realce_moderado; `EM > 50` → forte_realce |
| `avaliar_efeito_matriz(concentracoes, sinais_matriz_por_nivel, r2_minimo, solvente: AvaliacaoCurva)` | Avalia a curva em matriz com os mesmos critérios e operadores da Linearidade (R² ≥ mínimo, C ≤ C_crít, 1 ≤ DW ≤ 3), calcula o EM e a classificação, e decide o `resultado`: `inconclusivo` se alguma das curvas não for linear; `sem_efeito` se as duas forem lineares e a classificação for `desprezivel`; `com_efeito` nos demais casos. Também monta as mensagens e a conclusão com os textos aprovados no intent, seção 6. |

Os rótulos de exibição de `classificacao` ("Forte supressão", "Supressão moderada", "Ausente ou desprezível", "Realce moderado", "Forte realce") ficam como constantes no util e são devolvidos pela API já prontos.

### 3.2 Schemes: `app/db/schemes/validacao/m1_efe_mat_incl_schemes.py`

- `EfeMatInclConfigPublic` / `EfeMatInclConfigUpdate`: `usuario_id` e `preparo_curva` (`Literal["extrato_branco", "fortificada_antes"] | None`).
- `EfeMatInclUpdate { niveis: list[EfeMatInclNivelIn] }`, com `EfeMatInclNivelIn { nivel: int; sinais: list[float | None] }`.
- `EfeMatInclNivelPublic { nivel, concentracao, sinais_solvente: list[float | None], sinais_matriz: list[float | None] }`.
- `EfeMatCurvaResumoPublic { inclinacao, intercepto, r2, cochran_c, cochran_critico, cochran_nivel_max, durbin_watson, atende_r2, atende_cochran, atende_dw, linear }`. É usado duas vezes: solvente e matriz.
- `EfeMatInclResultadoPublic { completo, efeito_matriz_pct, classificacao, classificacao_label, resultado, conclusao, mensagens, solvente: EfeMatCurvaResumoPublic, matriz: EfeMatCurvaResumoPublic }`.
- `EfeMatInclPublic`:
  - `config_id`, `usuario_id`, `preparo_curva`;
  - `linearidade_completa: bool`, `unidade_concentracao`, `quantidade_niveis`, `quantidade_replicatas` (vindos da Linearidade);
  - `niveis`, `resultado`.

Em `m1_metodo_schemes.py`:
- `EfeMatConfigBase { comparacao_inclinacoes: bool }` e `EfeMatConfigPublic { id, comparacao_inclinacoes, incl_config }`.
- `fm_efe_mat` e `efe_mat_config` em Base, Create, Update e Public.
- `FERRAMENTAS_LABELS["fm_efe_mat"] = "Efeito Matriz"` e `_montar_efe_mat_config`.

### 3.3 Services

**`m1_efe_mat_incl_service.py`**
- `carregar_contexto(config, session)`: localiza, pelo método, a `M1LinCurvaConfig` e carrega níveis, sinais em solvente, k, r, `r2_minimo` e unidade. Se a Linearidade não existir ou não estiver completa, `linearidade_completa = False`.
- `aplicar_lancamentos(config, data, session, usuario_logado, programa)`: substitui os sinais na matriz, chama `recalcular` e registra `gerar_log` com antes e depois.
- `recalcular(config, session)`:
  - avalia quando a Linearidade e a matriz estão completas;
  - caso contrário, grava `completo = False` e zera o resultado.
- `redimensionar(config, k, r, session)`: apaga as linhas com `nivel > k` ou `replicata > r`.
- `recalcular_por_metodo(metodo_id, session, usuario_logado, programa)`: se o método tem o Efeito Matriz com a subconfig, chama `redimensionar` e `recalcular` e audita o que for apagado. **Os services da Linearidade chamam esta função** no fim de `aplicar_lancamentos` e de `aplicar_config`, na mesma transação.
- `build_response(config, session) -> EfeMatInclPublic`.

**`m1_efe_mat_incl_config_service.py`:** `aplicar_config(...)` aplica `usuario_id` e `preparo_curva` e audita. Não recalcula, porque esses campos não entram no cálculo.

**`m1_metodo_service.py`:** `_criar_efe_mat_config` e `_sincronizar_efe_mat_config`, no padrão de cascata das outras ferramentas, ligados em `criar_metodo` e `atualizar_metodo`. A sincronização do Efeito Matriz roda **depois** da sincronização da Linearidade.

### 3.4 Routes

**`m1_efe_mat_incl_config_routes.py`** e **`m1_efe_mat_incl_routes.py`:** mesmo padrão e camadas da SPEC da Linearidade, seção 3.4:
- tenant 404 → vínculo com o método 403 → `validar_permissao_programa(usuario_logado, "m1_efeito-matriz")` antes do service;
- lançamento só para o criador, o responsável ou ADMIN/SUPORTE.

**Validações na route (400):**
- `preparo_curva` dentro dos dois valores, ou NULL.
- Lançamentos:
  - recusa com "Conclua a configuração da Linearidade deste método antes de lançar o efeito matriz." quando a Linearidade não tem a config da curva;
  - quantidade de níveis igual ao k da Linearidade, e cada `sinais` com tamanho r;
  - números > 0;
  - `None` aceito.

O GET funciona mesmo com a Linearidade incompleta: devolve `linearidade_completa = false`, e a tela mostra o aviso.

**Regras de dependência em `m1_metodo_routes.py`** (validação da route, antes do service, no create e no update, com o estado efetivo):
1. `fm_efe_mat` com `comparacao_inclinacoes` exige `fm_linearidade` com `curva_analitica`. Caso contrário, 400: "O Efeito Matriz exige a Linearidade (Curva Analítica) ativa no método."
2. No update, desligar `fm_linearidade` ou `curva_analitica` enquanto `fm_efe_mat` continua ligado → 400: "Desative o Efeito Matriz antes de desativar a Linearidade." Desligar os dois no mesmo payload é permitido.

Também:
- `FERRAMENTAS["efe_mat"] = {label: "Efeito Matriz", flag: "fm_efe_mat", config: M1EfeMatConfig, subs: {"inclinacao": ("Comparação de Inclinações", "comparacao_inclinacoes")}}`.
- `SUBFERRAMENTAS_POR_FERRAMENTA["fm_efe_mat"]` com `campos: ("comparacao_inclinacoes",)`.
- Registrar os 2 routers em `app/main.py`.
- Programa em `startup_programas.py`: `AdminPrograma(nome="Efeito Matriz - Validação", descricao="Permissão para acessar e configurar a ferramenta Efeito Matriz do módulo de Validação", prefixo="m1_efeito-matriz")`.

**Permissão de leitura dos dados de solvente:** o endpoint do Efeito Matriz devolve os sinais em solvente da Linearidade a quem tem só `m1_efeito-matriz`, sem exigir `m1_linearidade`. Os dados são do mesmo método, ao qual o usuário já tem vínculo, e são só leitura. A Linearidade continua editável apenas pela própria rota.

Rodar `revisar-permissoes`, `contrato-api` e `ruff check`.

## 4. Frontend (agent `frontend`)

| Arquivo | Conteúdo |
|---|---|
| `types/validacao/ferramentas/efeito-matriz/config.ts` e `inclinacao.ts` | Espelho dos schemes da seção 3.2 |
| `types/validacao/metodo.ts` | `fm_efe_mat`, `efe_mat_config` |
| `api/validacao/ferramentas/efeito-matriz/inclinacao/config.ts` e `repeticao.ts` | GET e PUT das 2 rotas |
| `pages/Validacao/Ferramentas/EfeitoMatriz/EfeitoMatriz.tsx` | Container |
| `pages/Validacao/Ferramentas/EfeitoMatriz/Inclinacao/EfeMatIncl.tsx` | Tela |
| `ferramentasNavValidacao.ts` | Aba `efe_mat` com a subaba `inclinacao`, **depois** da Linearidade |
| `FerramentasValidacao.tsx` | Renderizar o container |
| `MetodosValidacao.tsx` | Checkbox "Efeito Matriz" e subcheckbox "Comparação de Inclinações", **desabilitados** sem Linearidade + Curva Analítica marcadas, com dica: "Requer Linearidade (Curva Analítica)". Desmarcar a Linearidade com o Efeito Matriz marcado mostra a mesma mensagem do backend e não desmarca. |

**Tela `EfeMatIncl.tsx`:**
1. Card de configuração: preparo da curva em matriz (select) e responsável.
2. Com `linearidade_completa = false`: aviso "Conclua a Linearidade deste método para avaliar o efeito matriz", com um link para a aba Linearidade. A grade fica bloqueada.
3. Grade k × r: a concentração vem da Linearidade, **somente leitura**. Uma coluna por replicata para o sinal na matriz e, ao lado, o sinal em solvente em cinza, somente leitura. Botão "Salvar lançamentos" e aviso de alterações não salvas.
4. Resultado:
   - EM (%) em destaque, com a classificação e a cor: verde para `desprezivel`, âmbar para moderado, vermelho para forte;
   - quadro lado a lado solvente × matriz (inclinação, intercepto, R², Cochran C/C_crít, DW, com a conclusão de cada critério);
   - conclusão geral e a nota do PDF quando `com_efeito`.
5. **Gráfico** (Recharts `ComposedChart`): duas `Scatter`, **Solvente** e **Matriz**, cada uma com a sua `Line` de reta. A legenda mostra a equação e o R² de cada série.
6. Nenhum cálculo no frontend.

Rodar `npm run check`.

## 5. Relatório (agents `reports` + `database`)

- Subrelatório `relatorio_metodo_validacao/efeito_matriz/inclinacao/efeito_matriz_inclinacao.jrxml`, com:
  - preparo da curva;
  - tabela concentração × sinal em solvente × sinal na matriz (join em `m1_lin_curva_nivel` e `m1_lin_curva` pelo `nivel`/`replicata`);
  - quadro solvente × matriz;
  - EM com a classificação;
  - conclusão;
  - gráfico XY com 2 séries de pontos e 2 retas.
- `build_relatorio_metodo_validacao_params`: flag `efe_mat_incl` e `efe_mat_incl_config_id`. A seção vem **depois** da Linearidade. Com `completo = false`, aparece "Lançamentos incompletos".
- Rodar `verificar_jrxml.py`.

## 6. Wiki (agent `wiki`)

- Páginas `wiki/docs/validacao/ferramentas/efeito-matriz/index.md` e `.../efeito-matriz/comparacao-inclinacoes/index.md`, cobrindo:
  - a dependência da Linearidade;
  - a tabela de Kmellár;
  - a regra de que as duas curvas precisam ser lineares;
  - o exemplo;
  - a nota "A presença de efeito matriz não implica necessariamente na inadequação do método".
- Entrada no `nav`. Atualizar `validacao/ferramentas/index.md`, `validacao/metodos/index.md` (dependência no cadastro) e `validacao/relatorio-metodo/index.md`.

## 7. Critérios de aceite

1. Um método com Linearidade completa (exemplo do intent da Linearidade) + Efeito Matriz, lançando a matriz do exemplo do intent do Efeito Matriz (seção 8), deve dar:
   - EM = 13.393898131230891 → "Ausente ou desprezível";
   - R² na matriz ok; DW na matriz ok;
   - Cochran na matriz 0.5841 > 0.5612 → não atende;
   - `resultado = inconclusivo`, com a conclusão "Não é possível concluir: a curva em matriz não atende a homocedasticidade (Cochran)".
2. Trocar um sinal em solvente na **Linearidade** recalcula o Efeito Matriz sem abrir a aba dele: a inclinação no solvente e o EM mudam no GET seguinte.
3. Mudar r de 3 para 2 na Linearidade é recusado (mínimo de 3). Mudar de 4 para 3 apaga a coluna 4 da matriz também.
4. Com a Linearidade incompleta, o GET devolve `linearidade_completa = false`, a tela mostra o aviso e o PUT de lançamentos é aceito, mas `completo` continua `false`.
5. Nas regras do método:
   - criar com Efeito Matriz sem Linearidade → 400;
   - desligar só a Linearidade → 400 com a mensagem;
   - desligar as duas juntas → ok, e as configs e lançamentos das duas são apagados.
6. Nas permissões:
   - sem `m1_efeito-matriz` → 403;
   - outro cliente → 404;
   - sem vínculo com o método → 403;
   - lançamento por quem não é criador, responsável nem ADMIN/SUPORTE → 403.
7. O PDF do relatório traz a seção depois da Linearidade, com o gráfico de 2 séries.
8. Passam: `ruff check`, `npm run check`, `revisar-permissoes`, `contrato-api`, `verificar_jrxml.py`, `verificar_wiki.py` e `cadeia_migrations.py`.

## 8. Ordem de implementação

1. **Bloqueado até:** a migration, os models, o util e os services da Linearidade (SPEC da Linearidade, passos 1 e 2).
2. database: models + migration do Efeito Matriz.
3. backend:
   - `efeito_matriz_util.py`, schemes, services e routes;
   - regras de dependência no método;
   - chamada de `recalcular_por_metodo` nos services da Linearidade;
   - programa e `main.py`.
4. Em paralelo: frontend e reports + database.
5. wiki.

## 9. Riscos e pontos de atenção

- **Acoplamento:** os services da Linearidade passam a chamar o service do Efeito Matriz. Uma falha no recálculo do Efeito Matriz desfaz a gravação da Linearidade, porque estão na mesma transação. É intencional, para nunca ficar um resultado desatualizado, mas precisa de teste manual (critério 2).
- **O resultado diverge do FORLAB no exemplo real:** o Excel conclui "sem efeito matriz", e o sistema conclui "inconclusivo" (Cochran da matriz). Avise o laboratório antes de liberar.
- O valor crítico de Cochran é calculado pela distribuição F. Ele bate com a tabela para (k = 6, r = 3). Vale conferir mais alguns pares (k, r) com a tabela que o laboratório usa.
