"""Verifica a consistência da wiki do Analicci sem precisar do MkDocs instalado.

Uso (a partir da raiz do repositório):
    python .claude/skills/pagina-wiki/scripts/verificar_wiki.py

Checa:
  ERRO   entrada do `nav` (wiki/mkdocs.yml) apontando para arquivo inexistente
  ERRO   link relativo para .md inexistente
  ERRO   imagem referenciada que não existe
  AVISO  página .md em wiki/docs que não está no `nav`

Não substitui `mkdocs build --strict`; rode-o também quando o MkDocs estiver
disponível. Código de saída: 1 se houver ERRO.
"""

import logging
import re
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

RAIZ_WIKI = Path("wiki")
DOCS = RAIZ_WIKI / "docs"
ENTRADA_NAV = re.compile(r":\s*([\w\-./]+\.md)\s*$")
LINK = re.compile(r"(!?)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
EXTERNO = ("http://", "https://", "mailto:", "#", "/")


def paginas_no_nav() -> list[str]:
    paginas, dentro_nav = [], False
    for linha in (RAIZ_WIKI / "mkdocs.yml").read_text(encoding="utf-8-sig").splitlines():
        if re.match(r"^nav\s*:", linha):
            dentro_nav = True
            continue
        if dentro_nav and linha and not linha.startswith((" ", "-", "\t")):
            dentro_nav = False
        if dentro_nav:
            achado = ENTRADA_NAV.search(linha)
            if achado:
                paginas.append(achado.group(1))
    return paginas


def verificar_links(pagina: Path) -> list[str]:
    erros = []
    texto = pagina.read_text(encoding="utf-8-sig")
    texto = re.sub(r"```.*?```", "", texto, flags=re.S)
    for imagem, destino in LINK.findall(texto):
        if destino.startswith(EXTERNO):
            continue
        caminho = (pagina.parent / destino.split("#")[0]).resolve()
        if not caminho.exists():
            tipo = "imagem" if imagem else "link"
            erros.append(f"{pagina.relative_to(DOCS).as_posix()}: {tipo} quebrado -> {destino}")
    return erros


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    if not DOCS.exists():
        logger.error("Execute a partir da raiz do repositório (onde existe wiki/docs).")
        return 2

    nav = paginas_no_nav()
    erros = [f"nav aponta para arquivo inexistente: {p}" for p in nav if not (DOCS / p).exists()]
    paginas = sorted(DOCS.rglob("*.md"))
    for pagina in paginas:
        erros.extend(verificar_links(pagina))
    fora_do_nav = sorted(
        p.relative_to(DOCS).as_posix() for p in paginas if p.relative_to(DOCS).as_posix() not in nav
    )

    for erro in erros:
        logger.warning("ERRO  %s", erro)
    for pagina in fora_do_nav:
        logger.info("AVISO página fora do nav: %s", pagina)
    logger.info(
        "\n%d páginas, %d entradas no nav, %d erros, %d fora do nav.",
        len(paginas), len(nav), len(erros), len(fora_do_nav),
    )
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
