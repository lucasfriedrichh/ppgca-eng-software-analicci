---
name: contrato-api
description: Garante que cada interface do frontend do Analicci (frontend/src/types) que recebe ou envia dados da API tenha um scheme Pydantic correspondente no backend (backend/app/db/schemes), com os mesmos nomes de campos e tipos. Use sempre que criar ou alterar uma interface em src/types, um scheme, um response_model ou o payload de uma rota — e também ao revisar uma tela que "não mostra um campo" ou uma requisição que retorna 422.
---

# Contrato de API: interface ↔ scheme

O frontend tipa o que acredita que a API devolve; o backend valida e serializa com Pydantic. Se os dois descrevem coisas diferentes, o TypeScript compila, o FastAPI responde, e o erro só aparece na tela (campo vazio, número tratado como texto) ou como 422. A regra do projeto é **um scheme para cada interface**, um para um, com o endpoint usando esse scheme como `response_model` ou corpo da requisição.

## Correspondência de nomes

| Frontend (`src/types/...`) | Backend (`app/db/schemes/...`) |
|---|---|
| `XxxPublic` | `XxxPublic` |
| `XxxCreatePayload` / `XxxUpdatePayload` | `XxxCreate` / `XxxUpdate` |
| interfaces aninhadas (`XxxColunaPublic`) | um scheme para cada uma |
| `...FormState`, `...Props`, `...State` | não têm scheme (estado de UI) |

Tipos: `number | null` ↔ `Optional[float]`/`Optional[int] = None`; `T[]` ↔ `list[T] = Field(default_factory=list)`; `boolean` ↔ `bool`; `string` ↔ `str`; `datetime`/`date` ↔ `string` (ISO). Nomes de campo idênticos, em snake_case.

## Como verificar

1. Localize os arquivos do par. Normalmente `frontend/src/types/<area>/<ferramenta>/<sub>.ts` ↔ `backend/app/db/schemes/<area>/<prefixo>_<ferramenta>_<sub>_schemes.py`, e os schemes de config podem estar em `..._config_schemes.py`. Confirme pela rota: o `response_model` do endpoint chamado em `frontend/src/api/...` diz qual scheme vale.
2. Rode o comparador (somente leitura), passando todos os arquivos de scheme envolvidos:

   ```bash
   python .claude/skills/contrato-api/scripts/comparar_contrato.py <arquivo.ts> <scheme.py> [<outro_scheme.py> ...]
   ```

   - `SEM scheme correspondente` → violação da regra: falta o scheme, ou o nome não segue a correspondência.
   - `campo só no TypeScript/Python` ou tipo divergente → contrato quebrado.
   - `nulidade difere` → avalie: resposta que sempre traz o valor pode ser não-nula no TS; payload em que o usuário pode deixar em branco precisa aceitar `null` nos dois lados.
   - "Schemes sem interface" é informativo (bases, schemes internos, `...Sc`).
3. Confira também a rota: o endpoint usa o scheme como `response_model`/corpo? Retornar `dict` solto quebra a regra mesmo com os tipos certos.
4. Campos sensíveis (senha, foto, hashes, dados de outro tenant) nunca entram em `...Public`.

## Quem corrige

- Agent **backend**: cria ou ajusta o scheme e o `response_model`.
- Agent **frontend**: cria ou ajusta a interface em `src/types` e as chamadas em `src/api`.
- Se o problema está do outro lado, gere um `### Pedido para o agent <outro>` (seção "Comunicação entre agents") listando interface/scheme, campos e tipos esperados.

## Saída

Para cada par: arquivos comparados, resultado do script, divergências e o que foi corrigido ou pedido ao outro agent.
