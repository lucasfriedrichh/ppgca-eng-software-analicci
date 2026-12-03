"""Verificações estáticas dos templates Jasper do Analicci.

Uso (a partir da raiz do repositório):
    python .claude/skills/relatorio-jasper/scripts/verificar_jrxml.py [template]

`template` (opcional) é a pasta em backend/app/templates/relatorios_jasper/
(ex.: `relatorio_metodo`); sem ele, verifica todas. Checa:

  ERRO   arquivo em UTF-16 ou que não é XML válido
  ERRO   uso de $P!{...} (texto cru no SQL)
  ERRO   $P{x} usado sem <parameter name="x"> declarado
  ERRO   subrelatório apontando para .jasper sem o .jrxml correspondente
  AVISO  BOM UTF-8 no início do arquivo
  AVISO  .jasper compilado que não está ignorado pelo git
  AVISO  <field> declarado que não aparece no texto do <queryString>

Código de saída: 1 se houver ERRO.
"""

import logging
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

logger = logging.getLogger(__name__)

RAIZ = Path("backend/app/templates/relatorios_jasper")
NS = {"jr": "http://jasperreports.sourceforge.net/jasperreports"}
PARAMETROS_EMBUTIDOS = {
    "REPORT_CONNECTION",
    "REPORT_PARAMETERS_MAP",
    "REPORT_DATA_SOURCE",
    "REPORT_LOCALE",
    "REPORT_TIME_ZONE",
    "REPORT_SCRIPTLET",
    "REPORT_MAX_COUNT",
    "REPORT_VIRTUALIZER",
    "IS_IGNORE_PAGINATION",
    "JASPER_REPORT",
}
PARAMETRO_USADO = re.compile(r"\$P\{(\w+)\}")
PARAMETRO_CRU = re.compile(r"\$P!\{(\w+)\}")
SUBRELATORIO = re.compile(r'"([^"]+\.jasper)"')


def ignorado_pelo_git(caminho: Path) -> bool:
    resultado = subprocess.run(
        ["git", "check-ignore", "-q", str(caminho)],
        capture_output=True,
        check=False,
    )
    return resultado.returncode == 0


def verificar_arquivo(arquivo: Path, raiz_template: Path) -> tuple[list[str], list[str]]:
    erros, avisos = [], []
    bruto = arquivo.read_bytes()
    if bruto.startswith((b"\xff\xfe", b"\xfe\xff")):
        return [f"{arquivo}: está em UTF-16; salve em UTF-8"], avisos
    if bruto.startswith(b"\xef\xbb\xbf"):
        avisos.append(f"{arquivo}: tem BOM UTF-8 (prefira UTF-8 sem BOM)")
    texto = bruto.decode("utf-8-sig")
    try:
        raiz_xml = ET.fromstring(texto)
    except ET.ParseError as erro:
        return [f"{arquivo}: XML inválido ({erro})"], avisos

    for nome in sorted(set(PARAMETRO_CRU.findall(texto))):
        erros.append(f"{arquivo}: usa $P!{{{nome}}} — troque por $P{{{nome}}}")

    declarados = {p.get("name") for p in raiz_xml.findall("jr:parameter", NS)}
    for nome in sorted(set(PARAMETRO_USADO.findall(texto)) - declarados - PARAMETROS_EMBUTIDOS):
        erros.append(f"{arquivo}: $P{{{nome}}} usado sem <parameter> declarado")

    # O template principal resolve SUBREPORT_DIR a partir da raiz do template; os
    # subrelatórios aninhados recebem do pai a própria pasta como SUBREPORT_DIR.
    for expressao in raiz_xml.iter(f"{{{NS['jr']}}}subreportExpression"):
        for relativo in SUBRELATORIO.findall(expressao.text or ""):
            candidatas = [
                (base / relativo).with_suffix(".jrxml")
                for base in (raiz_template, arquivo.parent)
            ]
            if not any(candidata.exists() for candidata in candidatas):
                erros.append(f"{arquivo}: subrelatório '{relativo}' sem o .jrxml correspondente")

    consulta = raiz_xml.find("jr:queryString", NS)
    texto_consulta = (consulta.text or "") if consulta is not None else ""
    if texto_consulta.strip():
        for campo in raiz_xml.findall("jr:field", NS):
            nome = campo.get("name")
            if nome and not re.search(rf"\b{re.escape(nome)}\b", texto_consulta):
                avisos.append(f"{arquivo}: <field name=\"{nome}\"> não aparece no queryString")

    compilado = arquivo.with_suffix(".jasper")
    if not ignorado_pelo_git(compilado):
        avisos.append(f"{compilado}: não está no .gitignore (adicione *.jasper na pasta)")
    return erros, avisos


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    if not RAIZ.exists():
        logger.error("Execute a partir da raiz do repositório (onde existe %s).", RAIZ)
        return 2

    filtro = sys.argv[1] if len(sys.argv) > 1 else None
    templates = [RAIZ / filtro] if filtro else sorted(p for p in RAIZ.iterdir() if p.is_dir())
    total_erros, total_avisos, total_arquivos = 0, 0, 0
    for raiz_template in templates:
        if not (raiz_template / f"{raiz_template.name}.jrxml").exists():
            continue
        logger.info("\nTemplate %s", raiz_template.name)
        for arquivo in sorted(raiz_template.rglob("*.jrxml")):
            total_arquivos += 1
            erros, avisos = verificar_arquivo(arquivo, raiz_template)
            for erro in erros:
                logger.warning("  ERRO  %s", erro)
            for aviso in avisos:
                logger.info("  AVISO %s", aviso)
            total_erros += len(erros)
            total_avisos += len(avisos)

    logger.info(
        "\n%d arquivos .jrxml, %d erros, %d avisos.", total_arquivos, total_erros, total_avisos
    )
    return 1 if total_erros else 0


if __name__ == "__main__":
    sys.exit(main())
