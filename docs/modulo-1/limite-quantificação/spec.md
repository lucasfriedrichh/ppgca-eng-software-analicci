# SPEC — Limite de Quantificação (Módulo 1 · Validação)

**Comportamento (o quê e por quê):** [intent.md](intent.md). Esta SPEC define o **como**, camada por camada. Fórmulas, critérios, a tabela de recuperação e os textos estão no intent e não se repetem aqui.

**Dependência:** a ferramenta é **independente**. Só lê, quando existir, o menor nível da [Linearidade](../linearidade/spec.md) do mesmo método, para o critério "faixa da curva". Ela pode ser implementada em paralelo à Linearidade. Só o recálculo automático (seção 3.3) precisa que a Linearidade já exista.

**Decisões que valem para esta SPEC (25/11/2026):**
- Em caso de divergência, prevalece o PDF.
- A recuperação segue a tabela do PDF 6.4, escolhida pelo nível fortificado.
- Nível fortificado abaixo do menor nível da curva **reprova**.
- Mínimo de 7 repetições.
- Textos das mensagens aprovados.
- **Subferramenta única**, como na Linearidade e no Efeito Matriz.

**Molde de código:** Material de Referência → Erro Relativo do M1 (mesmos arquivos citados na SPEC da Linearidade). É o mais parecido: uma coluna de repetições e um resumo.

---

## 1. Nomes

| Item | Valor |
|---|---|
| Ferramenta (rótulo) | Limite de Quantificação |
| Subferramenta única (rótulo) | Confirmação por Fortificação |
| Flag no método | `M1Metodo.fm_lq` |
| Flag da subferramenta | `M1LqConfig.confirmacao_fortificacao` |
| Abreviação | `lq` / `lq_fort` |
| Programa (permissão) | `m1_limite-quantificacao`, com nome "Limite de Quantificação - Validação" |
| Rotas | `/m1-lq-fort-config/{config_id}` e `/m1-lq-fort/{config_id}` |
| Chaves de navegação e atividade recente | ferramenta `lq`, subferramenta `fortificacao` |

## 2. Banco de dados (agent `database`)

### 2.1 Models (`app/db/models.py`)

**`M1Metodo`** recebe a coluna nova `fm_lq = Column(Boolean, default=False, nullable=False)`, com `server_default false`, e a relação `lq_config` (1:1, cascade, `uselist=False`).

**`M1LqConfig`** (`m1_lq_config`):

| Coluna | Tipo | Regra |
|---|---|---|
| id | Integer PK | |
| metodo_id | FK `m1_metodo.id` | NOT NULL, **unique** |
| confirmacao_fortificacao | Boolean | NOT NULL, default False |

**`M1LqFortConfig`** (`m1_lq_fort_config`):

| Coluna | Tipo | Regra / padrão |
|---|---|---|
| id | Integer PK | |
| lq_config_id | FK `m1_lq_config.id` | NOT NULL, **unique** |
| usuario_id | FK `admin_usuario.id` | NULL (responsável pelos lançamentos) |
| unidade | String(10) | NOT NULL, default `'µg/kg'`. CHECK `ck_m1_lq_fort_config_unidade` em (`'µg/kg'`, `'ng/g'`, `'mg/kg'`). |
| nivel_fortificado | Float | NULL (obrigatório para calcular) |
| quantidade_repeticoes | Integer | NOT NULL, default 7 |
| cv_maximo | Float | NOT NULL, default 21 |
| *Resultado (recalculado a cada gravação e a cada mudança relevante da Linearidade):* | | |
| completo | Boolean | NOT NULL, default False (nível fortificado + n repetições preenchidos) |
| media, desvio_padrao, cv_percent, recuperacao_percent, lq_estimado | Float | NULL |
| recuperacao_min, recuperacao_max | Float | NULL (faixa da tabela aplicada) |
| menor_nivel_curva | Float | NULL (lido da Linearidade no momento do cálculo) |
| atende_cv, atende_recuperacao, atende_estimativa | Boolean | NULL |
| atende_faixa_curva | Boolean | NULL. NULL quando o critério "não se aplica" (método sem Linearidade). |
| confirmado | Boolean | NULL |
| lq_adotado | Float | NULL (= `nivel_fortificado` quando `confirmado`) |

**`M1LqFort`** (`m1_lq_fort`): uma linha por repetição.

| Coluna | Tipo | Regra |
|---|---|---|
| id | Integer PK | |
| lq_fort_config_id | FK | NOT NULL, `ondelete CASCADE` |
| repeticao | Integer | NOT NULL (1..n) |
| valor | Float | NULL |
| data | DateTime | NULL |

Constraint: `uq_m1_lq_fort_config_repeticao`.

### 2.2 Migration

- Uma migration (skill `nova-migration`). Ela deve:
  - adicionar `m1_metodo.fm_lq` com `server_default false`;
  - criar as 3 tabelas e a CHECK de unidade;
  - ter `downgrade` simétrico.
- Não depende da migration da Linearidade. Se as duas forem criadas na mesma leva, encadeie em sequência para manter uma head única (confira com `cadeia_migrations.py`).

## 3. Backend (agent `backend`)

### 3.1 Util: `app/utils/limite_quantificacao_util.py` (novo)

Sem I/O e sem `raise`.

```python
LQ_MIN_REPETICOES = 7;  LQ_MAX_REPETICOES = 15;  LQ_REPETICOES_PADRAO = 7
LQ_CV_MAXIMO_PADRAO = 21.0
LQ_FATOR_DESVIO = 10          # LQ estimado = 10 x s (PDF 9.3)
LQ_UNIDADES = {"µg/kg": 1.0, "ng/g": 1.0, "mg/kg": 1000.0}   # fator para µg/kg
# PDF 6.4 ("DOC-CGCRE-008"): (limite superior em µg/kg inclusivo, rec. mín., rec. máx.)
LQ_FAIXAS_RECUPERACAO = ((1.0, 50.0, 120.0), (10.0, 60.0, 120.0), (100.0, 70.0, 110.0), (inf, 80.0, 110.0))
```

| Função | Regra |
|---|---|
| `para_ug_kg(valor, unidade)` | `valor × LQ_UNIDADES[unidade]` |
| `faixa_recuperacao(nivel_ug_kg)` | Primeira faixa com `nivel_ug_kg ≤ limite`, ou seja: ≤ 1 → 50–120; > 1 até 10 → 60–120; > 10 até 100 → 70–110; > 100 → 80–110 |
| `avaliar_lq(valores, nivel_fortificado, unidade, cv_maximo, menor_nivel_curva, linearidade_ativa)` | Faz os cálculos e aplica os critérios do intent (seções 4 e 5). Devolve um `ResultadoLq` com os campos de resultado da seção 2.1, mais `mensagens` e `conclusao`. |

Regras exatas de `avaliar_lq`:
- Média, DP **amostral** (n − 1), `CV = s / x̄ × 100`, `recuperação = x̄ / nível × 100`, `LQ estimado = 10 × s`.
- Se `x̄ = 0`, o CV não é calculável: `cv_percent = None` e `atende_cv = False`, com a mensagem "CV não calculável (média igual a zero)".
- `atende_cv`: `CV ≤ cv_maximo`.
- `atende_recuperacao`: `min ≤ recuperação ≤ max`, com a faixa da tabela para `para_ug_kg(nível)`.
- `atende_estimativa`: `nível_fortificado ≥ LQ estimado`, na mesma unidade.
- `atende_faixa_curva`:
  - `linearidade_ativa = False` → `None` ("não avaliado (método sem Linearidade)"), e não reprova;
  - Linearidade ativa, mas sem todas as concentrações lançadas → `False`, com a mensagem "Lance as concentrações da Linearidade para avaliar a faixa da curva". **Reprova** até a Linearidade ser preenchida.
  - Caso contrário: `para_ug_kg(nível_fortificado) ≥ menor_nivel_curva`. Veja a premissa na seção 7.
- `confirmado` = todos os critérios aplicáveis atendidos; `lq_adotado = nível_fortificado` se confirmado, senão `None`.
- Mensagens extras do intent: "LQ estimado menor que o nível confirmado; adotado o nível experimentalmente confirmado" e a informação do menor nível quando o nível fortificado é maior que ele.

As mensagens ficam como constantes no util.

### 3.2 Schemes: `app/db/schemes/validacao/m1_lq_fort_schemes.py`

- `LqFortConfigPublic` / `LqFortConfigUpdate`: `usuario_id`, `unidade` (`Literal["µg/kg", "ng/g", "mg/kg"]`), `nivel_fortificado`, `quantidade_repeticoes`, `cv_maximo`.
- `LqFortUpdate { valores: list[float | None] }`, igual a `MatRefErrRelUpdate`.
- `LqFortValorPublic { repeticao, valor }`.
- `LqFortResultadoPublic`: todos os campos de resultado da seção 2.1, mais `linearidade_ativa: bool`, `mensagens: list[str]` e `conclusao: str | None`.
- `LqFortPublic { config_id, usuario_id, unidade, nivel_fortificado, quantidade_repeticoes, cv_maximo, valores, resultado }`.

Em `m1_metodo_schemes.py`:
- `LqConfigBase { confirmacao_fortificacao: bool }` e `LqConfigPublic { id, confirmacao_fortificacao, fort_config }`.
- `fm_lq` e `lq_config` em Base, Create, Update e Public.
- `FERRAMENTAS_LABELS["fm_lq"] = "Limite de Quantificação"` e `_montar_lq_config`.

### 3.3 Services

**`m1_lq_fort_service.py`**
- `carregar_valores(config, session)`: valores alinhados a n, com lacunas em `None` (como no Erro Relativo).
- `carregar_menor_nivel_curva(metodo_id, session) -> tuple[bool, float | None]`:
  - devolve `(linearidade_ativa, menor_nivel)`;
  - `linearidade_ativa` vale quando o método tem `fm_linearidade` com a subconfig da Curva Analítica;
  - `menor_nivel` é o mínimo das concentrações de `m1_lin_curva_nivel`, ou `None` se alguma das k concentrações estiver vazia.
- `aplicar_lancamentos(config, data, session, usuario_logado, programa)`: substitui os valores, chama `recalcular` e registra `gerar_log` com antes e depois.
- `recalcular(config, session)`:
  - com a config completa, chama `avaliar_lq` e grava o resultado;
  - senão, grava `completo = False` e zera o resultado.
- `recalcular_por_metodo(metodo_id, session)`: se o método tem LQ com a subconfig, chama `recalcular`.

  **Quem chama:**
  - os services da Linearidade (`aplicar_lancamentos` e `aplicar_config` da Curva Analítica), na mesma transação, junto com o recálculo do Efeito Matriz;
  - `atualizar_metodo`, depois de sincronizar as configs, porque ligar ou desligar a Linearidade muda `atende_faixa_curva`.

  Enquanto a Linearidade não estiver implementada, só a chamada em `atualizar_metodo` existe, e `carregar_menor_nivel_curva` devolve `(False, None)`.
- `build_response(config, session) -> LqFortPublic`.

**`m1_lq_fort_config_service.py`:** `aplicar_config(...)`:
- aplica os campos;
- quando n diminui, **apaga as repetições acima de n**; quando aumenta, cria as linhas vazias;
- recalcula e audita.

**`m1_metodo_service.py`:** `_criar_lq_config` e `_sincronizar_lq_config`, no padrão de cascata, ligados em `criar_metodo` e `atualizar_metodo`.

### 3.4 Routes

**`m1_lq_fort_config_routes.py`** e **`m1_lq_fort_routes.py`:** mesmo padrão e camadas da SPEC da Linearidade, seção 3.4:
- tenant 404 → vínculo com o método 403 → `validar_permissao_programa(usuario_logado, "m1_limite-quantificacao")` antes do service;
- lançamento só para o criador, o responsável ou ADMIN/SUPORTE.

**Validações na route (400):**
- `unidade` entre as 3 opções; `nivel_fortificado` > 0; `quantidade_repeticoes` de 7 a 15; `cv_maximo` > 0 e ≤ 100.
- Lançamentos: lista com exatamente n posições; valores ≥ 0 ou `None`.

Também:
- `FERRAMENTAS["lq"] = {label: "Limite de Quantificação", flag: "fm_lq", config: M1LqConfig, subs: {"fortificacao": ("Confirmação por Fortificação", "confirmacao_fortificacao")}}`.
- `SUBFERRAMENTAS_POR_FERRAMENTA["fm_lq"]` com `campos: ("confirmacao_fortificacao",)`.
- Registrar os 2 routers em `app/main.py`.
- Programa em `startup_programas.py`: `AdminPrograma(nome="Limite de Quantificação - Validação", descricao="Permissão para acessar e configurar a ferramenta Limite de Quantificação do módulo de Validação", prefixo="m1_limite-quantificacao")`.
- Não há regra de dependência no cadastro do método: o LQ pode existir sem a Linearidade.

**Permissão de leitura do menor nível:** o LQ lê o menor nível da curva para quem tem só `m1_limite-quantificacao`. É um único número do mesmo método, só para leitura, no mesmo raciocínio da SPEC do Efeito Matriz.

Rodar `revisar-permissoes`, `contrato-api` e `ruff check`.

## 4. Frontend (agent `frontend`)

| Arquivo | Conteúdo |
|---|---|
| `types/validacao/ferramentas/limite-quantificacao/config.ts` e `fortificacao.ts` | Espelho dos schemes da seção 3.2 |
| `types/validacao/metodo.ts` | `fm_lq`, `lq_config` |
| `api/validacao/ferramentas/limite-quantificacao/fortificacao/config.ts` e `repeticao.ts` | GET e PUT das 2 rotas |
| `constants/` (arquivo do M1) | `LQ_MIN_REPETICOES`, `LQ_MAX_REPETICOES`, `LQ_REPETICOES_PADRAO`, `LQ_CV_MAXIMO_PADRAO`, `LQ_UNIDADES` (só as chaves), espelhados (skill `espelho-calculo`) |
| `pages/Validacao/Ferramentas/LimiteQuantificacao/LimiteQuantificacao.tsx` | Container |
| `pages/Validacao/Ferramentas/LimiteQuantificacao/Fortificacao/LqFort.tsx` | Tela |
| `ferramentasNavValidacao.ts` | Aba `lq` com a subaba `fortificacao` |
| `FerramentasValidacao.tsx` | Renderizar o container |
| `MetodosValidacao.tsx` | Checkbox "Limite de Quantificação" e subcheckbox "Confirmação por Fortificação" |

**Tela `LqFort.tsx`:**
1. Card de configuração: unidade (select), nível fortificado, n, CV máximo e responsável. Abaixo do nível, a **faixa de recuperação aplicada** (`recuperacao_min`–`recuperacao_max`, vinda da API depois de salvar).
2. Tabela de repetições I…n, com o botão "Salvar lançamentos" e o aviso de alterações não salvas.
3. Com `completo = false`: "Preencha o nível fortificado e todas as repetições para calcular".
4. Resultado:
   - resumo com média, DP, CV, recuperação e LQ estimado;
   - quadro com os 4 critérios: valor, limite e "atende / não atende / não avaliado";
   - conclusão: "LQ confirmado em X" ou "LQ não confirmado em X", com os motivos e as mensagens informativas;
   - o menor nível da curva, quando houver.
5. Sem gráfico. Nenhum cálculo no frontend; a faixa de recuperação vem sempre da API.

Rodar `npm run check`.

## 5. Relatório (agents `reports` + `database`)

- Subrelatório `relatorio_metodo_validacao/limite_quantificacao/fortificacao/limite_quantificacao_fortificacao.jrxml`, com:
  - configuração (unidade, nível, n, CV máximo, faixa de recuperação aplicada);
  - tabela de repetições;
  - resumo;
  - critérios;
  - conclusão com o LQ adotado.
- `build_relatorio_metodo_validacao_params`: flag `lq_fort` e `lq_fort_config_id`. A seção vem depois do Efeito Matriz. Com `completo = false`, aparece "Lançamentos incompletos".
- Rodar `verificar_jrxml.py`.

## 6. Wiki (agent `wiki`)

- Páginas `wiki/docs/validacao/ferramentas/limite-quantificacao/index.md` e `.../limite-quantificacao/confirmacao-fortificacao/index.md`, cobrindo:
  - o fluxo estimar → confirmar;
  - a tabela de recuperação do PDF 6.4;
  - o critério da faixa da curva;
  - o mínimo de 7 repetições;
  - os exemplos.
- Entrada no `nav`. Atualizar `validacao/ferramentas/index.md` e `validacao/relatorio-metodo/index.md`.
- Na página do Branco (M2), acrescentar um link para a página do LQ, porque o critério do Branco é 1/4 do LQ.

## 7. Premissa a validar com o laboratório

O critério "faixa da curva" compara o **nível fortificado convertido para µg/kg** com o **número** do menor nível da Linearidade, seja qual for a unidade da curva. É o que o FORLAB faz: curva de 25 µg/L ↔ LQ de 25 µg/kg. A premissa é que a curva está preparada para que a concentração em solução corresponda, em número, à concentração na amostra em µg/kg.

Se algum laboratório preparar a curva com outro fator de diluição, esse critério reprova ou aprova errado. A correção seria um campo "fator solução → amostra" na Linearidade, que fica fora desta versão.

A tela mostra os dois números lado a lado para o usuário conferir.

## 8. Critérios de aceite

**Teste do util** (backend, sem tela): os dados do FORLAB com n = 6 (intent, seção 7) reproduzem média, DP, CV, recuperação e LQ estimado com tolerância relativa de 1e-9. A tela recusa n = 6.

**Cenários pela tela** (dados sintéticos com 7 repetições; os valores esperados foram calculados com a mesma fórmula do util):

| Cenário | Entrada | Esperado |
|---|---|---|
| A — confirmado | µg/kg; nível 25; CV máx. 21; valores 28.2, 28, 24.4, 27.9, 28, 25.7, 26.5; Linearidade com menor nível 25 | média 26.957142857142856; DP 1.4683972474063267; CV 5.447154600871377; rec. 107.82857142857142 (faixa 70–110); LQ estimado 14.683972474063268; **"LQ confirmado em 25 µg/kg"** + mensagem "LQ estimado menor que o nível confirmado" |
| B — recuperação fora | µg/kg; nível 25; valores 29.5, 30.1, 28.8, 29.9, 30.4, 28.6, 29.2 | rec. 118.0 > 110 → **"LQ não confirmado em 25 µg/kg"**, com "Recuperação de 118,00% fora da faixa 70–110%" |
| C — conversão de unidade | mg/kg; nível 0.025; os valores de A divididos por 1000 | faixa 70–110 (0,025 mg/kg = 25 µg/kg); rec. 107.83; faixa da curva 25 ≥ 25 → confirmado em 0,025 mg/kg |
| D — abaixo da curva | cenário A com o menor nível da Linearidade = 50 | **não confirmado**: "Nível fortificado abaixo da faixa da curva analítica (50 µg/L)" |
| E — sem Linearidade | cenário A em um método sem Linearidade | confirmado; o critério da faixa da curva aparece como "não avaliado (método sem Linearidade)" |
| F — Linearidade sem concentrações | cenário A com a Linearidade ativa, mas um nível sem concentração | não confirmado: "Lance as concentrações da Linearidade para avaliar a faixa da curva" |

**Outros:**
1. Alterar a concentração do nível 1 na Linearidade de 25 para 50 recalcula o LQ (vira o cenário D) sem abrir a aba do LQ. Desligar a Linearidade no método recalcula o LQ (vira o cenário E).
2. Mudar n de 8 para 7 apaga a 8ª repetição e recalcula.
3. Nas validações e permissões:
   - n = 6 → 400;
   - nível ≤ 0 → 400;
   - unidade fora da lista → 400;
   - valor negativo → 400;
   - sem `m1_limite-quantificacao` → 403;
   - outro cliente → 404;
   - sem vínculo com o método → 403;
   - lançamento por quem não é criador, responsável nem ADMIN/SUPORTE → 403.
4. O PDF do relatório traz a seção com o LQ adotado.
5. Passam: `ruff check`, `npm run check`, `revisar-permissoes`, `contrato-api`, `espelho-calculo`, `verificar_jrxml.py`, `verificar_wiki.py` e `cadeia_migrations.py`.

## 9. Ordem de implementação

1. database: models + migration. Não depende da Linearidade.
2. backend: util, schemes, services, routes, método, programa e `main.py`. Recálculo por método só a partir de `atualizar_metodo`.
3. Em paralelo: frontend e reports + database.
4. **Depois que a Linearidade existir:**
   - ligar `carregar_menor_nivel_curva` às tabelas `m1_lin_*`;
   - acrescentar a chamada de `recalcular_por_metodo` nos services da Linearidade;
   - rodar os cenários A, D, F e o item 1 de "Outros".
5. wiki.
