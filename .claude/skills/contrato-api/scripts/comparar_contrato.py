"""Compara interfaces TypeScript do frontend com schemes Pydantic do backend.

Uso:
    python comparar_contrato.py <frontend/src/types/....ts> <scheme.py> [<outro_scheme.py> ...]

Os schemes de uma interface às vezes estão em mais de um arquivo (ex.: o
`..._config_schemes.py` da ferramenta); passe todos.

Pareia `XxxPublic` <-> `XxxPublic` e `XxxUpdatePayload`/`XxxCreatePayload`
<-> `XxxUpdate`/`XxxCreate` e compara campo a campo (nome, tipo, lista,
nulidade). Interfaces só de UI (`...FormState`, `...Props`, `...State`) são
ignoradas. Código de saída: 1 se houver divergência ou interface sem scheme.
"""

import ast
import logging
import re
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

SUFIXOS_UI = ("FormState", "Props", "State")
TIPOS_PY = {
    "int": "number",
    "float": "number",
    "Decimal": "number",
    "str": "string",
    "EmailStr": "string",
    "UUID": "string",
    "bool": "boolean",
    "datetime": "string",
    "date": "string",
    "time": "string",
    "dict": "object",
    "Dict": "object",
    "Any": "any",
    "None": "null",
}
TIPOS_TS = {
    "number": "number",
    "string": "string",
    "boolean": "boolean",
    "null": "null",
    "undefined": "null",
    "any": "any",
    "unknown": "any",
    "object": "object",
}
LISTAS_PY = {"list", "List", "Sequence", "set", "Set", "tuple", "Tuple"}


def nome_base(nome: str) -> str:
    """Remove o sufixo Payload para casar nomes do TS com os do Python."""
    return nome[: -len("Payload")] if nome.endswith("Payload") else nome


def dividir_topo(tipo: str) -> list[str]:
    partes, nivel, atual = [], 0, ""
    for caractere in tipo:
        if caractere in "(<":
            nivel += 1
        elif caractere in ")>":
            nivel -= 1
        if caractere == "|" and nivel == 0:
            partes.append(atual)
            atual = ""
        else:
            atual += caractere
    partes.append(atual)
    return [parte.strip() for parte in partes if parte.strip()]


def uniao(partes: list[str]) -> str:
    itens = set()
    for parte in partes:
        itens.update(dividir_topo(parte))
    return "|".join(sorted(itens))


def lista(interno: str) -> str:
    return f"({interno})[]" if "|" in interno else f"{interno}[]"


def separar_nulo(tipo: str) -> tuple[str, bool]:
    partes = dividir_topo(tipo)
    anulavel = "null" in partes
    resto = [parte for parte in partes if parte != "null"]
    return "|".join(resto) or "null", anulavel


# ---------------------------------------------------------------- Python


def tipo_py(no: ast.AST) -> str:
    if isinstance(no, ast.Constant) and no.value is None:
        return "null"
    if isinstance(no, ast.Constant) and isinstance(no.value, str):
        return tipo_py(ast.parse(no.value, mode="eval").body)
    if isinstance(no, ast.Name):
        return TIPOS_PY.get(no.id, nome_base(no.id))
    if isinstance(no, ast.Attribute):
        return TIPOS_PY.get(no.attr, nome_base(no.attr))
    if isinstance(no, ast.BinOp) and isinstance(no.op, ast.BitOr):
        return uniao([tipo_py(no.left), tipo_py(no.right)])
    if isinstance(no, ast.Subscript):
        externo = no.value.id if isinstance(no.value, ast.Name) else getattr(no.value, "attr", "")
        argumentos = no.slice.elts if isinstance(no.slice, ast.Tuple) else [no.slice]
        if externo == "Optional":
            return uniao([tipo_py(argumentos[0]), "null"])
        if externo == "Union":
            return uniao([tipo_py(argumento) for argumento in argumentos])
        if externo in LISTAS_PY:
            return lista(tipo_py(argumentos[0]))
        if externo in ("dict", "Dict"):
            return "object"
        if externo == "Annotated":
            return tipo_py(argumentos[0])
        if externo == "Literal":
            valores = [getattr(argumento, "value", None) for argumento in argumentos]
            return "string" if all(isinstance(valor, str) for valor in valores) else "number"
    return ast.unparse(no)


def campos_py(caminho: Path) -> dict[str, dict[str, str]]:
    arvore = ast.parse(caminho.read_text(encoding="utf-8-sig"))
    classes = {no.name: no for no in arvore.body if isinstance(no, ast.ClassDef)}
    resolvidos: dict[str, dict[str, str]] = {}

    def resolver(nome: str) -> dict[str, str]:
        if nome in resolvidos:
            return resolvidos[nome]
        campos: dict[str, str] = {}
        for base in classes[nome].bases:
            nome_pai = base.id if isinstance(base, ast.Name) else None
            if nome_pai in classes:
                campos.update(resolver(nome_pai))
        for item in classes[nome].body:
            if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                if item.target.id == "model_config" or "ClassVar" in ast.unparse(item.annotation):
                    continue
                campos[item.target.id] = tipo_py(item.annotation)
        resolvidos[nome] = campos
        return campos

    return {nome: resolver(nome) for nome in classes}


# ------------------------------------------------------------ TypeScript

BLOCO_TS = re.compile(
    r"export\s+(?:interface|type)\s+(\w+)(?:\s+extends\s+([\w\s,]+?))?\s*=?\s*\{"
)
CAMPO_TS = re.compile(r"^(?:readonly\s+)?(\w+)(\?)?\s*:\s*(.+?)\s*[;,]?\s*$")


def tipo_ts(tipo: str) -> str:
    tipo = re.sub(r"\s+", "", tipo)
    tipo = re.sub(r"Array<(.+)>$", r"\1[]", tipo)
    if tipo.startswith("Record<"):
        return "object"
    partes = []
    for parte in dividir_topo(tipo):
        if parte.endswith("[]"):
            interno = parte[:-2]
            if interno.startswith("(") and interno.endswith(")"):
                interno = interno[1:-1]
            partes.append(lista(tipo_ts(interno)))
        else:
            partes.append(TIPOS_TS.get(parte, nome_base(parte)))
    return uniao(partes)


def campos_ts(caminho: Path) -> dict[str, dict[str, str]]:
    texto = caminho.read_text(encoding="utf-8-sig")
    texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
    texto = re.sub(r"//[^\n]*", "", texto)
    brutos: dict[str, tuple[list[str], str]] = {}
    for achado in BLOCO_TS.finditer(texto):
        inicio, nivel, fim = achado.end(), 1, achado.end()
        while nivel and fim < len(texto):
            nivel += {"{": 1, "}": -1}.get(texto[fim], 0)
            fim += 1
        pais = [pai.strip() for pai in (achado.group(2) or "").split(",") if pai.strip()]
        brutos[achado.group(1)] = (pais, texto[inicio : fim - 1])

    resolvidos: dict[str, dict[str, str]] = {}

    def resolver(nome: str) -> dict[str, str]:
        if nome in resolvidos:
            return resolvidos[nome]
        pais, corpo = brutos[nome]
        campos: dict[str, str] = {}
        for pai in pais:
            if pai in brutos:
                campos.update(resolver(pai))
        for linha in re.split(r";|\n", corpo):
            achado = CAMPO_TS.match(linha.strip())
            if achado:
                tipo = tipo_ts(achado.group(3))
                campos[achado.group(1)] = uniao([tipo, "null"]) if achado.group(2) else tipo
        resolvidos[nome] = campos
        return campos

    return {nome: resolver(nome) for nome in brutos}


# ------------------------------------------------------------ Comparação


def comparar(campos_interface: dict[str, str], campos_scheme: dict[str, str]) -> list[str]:
    problemas = []
    for campo in sorted(set(campos_interface) | set(campos_scheme)):
        if campo not in campos_scheme:
            problemas.append(f"campo '{campo}' só no TypeScript")
            continue
        if campo not in campos_interface:
            problemas.append(f"campo '{campo}' só no Python")
            continue
        tipo_t, nulo_t = separar_nulo(campos_interface[campo])
        tipo_p, nulo_p = separar_nulo(campos_scheme[campo])
        if "any" in (tipo_t, tipo_p) or "object" in (tipo_t, tipo_p):
            continue
        if tipo_t != tipo_p:
            problemas.append(f"campo '{campo}': TS '{tipo_t}' x Python '{tipo_p}'")
        elif nulo_t != nulo_p:
            problemas.append(
                f"campo '{campo}': nulidade difere (TS {'aceita' if nulo_t else 'não aceita'} null,"
                f" Python {'aceita' if nulo_p else 'não aceita'})"
            )
    return problemas


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    if len(sys.argv) < 3:
        logger.error(__doc__)
        return 2

    arquivo_ts = Path(sys.argv[1])
    arquivos_py = [Path(argumento) for argumento in sys.argv[2:]]
    interfaces = campos_ts(arquivo_ts)
    schemes: dict[str, dict[str, str]] = {}
    for arquivo_py in arquivos_py:
        schemes.update(campos_py(arquivo_py))
    schemes_por_base = {nome_base(nome): nome for nome in schemes}

    logger.info("TypeScript: %s", arquivo_ts)
    for arquivo_py in arquivos_py:
        logger.info("Python:     %s", arquivo_py)
    logger.info("")

    falhas = 0
    usados = set()
    for nome in sorted(interfaces):
        if nome.endswith(SUFIXOS_UI):
            logger.info("- %s: ignorada (estado de UI)", nome)
            continue
        scheme = schemes_por_base.get(nome_base(nome))
        if scheme is None:
            falhas += 1
            logger.warning("! %s: SEM scheme correspondente", nome)
            continue
        usados.add(scheme)
        problemas = comparar(interfaces[nome], schemes[scheme])
        if problemas:
            falhas += 1
            logger.warning("! %s <-> %s", nome, scheme)
            for problema in problemas:
                logger.warning("    %s", problema)
        else:
            logger.info("= %s <-> %s", nome, scheme)

    sem_interface = sorted(set(schemes) - usados)
    if sem_interface:
        logger.info("\nSchemes sem interface neste arquivo TS (podem ser internos ou de outro .ts):")
        for nome in sem_interface:
            logger.info("  ? %s", nome)

    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
