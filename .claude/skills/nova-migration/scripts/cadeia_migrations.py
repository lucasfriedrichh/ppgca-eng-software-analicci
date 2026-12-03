"""Mostra a cadeia de migrations do Alembic sem conectar ao banco.

Uso (a partir da raiz do repositório):
    python .claude/skills/nova-migration/scripts/cadeia_migrations.py

Lê `revision` e `down_revision` de backend/alembic/versions/*.py e informa a
ordem da cadeia, a(s) head(s) e problemas: mais de uma head, revisão apontando
para pai inexistente ou revisão duplicada. `downgrade()` vazio sai como aviso,
porque pode ser intencional (confira se há comentário explicando).
Código de saída: 1 se houver problema.
"""

import ast
import logging
import sys
import warnings
from pathlib import Path

logger = logging.getLogger(__name__)

PASTA_VERSOES = Path("backend/alembic/versions")


def ler_migration(caminho: Path) -> dict:
    with warnings.catch_warnings():
        # Migrations antigas têm escapes inválidos em strings; não afeta a leitura.
        warnings.simplefilter("ignore", SyntaxWarning)
        arvore = ast.parse(caminho.read_text(encoding="utf-8-sig"))
    dados = {
        "arquivo": caminho.name,
        "revision": None,
        "down_revision": None,
        "downgrade_vazio": True,
    }
    for no in arvore.body:
        alvo, valor = None, None
        if isinstance(no, ast.Assign) and isinstance(no.targets[0], ast.Name):
            alvo, valor = no.targets[0].id, no.value
        elif isinstance(no, ast.AnnAssign) and isinstance(no.target, ast.Name):
            alvo, valor = no.target.id, no.value
        if alvo in ("revision", "down_revision") and valor is not None:
            dados[alvo] = ast.literal_eval(valor)
        if isinstance(no, ast.FunctionDef) and no.name == "downgrade":
            corpo_util = [
                item
                for item in no.body
                if not isinstance(item, ast.Pass)
                and not (isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant))
            ]
            dados["downgrade_vazio"] = not corpo_util
    return dados


def pais(migration: dict) -> list[str]:
    anterior = migration["down_revision"]
    if anterior is None:
        return []
    return list(anterior) if isinstance(anterior, (tuple, list)) else [anterior]


def ordenar(migrations: list[dict]) -> list[str]:
    filhos: dict[str | None, list[str]] = {}
    for migration in migrations:
        for pai in pais(migration) or [None]:
            filhos.setdefault(pai, []).append(migration["revision"])
    ordem, fila = [], list(filhos.get(None, []))
    while fila:
        atual = fila.pop(0)
        if atual in ordem:
            continue
        ordem.append(atual)
        fila.extend(filhos.get(atual, []))
    return ordem


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    if not PASTA_VERSOES.exists():
        logger.error("Execute a partir da raiz do repositório (onde existe backend/alembic).")
        return 2

    migrations = [ler_migration(caminho) for caminho in sorted(PASTA_VERSOES.glob("*.py"))]
    por_revisao: dict[str, dict] = {}
    problemas: list[str] = []
    for migration in migrations:
        revisao = migration["revision"]
        if revisao in por_revisao:
            problemas.append(f"revisão duplicada {revisao}: {migration['arquivo']}")
        por_revisao[revisao] = migration

    referenciadas, avisos = set(), []
    for migration in migrations:
        for pai in pais(migration):
            referenciadas.add(pai)
            if pai not in por_revisao:
                problemas.append(f"{migration['arquivo']} aponta para pai inexistente {pai}")
        if migration["downgrade_vazio"]:
            avisos.append(f"{migration['arquivo']}: downgrade() vazio — confirme se é intencional")

    heads = sorted(revisao for revisao in por_revisao if revisao not in referenciadas)
    if len(heads) != 1:
        problemas.append(f"histórico não linear: {len(heads)} heads ({', '.join(heads)})")

    logger.info("Cadeia (da base para a head):")
    for revisao in ordenar(migrations):
        logger.info("  %s  %s", revisao, por_revisao[revisao]["arquivo"])
    logger.info("\nHead(s): %s", ", ".join(heads) or "nenhuma")
    logger.info("Use a head como down_revision da nova migration.")

    if avisos:
        logger.info("\nAVISOS (%d)", len(avisos))
        for aviso in avisos:
            logger.info("  ~ %s", aviso)
    if problemas:
        logger.warning("\nPROBLEMAS (%d)", len(problemas))
        for problema in problemas:
            logger.warning("  ! %s", problema)
        return 1
    logger.info("\nSem problemas na cadeia.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
