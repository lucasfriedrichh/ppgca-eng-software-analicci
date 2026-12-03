"""Compara constantes numéricas espelhadas entre um módulo Python e um TypeScript.

Uso:
    python comparar_constantes.py <arquivo.py> <arquivo.ts>

Lê `NOME = numero` (Python, nível de módulo) e `export const NOME = numero;`
(TypeScript). Os nomes do frontend costumam ter prefixo ou sufixo de contexto
(`DESVIO_PADRAO_MAX_REPETICOES`, `MAX_ANALISTAS_ANOVA`), então um nome TS
corresponde a um nome Python quando é igual, termina com `_<NOME>` ou começa
com `<NOME>_`. O relatório lista divergentes, iguais e sem par.
Código de saída: 1 se houver divergência, 0 caso contrário.
"""

import logging
import re
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

PY_CONST = re.compile(
    r"^([A-Z][A-Z0-9_]*)\s*=\s*(-?[0-9][0-9_]*(?:\.[0-9]+)?)\s*(?:#.*)?$"
)
TS_CONST = re.compile(
    r"^export\s+const\s+([A-Z][A-Z0-9_]*)\s*(?::\s*\w+)?\s*=\s*"
    r"(-?[0-9][0-9_]*(?:\.[0-9]+)?)\s*;"
)


def ler_constantes(caminho: Path, padrao: re.Pattern) -> dict[str, float]:
    constantes = {}
    for linha in caminho.read_text(encoding="utf-8-sig").splitlines():
        achado = padrao.match(linha.strip() if padrao is TS_CONST else linha)
        if achado:
            constantes[achado.group(1)] = float(achado.group(2).replace("_", ""))
    return constantes


def corresponde(nome_ts: str, nome_py: str) -> bool:
    return (
        nome_ts == nome_py
        or nome_ts.endswith(f"_{nome_py}")
        or nome_ts.startswith(f"{nome_py}_")
    )


def formatar(valor: float) -> str:
    return str(int(valor)) if valor.is_integer() else str(valor)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    if len(sys.argv) != 3:
        logger.error(__doc__)
        return 2

    arquivo_py, arquivo_ts = Path(sys.argv[1]), Path(sys.argv[2])
    py = ler_constantes(arquivo_py, PY_CONST)
    ts = ler_constantes(arquivo_ts, TS_CONST)

    iguais, divergentes, pareados_ts, sem_par_py = [], [], set(), []
    for nome_py, valor_py in sorted(py.items()):
        pares = [nome_ts for nome_ts in ts if corresponde(nome_ts, nome_py)]
        if not pares:
            sem_par_py.append(nome_py)
            continue
        for nome_ts in pares:
            pareados_ts.add(nome_ts)
            par = (nome_py, formatar(valor_py), nome_ts, formatar(ts[nome_ts]))
            (iguais if ts[nome_ts] == valor_py else divergentes).append(par)
    sem_par_ts = sorted(set(ts) - pareados_ts)

    logger.info("Python:     %s", arquivo_py)
    logger.info("TypeScript: %s", arquivo_ts)
    logger.info("\nDIVERGENTES (%d)", len(divergentes))
    for par in divergentes:
        logger.warning("  ! %s = %s  <->  %s = %s", *par)
    logger.info("\nIGUAIS (%d)", len(iguais))
    for par in iguais:
        logger.info("  = %s = %s  <->  %s = %s", *par)
    logger.info("\nSEM PAR NO TYPESCRIPT (%d)", len(sem_par_py))
    for nome in sem_par_py:
        logger.info("  ? %s = %s", nome, formatar(py[nome]))
    logger.info("\nSEM PAR NO PYTHON (%d)", len(sem_par_ts))
    for nome in sem_par_ts:
        logger.info("  ? %s = %s", nome, formatar(ts[nome]))

    return 1 if divergentes else 0


if __name__ == "__main__":
    sys.exit(main())
