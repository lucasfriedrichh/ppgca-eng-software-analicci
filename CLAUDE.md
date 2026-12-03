# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Analicci (formerly "Labmetrics" — the old name still appears in package names, headers, DB names and events) is a web app for laboratories to monitor the validity of test results per ISO/IEC 17025:2017. Three independent projects live here: `backend/` (FastAPI), `frontend/` (React + Vite), `wiki/` (MkDocs Material end-user docs). Code, identifiers, comments, commit messages and user-facing strings are in Portuguese; keep them that way.

The root `README.md` is UTF-16 encoded and refers to `labmetrics-backend/`, `labmetrics-frontend/`, `labmetrics-wiki/`. Those folders are now `backend/`, `frontend/`, `wiki/`.

## Commands

Tests are run manually by the user: don't run, write or update tests unless asked.

Backend (run from `backend/`; tasks are defined in `pyproject.toml` under `[tool.taskipy.tasks]`):

```sh
docker compose -f compose.db.yaml up -d --wait   # local Postgres only (needs POSTGRES_PASSWORD in .env)
alembic upgrade head
task run            # runs `ruff check --fix` first, then uvicorn app.main:app --reload
ruff check --fix
alembic revision --autogenerate -m "descricao"
```

Frontend (run from `frontend/`; needs `VITE_API_URL`, which defaults to `/api`):

```sh
npm run dev
npm run check       # eslint + tsc --noEmit
npm run build       # runs check first, then vite build
```

Full stack locally (from the repo root): `docker compose -f docker-compose.yaml -f compose.local.yaml up --build`. CI (`.github/workflows/build.yaml`) only builds and pushes the `api`, `web` and `wiki` images to GHCR when a `v*.*.*` tag is pushed. Production runs on Dokploy, and the `migrations` service runs `alembic upgrade head` before `api` starts.

## Domain vocabulary

- **Modules:** `m1_` = **Validação** (method validation), `m2_` = **Garantia** (ongoing quality assurance). `admin_` = administration, `sis_` = system-wide (logs, notices, session). These prefixes are used for DB tables, models (`M1…`, `M2…`, `Admin…`, `Sis…`), route/service/schema file names, and program (permission) prefixes. A client (`AdminCliente.modulo_1_ativo` / `modulo_2_ativo`) only has access to the modules it has contracted. This is enforced per request (`MODULO_POR_PREFIXO` in `app/utils/validacoes_util.py`).
- **Hierarchy:** Ensaio → Método → tool config → sub-tool config → data rows. Each Método enables one or more *ferramentas* (tools).
- **Tool abbreviations:** `mat_ref` material de referência, `chec_int` checagem intermediária, `repli` replicata, `reensaio`, `repet` repetitividade, `prec_int` precisão intermediária, `err_rel` / `err_nor` erro relativo / normalizado, `amo_cega` amostra cega, `branco`, `cont_cur` controle de curva, `fort` fortificação, `dup` duplicatas. Sub-tools: `teste_t`, `anova`, `desv_pad`, `com_val_ref` / `sem_val_ref` (control chart with or without a reference value), `calc`, `media_desv_pad`. `dados_ref` = reference data for the `sem_val_ref` charts. `*_config` = the configuration entity that owns the data rows.

## Backend architecture

- `app/main.py` registers every router explicitly, so a new router has to be imported and `include_router`-ed there. It also normalizes every error to `{message, detail}`. A middleware adds a default success message in the `X-Labmetrics-Message` header for mutations; routes can override it with `set_mensagem_sucesso` (`app/utils/response_util.py`).
- All ORM models live in the single file `app/db/models.py`, using the `table_registry` imperative registry. Pydantic schemas live in `app/db/schemes/<area>/` (the folder is named "schemes", not "schemas"). The areas are `administracao`, `garantia` (m2), `validacao` (m1) and `sistema`, and the same layout is used under `api/routers/` and `services/`.
- On startup (`app/core/startup*.py`), when `ENVIRONMENT != TEST`, the app seeds the profiles (ADMIN, SUPORTE), programs (`startup_programas.py`: each program `prefixo` is a permission key), reports and permissions, and the client/admin users from env. When you add a tool, register its program there.
- Auth uses a JWT access token plus a refresh cookie. `get_usuario_logado()` (`app/core/security.py`) checks the request origin, the token, and that the single active session `jti` in `SisSessaoUsuario` matches (logging in elsewhere invalidates older tokens). It also checks client validity and module access, and returns a `UsuarioLogadoSc` with `programas` and `cliente_id`. Multi-tenancy works by comparing `cliente_id` (usually through the Método creator's `AdminUsuario.cliente_id`). An object from another tenant returns 404, not 403.
- PDF reports use JasperReports via `pyreportjasper` (the Docker image installs a JRE). Templates are the `.jrxml` files under `app/templates/relatorios_jasper/`, and compiled `.jasper` files are gitignored. Shared statistics live in `app/utils/` (`teste_t_util`, `anova_util`, `carta_controle_*_util`, `normalidade_util`, `tendencia_util`, `desvio_padrao_utils`, `erro_calculo_util`).
- Mutations are audited with `gerar_log(...)` / `orm_to_dict` from `app/utils/log_util.py`. Use `logging` (`logger.exception` inside `except`), never `print`.

### Layering rules

Copy an existing route/service pair (for example `m2_repet_desv_pad_routes.py` / `_service.py`) rather than inventing a new pattern.

- **Routes** own validation, authorization, transactions and error handling. Every endpoint needs:
  - all of `response_model`, `status_code`, `summary`, `response_description` and `responses` in the decorator, plus a docstring;
  - a `try`/`except` in which **every** `except` branch calls `await session.rollback()` if the endpoint commits. The pattern is `except HTTPException: rollback; raise`, then `except Exception: rollback; logger.exception; raise 500`;
  - a call to `validar_permissao_programa(usuario_logado, "<prefixo>")` **before** any service call (`admin_auth_routes.py` is the only exception).
- Routes never call `session.add/add_all/delete/execute/merge` directly. They delegate to services, then `await session.commit()`.
- **Services** only query and apply changes: no `try`/`except`, no `raise`, no `commit`/`rollback`, and no calls to `validar_*` / `valida_*` / `exigir_*`.
- `except` blocks are only allowed in routers and in `main.py`, `core/security.py` and `core/startup.py`.
- Functions starting with `_` are module-private. Never import them or call them as attributes from another module.

## Frontend architecture

- React 19 + TypeScript + MUI 7 + React Router 7 + Recharts. TipTap is used for the notice (aviso) editor.
- `src/api/apiConnect.ts` is the single Axios instance (`withCredentials`, base `VITE_API_URL`). It refreshes tokens automatically on 401 (it fires a `labmetrics-auth-expired` event when that fails). It also shows toasts centrally, using the success message from `X-Labmetrics-Message` or `message`, and the error message from `message`/`detail`. Per-request options `skipApiToast`, `showSuccessToast` and `skipAuthRefresh` are typed in `src/types/acesso/axios.d.ts`. Don't add ad-hoc toasts for API results.
- `api/`, `types/` and `pages/` mirror each other. M2 tools are under `api/ferramentas/<tool>/<subtool>/{config,repeticao,dados-ref}.ts` and `pages/Ferramentas/`. M1 tools are under `api/validacao/ferramentas/…` and `pages/Validacao/`. Navigation for each module comes from `pages/Ferramentas/ferramentasNav.ts` and `pages/Validacao/Ferramentas/ferramentasNavValidacao.ts`. Shared tool UI (normality, trend analysis, ANOVA input, summary cards) lives in `components/Ferramentas/`.
- Hiding menus by module or permission (`utils/moduloUtil.ts`, `utils/permissaoUtil.ts`) is UX only. The backend is the security boundary.

## Jira

Tasks live in the Hold Atlassian workspace (`holdtechnologies.atlassian.net`), in the **Analicci** project (key `ANA`, so cards are `ANA-<número>`; keep that key and never suggest renaming it).

- Only access the Analicci project (`ANA`). Never read, search, create, edit, comment on or transition issues of any other project in that workspace (for example `HXIM`, `ME`, `QEEM`), even if asked indirectly.
- Every JQL query must be scoped with `project = ANA`. Never run unscoped searches (such as `text ~ "..."` without a project clause), because they return issues from other projects.
- Before reading or changing a specific issue, check that its key starts with `ANA-`. If it doesn't, refuse and tell the user.
- Don't use Confluence or other Atlassian products from that workspace unless the user asks explicitly.

## Wiki

`wiki/docs/` holds one folder per page (`index.md` plus an `images/` subfolder). Shared ISO 17025 visuals go in `docs/assets/iso-17025/`. Run locally with `python -m mkdocs serve` from `wiki/`.

## Agents

Five project subagents live in `.claude/agents/`. Each one owns a scope and must not edit files outside it:
- `backend`: API, schemes, permissions, statistics utils.
- `database`: models, migrations, and all SQL, including the queries inside reports.
- `reports`: Jasper PDF reports.
- `frontend`
- `wiki`

Subagents can't call each other, so the main session relays between them:
- When an agent's result contains a `### Pedido para o agent <nome>` block, delegate that request to the named agent. Pass the block verbatim along with the context it needs.
- If the request is marked as blocking (`Bloqueia minha tarefa? Sim`), send the target agent's answer back to the original agent (continue the same agent with SendMessage) so it can finish the integration.
- Keep relaying until no requests remain. Independent requests can run in parallel.
- If two agents disagree on a contract, or the same request bounces back and forth more than twice, stop and ask the user.

Project skills live in `.claude/skills/`. Each has a `SKILL.md` and, for the mechanical checks, a stdlib-only script that runs from the repo root and only reads files:
- `nova-ferramenta`: main-session playbook for a new tool or sub-tool across all agents.
- `revisar-permissoes`: audits routes against the permission layers (`scripts/auditar_rotas.py`).
- `contrato-api`: frontend interface ↔ Pydantic scheme (`scripts/comparar_contrato.py`).
- `espelho-calculo`: backend ↔ frontend mirrored constants and logic (`scripts/comparar_constantes.py`).
- `nova-migration`: Alembic workflow and chain check (`scripts/cadeia_migrations.py`).
- `relatorio-jasper`: Jasper report workflow and JRXML checks (`scripts/verificar_jrxml.py`).
- `pagina-wiki`: wiki page workflow and nav/link check (`scripts/verificar_wiki.py`).
