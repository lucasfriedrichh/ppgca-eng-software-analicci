"""Audita as rotas do backend do Analicci contra as camadas de permissão.

Uso (a partir da raiz do repositório):
    python .claude/skills/revisar-permissoes/scripts/auditar_rotas.py [filtro]

`filtro` (opcional) restringe aos arquivos de router cujo caminho contém o texto
(ex.: `garantia`, `m2_repet`). Para cada endpoint, informa:

    A  autenticação (dependência UsuarioLogado / get_usuario_logado)
    P  validar_permissao_programa, com o prefixo, e se o prefixo existe em
       app/core/startup_programas.py
    T  verificação de tenant (comparação com `cliente_id`)
    V  vínculo do usuário (uso de *EnsaioPermissao / *MetodoPermissao)
    W  a rota grava (chama commit)

T e V são procurados na rota e, até 3 níveis, nos helpers locais, services e
utils que ela chama. É uma análise heurística: confirme cada achado lendo o
código. Em `garantia/` e `validacao/`, A, P, T e V são esperados; nas demais
áreas, só A e P. Código de saída: 1 se faltar camada esperada.
"""

import ast
import logging
import re
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

RAIZ_APP = Path("backend/app")
METODOS_HTTP = {"get", "post", "put", "patch", "delete"}
AREAS_DOMINIO = {"garantia", "validacao"}
SEM_AUTENTICACAO = {"admin_auth_routes.py"}
PROFUNDIDADE_MAXIMA = 3


class Indice:
    """Carrega módulos de `app` sob demanda e calcula as marcas de cada função."""

    def __init__(self) -> None:
        self.modulos: dict[str, ast.Module | None] = {}
        self.cache: dict[tuple[str, str, int], set[str]] = {}

    def modulo(self, nome: str) -> ast.Module | None:
        if nome not in self.modulos:
            caminho = Path("backend", *nome.split(".")).with_suffix(".py")
            self.modulos[nome] = (
                ast.parse(caminho.read_text(encoding="utf-8-sig"))
                if caminho.exists()
                else None
            )
        return self.modulos[nome]

    def importacoes(self, nome_modulo: str) -> dict[str, tuple[str, str | None]]:
        """Mapeia nome local -> (módulo, função) ou (módulo, None) para módulos."""
        arvore = self.modulo(nome_modulo)
        mapa: dict[str, tuple[str, str | None]] = {}
        if arvore is None:
            return mapa
        for no in arvore.body:
            if isinstance(no, ast.ImportFrom) and (no.module or "").startswith("app"):
                for alias in no.names:
                    local = alias.asname or alias.name
                    submodulo = f"{no.module}.{alias.name}"
                    if self.modulo(submodulo) is not None:
                        mapa[local] = (submodulo, None)
                    else:
                        mapa[local] = (no.module, alias.name)
        return mapa

    def funcao(self, nome_modulo: str, nome: str) -> ast.AST | None:
        arvore = self.modulo(nome_modulo)
        if arvore is None:
            return None
        for no in arvore.body:
            if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)) and no.name == nome:
                return no
        return None

    def marcas(self, nome_modulo: str, no: ast.AST, profundidade: int = 0) -> set[str]:
        chave = (nome_modulo, getattr(no, "name", ""), profundidade)
        if chave in self.cache:
            return self.cache[chave]
        self.cache[chave] = set()
        resultado = marcas_diretas(no)
        if profundidade < PROFUNDIDADE_MAXIMA:
            imports = self.importacoes(nome_modulo)
            for chamada in (n for n in ast.walk(no) if isinstance(n, ast.Call)):
                destino = self.resolver(nome_modulo, imports, chamada.func)
                if destino:
                    modulo_destino, funcao_destino = destino
                    resultado |= self.marcas(modulo_destino, funcao_destino, profundidade + 1)
        self.cache[chave] = resultado
        return resultado

    def resolver(self, nome_modulo, imports, alvo) -> tuple[str, ast.AST] | None:
        if isinstance(alvo, ast.Name):
            local = self.funcao(nome_modulo, alvo.id)
            if local is not None:
                return nome_modulo, local
            if alvo.id in imports and imports[alvo.id][1]:
                modulo_destino, nome = imports[alvo.id]
                encontrada = self.funcao(modulo_destino, nome)
                return (modulo_destino, encontrada) if encontrada else None
        if (
            isinstance(alvo, ast.Attribute)
            and isinstance(alvo.value, ast.Name)
            and alvo.value.id in imports
            and imports[alvo.value.id][1] is None
        ):
            modulo_destino = imports[alvo.value.id][0]
            encontrada = self.funcao(modulo_destino, alvo.attr)
            return (modulo_destino, encontrada) if encontrada else None
        return None


def marcas_diretas(no: ast.AST) -> set[str]:
    marcas = set()
    for filho in ast.walk(no):
        if isinstance(filho, ast.Compare):
            lados = [filho.left, *filho.comparators]
            if any(isinstance(lado, ast.Attribute) and lado.attr == "cliente_id" for lado in lados):
                marcas.add("T")
        if isinstance(filho, ast.Name):
            nome = filho.id
        elif isinstance(filho, ast.Attribute):
            nome = filho.attr
        else:
            continue
        if nome.endswith(("EnsaioPermissao", "MetodoPermissao")):
            marcas.add("V")
        if nome == "get_cliente_id_criador_ensaio":
            marcas.add("T")
    return marcas


def prefixos_programas() -> set[str]:
    texto = (RAIZ_APP / "core" / "startup_programas.py").read_text(encoding="utf-8-sig")
    return set(re.findall(r'prefixo\s*=\s*"([^"]+)"', texto))


def prefixo_router(arvore: ast.Module) -> str:
    for no in arvore.body:
        if isinstance(no, ast.Assign) and isinstance(no.value, ast.Call):
            for chave in no.value.keywords:
                if chave.arg == "prefix" and isinstance(chave.value, ast.Constant):
                    return chave.value.value
    return ""


def endpoints(arvore: ast.Module):
    for no in arvore.body:
        if not isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorador in no.decorator_list:
            if (
                isinstance(decorador, ast.Call)
                and isinstance(decorador.func, ast.Attribute)
                and decorador.func.attr in METODOS_HTTP
            ):
                caminho = (
                    decorador.args[0].value
                    if decorador.args and isinstance(decorador.args[0], ast.Constant)
                    else ""
                )
                yield no, decorador.func.attr.upper(), caminho


def atribuicoes_modulo(arvore: ast.Module) -> dict[str, ast.AST]:
    """Atribuições simples de nível de módulo (aliases Annotated e constantes)."""
    return {
        no.targets[0].id: no.value
        for no in arvore.body
        if isinstance(no, ast.Assign)
        and len(no.targets) == 1
        and isinstance(no.targets[0], ast.Name)
    }


def autenticado(funcao: ast.AST, atribuicoes: dict[str, ast.AST]) -> bool:
    argumentos = funcao.args.args + funcao.args.kwonlyargs
    textos = []
    for argumento in argumentos:
        if argumento.annotation is None:
            continue
        textos.append(ast.unparse(argumento.annotation))
        if isinstance(argumento.annotation, ast.Name) and argumento.annotation.id in atribuicoes:
            textos.append(ast.unparse(atribuicoes[argumento.annotation.id]))
    textos += [
        ast.unparse(d) for d in funcao.args.defaults + funcao.args.kw_defaults if d
    ]
    texto = " ".join(textos)
    return "UsuarioLogado" in texto or "get_usuario_logado" in texto


def programas_validados(funcao: ast.AST, atribuicoes: dict[str, ast.AST]) -> list[str]:
    prefixos = []
    for chamada in (n for n in ast.walk(funcao) if isinstance(n, ast.Call)):
        if not ast.unparse(chamada.func).endswith("validar_permissao_programa"):
            continue
        valor = "?"
        for argumento in chamada.args[1:2]:
            if isinstance(argumento, ast.Name) and argumento.id in atribuicoes:
                argumento = atribuicoes[argumento.id]
            if isinstance(argumento, ast.Constant) and isinstance(argumento.value, str):
                valor = argumento.value
        prefixos.append(valor)
    return prefixos


def grava(funcao: ast.AST) -> bool:
    return any(
        isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr == "commit"
        for n in ast.walk(funcao)
    )


def auditar_endpoint(funcao, arquivo: Path, atribuicoes, marcas: set[str], programas: set[str]):
    itens, faltas = [], []
    exige_autenticacao = arquivo.name not in SEM_AUTENTICACAO
    area = arquivo.parent.name

    if autenticado(funcao, atribuicoes):
        itens.append("A")
    elif exige_autenticacao:
        faltas.append("autenticação")

    prefixos = programas_validados(funcao, atribuicoes)
    if prefixos:
        itens.append(f"P({','.join(prefixos)})")
        desconhecidos = [p for p in prefixos if p not in programas]
        if desconhecidos:
            faltas.append(f"prefixo inexistente em startup_programas: {','.join(desconhecidos)}")
    elif exige_autenticacao:
        faltas.append("programa")

    for marca, descricao in (("T", "tenant"), ("V", "vínculo")):
        if marca in marcas:
            itens.append(marca)
        elif area in AREAS_DOMINIO:
            faltas.append(descricao)
    if grava(funcao):
        itens.append("W")
    return itens, faltas


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    if not RAIZ_APP.exists():
        logger.error("Execute a partir da raiz do repositório (onde existe backend/app).")
        return 2

    filtro = sys.argv[1] if len(sys.argv) > 1 else ""
    programas = prefixos_programas()
    indice = Indice()
    total, com_falta = 0, 0

    for arquivo in sorted((RAIZ_APP / "api" / "routers").rglob("*_routes.py")):
        relativo = arquivo.relative_to(RAIZ_APP / "api" / "routers").as_posix()
        if filtro not in relativo:
            continue
        nome_modulo = ".".join(arquivo.relative_to("backend").with_suffix("").parts)
        arvore = indice.modulo(nome_modulo)
        atribuicoes = atribuicoes_modulo(arvore)
        logger.info("\n%s", relativo)
        for funcao, metodo, caminho in endpoints(arvore):
            total += 1
            marcas = indice.marcas(nome_modulo, funcao)
            itens, faltas = auditar_endpoint(funcao, arquivo, atribuicoes, marcas, programas)
            rota = f"{prefixo_router(arvore)}{caminho}"
            if faltas:
                com_falta += 1
                logger.warning(
                    "  %-6s %s  [%s]  %s  <- FALTA: %s",
                    metodo, rota, funcao.name, " ".join(itens), "; ".join(faltas),
                )
            else:
                logger.info("  %-6s %s  [%s]  %s", metodo, rota, funcao.name, " ".join(itens))

    logger.info("\n%d endpoints analisados, %d com camada faltando.", total, com_falta)
    return 1 if com_falta else 0


if __name__ == "__main__":
    sys.exit(main())
