# SPEC — Linearidade (Módulo 1 · Validação)

**Comportamento (o quê e por quê):** [intent.md](intent.md). Esta SPEC define o **como**, camada por camada. Fórmulas, critérios, textos e o exemplo de referência estão no intent e não se repetem aqui.

**Decisões que valem para esta SPEC (25/11/2026):**
- Em caso de divergência, prevalece o PDF.
- Níveis de 7 a 12 e replicatas de 3 a 6.
- Erro relativo por nível, ±2/±3, gráfico de resíduos e t do intercepto ficam **fora** desta versão.
- Cada ferramenta tem **uma subferramenta única**, para seguir a regra atual do M1 ("toda ferramenta ativa tem ao menos uma subferramenta").

**Molde de código:** Material de Referência → Erro Relativo do M1:
- `m1_mat_ref_err_rel_routes.py`, `m1_mat_ref_err_rel_config_routes.py`;
- `m1_mat_ref_err_rel_service.py`, `m1_mat_ref_err_rel_config_service.py`;
- `m1_mat_ref_err_rel_schemes.py`;
- `pages/Validacao/Ferramentas/MaterialReferencia/`.

Copie esses arquivos em vez de inventar um padrão novo.

---

## 1. Nomes

| Item | Valor |
|---|---|
| Ferramenta (rótulo) | Linearidade |
| Subferramenta única (rótulo) | Curva Analítica |
| Flag no método | `M1Metodo.fm_linearidade` |
| Flag da subferramenta | `M1LinConfig.curva_analitica` |
| Abreviação | `lin` / `lin_curva` |
| Programa (permissão) | `m1_linearidade`, com nome "Linearidade - Validação" |
| Rotas | `/m1-lin-curva-config/{config_id}` e `/m1-lin-curva/{config_id}` |
| Chaves de navegação e atividade recente | ferramenta `linearidade`, subferramenta `curva` |

## 2. Banco de dados (agent `database`)

### 2.1 Models (`app/db/models.py`)

**`M1Metodo`** recebe a coluna nova `fm_linearidade = Column(Boolean, default=False, nullable=False)`, com `server_default=false()` na migration, e a relação `lin_config` (1:1, `cascade="all, delete-orphan"`, `uselist=False`).

**`M1LinConfig`** (`m1_lin_config`): config da ferramenta.

| Coluna | Tipo | Regra |
|---|---|---|
| id | Integer PK | |
| metodo_id | FK `m1_metodo.id` | NOT NULL, **unique** |
| curva_analitica | Boolean | NOT NULL, default False |

**`M1LinCurvaConfig`** (`m1_lin_curva_config`): config da subferramenta e resultado persistido.

| Coluna | Tipo | Regra / padrão |
|---|---|---|
| id | Integer PK | |
| lin_config_id | FK `m1_lin_config.id` | NOT NULL, **unique** |
| usuario_id | FK `admin_usuario.id` | NULL (responsável pelos lançamentos, como em `M1MatRefErrRelConfig`) |
| unidade_concentracao | String(20) | NOT NULL, default `'µg/L'` |
| quantidade_niveis | Integer | NOT NULL, default 7 |
| quantidade_replicatas | Integer | NOT NULL, default 3 |
| r2_minimo | Float | NOT NULL, default 0.98 |
| concentracao_incerteza | Float | NULL (NULL = usar o menor nível) |
| leituras_amostra | Integer | NOT NULL, default 1 |
| observacao | String(500) | NULL |
| *Resultado (recalculado a cada gravação, lido pela API e pelo relatório):* | | |
| completo | Boolean | NOT NULL, default False (grade inteira preenchida) |
| inclinacao, intercepto, r2, x_medio, sxx, sy_x, s_inclinacao, s_intercepto | Float | NULL |
| cochran_c, cochran_critico | Float | NULL |
| cochran_nivel_max | Float | NULL (concentração do nível de maior variância) |
| durbin_watson | Float | NULL |
| incerteza_curva, concentracao_incerteza_usada | Float | NULL |
| atende_r2, atende_cochran, atende_dw, linear | Boolean | NULL (NULL quando `completo = False`) |

**`M1LinCurvaNivel`** (`m1_lin_curva_nivel`): concentração de cada nível.

| Coluna | Tipo | Regra |
|---|---|---|
| id | Integer PK | |
| lin_curva_config_id | FK | NOT NULL, `ondelete CASCADE` |
| nivel | Integer | NOT NULL (1..k) |
| concentracao | Float | NULL |

Constraint: `uq_m1_lin_curva_nivel_config_nivel (lin_curva_config_id, nivel)`.

**`M1LinCurva`** (`m1_lin_curva`): um sinal por nível × replicata.

| Coluna | Tipo | Regra |
|---|---|---|
| id | Integer PK | |
| lin_curva_config_id | FK | NOT NULL, `ondelete CASCADE` |
| nivel | Integer | NOT NULL |
| replicata | Integer | NOT NULL (1..r) |
| sinal | Float | NULL |
| data | DateTime | NULL (data da gravação, como em `M1MatRefErrRel`) |
| *Derivados por ponto (recalculados; NULL se a grade estiver incompleta):* | | |
| sinal_previsto, residuo, residuo_padronizado, concentracao_calculada | Float | NULL |

Constraint: `uq_m1_lin_curva_config_nivel_replicata (lin_curva_config_id, nivel, replicata)`.

Os derivados por ponto ficam persistidos para o relatório só ler, sem refazer a estatística em SQL.

### 2.2 Migration

- Uma migration (skill `nova-migration`) sobre a head atual. Ela deve:
  - adicionar `m1_metodo.fm_linearidade` com `server_default false`;
  - criar as 4 tabelas com constraints nomeadas;
  - ter `downgrade` simétrico.
- Head atual quando esta SPEC foi escrita: `f4e91b7c2a08`. Confirme com `cadeia_migrations.py`.

## 3. Backend (agent `backend`)

### 3.1 Util de cálculo: `app/utils/regressao_linear_util.py` (novo)

É autoritativo e **compartilhado com o Efeito Matriz**. Sem I/O e sem `raise`. Usa `scipy.stats`, que já está no `requirements.txt`.

```python
LIN_MIN_NIVEIS = 7;  LIN_MAX_NIVEIS = 12
LIN_MIN_REPLICATAS = 3;  LIN_MAX_REPLICATAS = 6
LIN_R2_MINIMO_PADRAO = 0.98   # faixa aceita: 0.90 a 1.00
COCHRAN_ALFA = 0.05
DW_MIN = 1.0;  DW_MAX = 3.0
LIN_MAX_LEITURAS = 10
```

| Função | Entrada | Saída |
|---|---|---|
| `regressao_linear(x, y)` | listas de floats (N ≥ 3) | `ResultadoRegressao` (inclinacao, intercepto, r2, x_medio, sxx, sy_x, s_inclinacao, s_intercepto, previstos, residuos, residuos_padronizados, concentracoes_calculadas) |
| `cochran(grupos, alfa)` | lista de k listas com r sinais | `ResultadoCochran` (c, critico, indice_nivel_max, atende) |
| `cochran_critico(k, r, alfa)` | | `1 / (1 + (k−1) / f.isf(alfa/k, r−1, (k−1)(r−1)))` |
| `durbin_watson(residuos)` | resíduos na ordem nível → replicata | float |
| `incerteza_curva(reg, x0, m, n)` | | float (fórmula do intent, item 16) |
| `avaliar_curva(concentracoes, sinais_por_nivel, r2_minimo, x0, m)` | grade completa | `AvaliacaoCurva` com tudo acima, mais `atende_r2`, `atende_cochran`, `atende_dw`, `linear` e as mensagens |

- Regras exatas: intent, seções 4 e 5. Operadores: `R² ≥ r2_minimo`, `C ≤ C_crít`, `DW_MIN ≤ DW ≤ DW_MAX`.
- As mensagens ficam como constantes no util, com os textos aprovados no intent.
- Desvio padrão dos resíduos: amostral (ddof = 1). Sxx sobre os N pontos.
- Sanidade: `cochran_critico(6, 3, 0.05)` arredondado para 4 casas tem que dar `0.6161`.

### 3.2 Schemes: `app/db/schemes/validacao/m1_lin_curva_schemes.py`

- `LinCurvaConfigPublic` e `LinCurvaConfigUpdate`: campos de config da seção 2.1, sem o resultado; no Update, todos opcionais.
- `LinCurvaNivelIn { nivel: int; concentracao: float | None; sinais: list[float | None] }`.
- `LinCurvaUpdate { niveis: list[LinCurvaNivelIn] }`.
- `LinCurvaPontoPublic` (nivel, replicata, concentracao, sinal, sinal_previsto, residuo, residuo_padronizado, concentracao_calculada).
- `LinCurvaNivelResumoPublic` (nivel, concentracao, media, desvio_padrao, variancia).
- `LinCurvaResultadoPublic` (todos os campos de resultado da seção 2.1, mais `mensagens: list[str]` e `conclusao: str | None`).
- `LinCurvaPublic` (config_id, campos de config, `niveis` (grade), `pontos`, `resumo_niveis`, `resultado`).

Em `m1_metodo_schemes.py`:
- `LinConfigBase { curva_analitica: bool }` e `LinConfigPublic { id, curva_analitica, curva_config: LinCurvaConfigPublic | None }`.
- `fm_linearidade` e `lin_config` em `MetodoBase`, `MetodoCreate`, `MetodoUpdate` e `MetodoPublic`.
- `FERRAMENTAS_LABELS["fm_linearidade"] = "Linearidade"` e `_montar_lin_config`.

### 3.3 Services

**`m1_lin_curva_service.py`**
- `carregar_grade(config, session)`: devolve a grade k × r alinhada à config, com lacunas em `None`.
- `aplicar_lancamentos(config, data, session, usuario_logado, programa)`:
  - substitui níveis e sinais;
  - recalcula com `avaliar_curva` quando a grade está completa e grava o resultado na config e os derivados nos pontos;
  - com a grade incompleta, grava `completo = False` e zera o resultado e os derivados;
  - registra `gerar_log` com antes e depois, como o Erro Relativo.
- `build_response(config, session) -> LinCurvaPublic`.
- `recalcular(config, session)`: usado pelo service de config e, depois, pelo Efeito Matriz.

**`m1_lin_curva_config_service.py`**
- `aplicar_config(config, data, session, usuario_logado, programa)`:
  - aplica os campos;
  - quando k ou r diminuem, **apaga os níveis e pontos que ficaram fora**; quando aumentam, cria as linhas vazias;
  - recalcula e audita.

**Recálculo das ferramentas que dependem da Linearidade:** no fim de `aplicar_lancamentos` e de `aplicar_config`, na mesma transação, chamar:
- `m1_efe_mat_incl_service.recalcular_por_metodo` (ver a [SPEC do Efeito Matriz](../efeito-matriz/spec.md), seção 3.3);
- `m1_lq_fort_service.recalcular_por_metodo` (ver a [SPEC do LQ](../limite-quantificação/spec.md), seção 3.3).

Cada chamada só entra quando a ferramenta correspondente estiver implementada.

**`m1_metodo_service.py`:**
- `_criar_lin_config` e `_sincronizar_lin_config`, no mesmo padrão de `_sincronizar_mat_ref_config`: desligar a ferramenta ou a subferramenta apaga tudo em cascata; marcar cria a subconfig com os padrões.
- Ligar tudo isso em `criar_metodo` e `atualizar_metodo`, e gravar `fm_linearidade`.

### 3.4 Routes

**`m1_lin_curva_config_routes.py`** (GET e PUT `/m1-lin-curva-config/{config_id}`) e **`m1_lin_curva_routes.py`** (GET e PUT `/m1-lin-curva/{config_id}`):
- Decorator completo, docstring e try/except com rollback em todos os ramos (regras do `CLAUDE.md`).
- `_validar_acesso_config` faz config → lin_config → método → tenant do criador (404) → `validar_permissao_metodo` (403), igual ao Erro Relativo.
- `validar_permissao_programa(usuario_logado, "m1_linearidade")` **antes** de qualquer chamada de service.
- PUT de lançamentos: só o criador do método, o responsável (`config.usuario_id`) ou ADMIN/SUPORTE (403 nos outros casos).
- PUT de config: mesma regra de autorização de `m1_mat_ref_err_rel_config_routes.py`.

**Validações na route (400, mensagens em português):**
- `quantidade_niveis` de 7 a 12; `quantidade_replicatas` de 3 a 6; `r2_minimo` de 0,90 a 1,00; `concentracao_incerteza` > 0 ou NULL; `leituras_amostra` de 1 a 10; `unidade_concentracao` não vazia, com até 20 caracteres.
- Lançamentos:
  - quantidade de níveis igual a k, e cada `sinais` com tamanho r;
  - números > 0;
  - concentrações preenchidas **estritamente crescentes**, sem repetição;
  - valores `None` aceitos (salvamento parcial).

**`m1_metodo_routes.py`:**
- `fm_linearidade` no fluxo de update.
- Entrada em `FERRAMENTAS["linearidade"] = {label: "Linearidade", flag: "fm_linearidade", config: M1LinConfig, subs: {"curva": ("Curva Analítica", "curva_analitica")}}`.

**`app/utils/m1_metodo_config_util.py`:** entrada `"fm_linearidade"` em `SUBFERRAMENTAS_POR_FERRAMENTA`, com `campos: ("curva_analitica",)`.

**`app/main.py`:** importar e registrar os 2 routers.

**`app/core/startup_programas.py`:** `AdminPrograma(nome="Linearidade - Validação", descricao="Permissão para acessar e configurar a ferramenta Linearidade do módulo de Validação", prefixo="m1_linearidade")`.

Antes de concluir, rodar `revisar-permissoes` nos 2 routers novos, `contrato-api` e `ruff check`.

## 4. Frontend (agent `frontend`)

| Arquivo | Conteúdo |
|---|---|
| `types/validacao/ferramentas/linearidade/config.ts` | `LinConfigPublic`, `LinCurvaConfigPublic`, `LinCurvaConfigUpdate` |
| `types/validacao/ferramentas/linearidade/curva.ts` | Espelho exato dos schemes da seção 3.2 |
| `types/validacao/metodo.ts` | `fm_linearidade`, `lin_config` |
| `api/validacao/ferramentas/linearidade/curva/config.ts` e `repeticao.ts` | GET e PUT das 2 rotas |
| `constants/` (arquivo do M1) | `LIN_MIN_NIVEIS`, `LIN_MAX_NIVEIS`, `LIN_MIN_REPLICATAS`, `LIN_MAX_REPLICATAS`, `LIN_R2_MINIMO_PADRAO`, espelhados do backend (skill `espelho-calculo`) |
| `pages/Validacao/Ferramentas/Linearidade/Linearidade.tsx` | Container da ferramenta (padrão `MaterialReferencia.tsx`) |
| `pages/Validacao/Ferramentas/Linearidade/CurvaAnalitica/LinCurva.tsx` | Tela da subferramenta |
| `pages/Validacao/Ferramentas/ferramentasNavValidacao.ts` | Aba `linearidade` com a subaba `curva` |
| `pages/Validacao/Ferramentas/FerramentasValidacao.tsx` | Renderizar o container |
| `pages/Validacao/MetodosValidacao.tsx` | Checkbox "Linearidade" e subcheckbox "Curva Analítica" no cadastro e edição do método |

**Tela `LinCurva.tsx`:**
1. Card de configuração: unidade, k, r, R² mínimo, x₀ (vazio = menor nível), m, observação e responsável. Salvar recarrega a grade.
2. Grade k × r: concentração por linha e sinal por célula, com o botão **Salvar lançamentos** abaixo (ANA-18) e o aviso de alterações não salvas ao trocar de aba (ANA-19), como nas outras ferramentas.
3. Com `resultado.completo = false`: "Lance todos os sinais para calcular".
4. Com a grade completa:
   - resumo da regressão e cards dos 3 critérios (componentes de `components/Ferramentas/`);
   - incerteza da curva;
   - conclusão;
   - tabela por ponto e tabela por nível.
5. **Gráfico** (Recharts `ComposedChart`): `Scatter` com os N pontos e `Line` da reta entre o menor e o maior nível, calculada com a inclinação e o intercepto da API. A legenda mostra a equação e o R².
6. Nenhum cálculo estatístico no frontend. Só a validação de formulário (faixas e concentração crescente) espelhando o backend.

Rodar `npm run check`.

## 5. Relatório (agents `reports` + `database`)

- Subrelatório `app/templates/relatorios_jasper/relatorio_metodo_validacao/linearidade/curva_analitica/linearidade_curva_analitica.jrxml`, com:
  - configuração;
  - tabela por ponto (dos derivados persistidos);
  - tabela por nível (`var_samp` e `stddev_samp` no SQL);
  - resumo da regressão;
  - critérios com conclusão;
  - incerteza;
  - gráfico XY com a série de pontos e a série da reta (2 pontos: menor e maior nível).
- `build_relatorio_metodo_validacao_params`: flag `lin_curva` e `lin_curva_config_id`, na mesma regra das outras (flag do método + flag da subferramenta + subconfig existente). A seção só aparece com `completo = true`; se a grade estiver incompleta, aparece o texto "Lançamentos incompletos".
- Rodar `verificar_jrxml.py`. Os `.jasper` continuam no gitignore.

## 6. Wiki (agent `wiki`, por último)

- Páginas novas: `wiki/docs/validacao/ferramentas/linearidade/index.md` (visão geral) e `.../linearidade/curva-analitica/index.md`, no modelo da skill `pagina-wiki`, com critérios, limites, exemplo e capturas de tela pendentes. Entrada no `nav` do `mkdocs.yml`.
- Atualizar `validacao/ferramentas/index.md` e `validacao/relatorio-metodo/index.md`.

## 7. Critérios de aceite

1. Criar um método do M1 com Linearidade → Curva Analítica. A aba aparece. Lançar o exemplo do intent (seção 7) reproduz todos os valores com tolerância relativa de 1e-9 e a conclusão "Linear na faixa de 25 a 2000 µg/L".
2. Salvar a grade incompleta grava os valores, mostra "Lance todos os sinais para calcular" e o relatório mostra "Lançamentos incompletos".
3. Mudar r de 3 para 4 cria a coluna 4 vazia e o resultado fica incompleto. Voltar para 3 apaga a coluna 4 e recalcula.
4. Os pedidos abaixo devem ser recusados:
   - k = 6 → 400;
   - concentrações fora de ordem → 400;
   - sinal ≤ 0 → 400;
   - usuário sem `m1_linearidade` → 403;
   - usuário de outro cliente → 404;
   - usuário sem vínculo com o método → 403;
   - usuário com vínculo que não é criador, responsável nem ADMIN/SUPORTE, ao lançar → 403.
5. Desmarcar Linearidade no método apaga a config e os lançamentos. Se o Efeito Matriz estiver ativo, recusa (ver a SPEC do Efeito Matriz).
6. O PDF do Relatório do Método – Validação traz a seção com o gráfico.
7. Passam: `ruff check`, `npm run check`, `revisar-permissoes`, `contrato-api`, `espelho-calculo`, `verificar_jrxml.py`, `verificar_wiki.py` e `cadeia_migrations.py`.

## 8. Ordem de implementação

1. database: models + migration.
2. backend: util, schemes, services, routes, método, programa e `main.py`.
3. Em paralelo: frontend e reports + database (consultas).
4. wiki.
