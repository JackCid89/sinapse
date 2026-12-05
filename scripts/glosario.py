#!/usr/bin/env python3
"""
SINAPSE · glosario.py — aplica el glosario en contexto a un número ya generado.

new-issue.py enlaza los términos al generar un número desde su JSON. Este
script hace lo mismo sobre el HTML de un número existente, en los dos idiomas:
enlaza la primera aparición de cada término en cada sección, añade la sección
«Glosario de este número» antes del pie y carga assets/glosario.js.

    python3 scripts/glosario.py --site . --numero 3          # aplica ES + EN
    python3 scripts/glosario.py --site . --numero 3 --dry    # solo informa

Fuente del glosario, por orden: --fuente, la clave "glosario" de
editorial/numero-NNN.json, o editorial/glosario-NNN.json. En los tres casos el
formato es {"es": [...], "en": [...]} con entradas
{"id", "termino", "def", "buscar": [formas tal como aparecen en el texto]}.

Es idempotente: quita los enlaces y el glosario anteriores antes de aplicar.
Sale con código 1 si un término no aparece en el texto, si ES y EN no comparten
los mismos ids o si una definición supera el máximo de palabras.
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

MAX_WORDS = 45
HERE = Path(__file__).resolve().parent

_spec = importlib.util.spec_from_file_location("new_issue", HERE / "new-issue.py")
ni = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ni)

TERM_LINK = re.compile(r'<a class="term" href="#def-[^"]+">(.*?)</a>', re.S)
GLOSARIO = re.compile(r'\n*  <section class="glosario" id="glosario">.*?</section>', re.S)
SCRIPT = re.compile(r'\n<script src="[^"]*assets/glosario\.js[^"]*" defer></script>')
SECTION = re.compile(r'<section class="sec[ "].*?</section>', re.S)
TOC_SCRIPT = re.compile(r'<script src="((?:\.\./)+)assets/toc-observer\.js\?v=([0-9a-z]+)" defer></script>')
FOOTER = '  <footer class="colofon">'


def load_source(site: Path, numero: int, explicit):
    n3 = str(numero).zfill(3)
    editorial = site.parent / "editorial"
    if explicit:
        return json.loads(Path(explicit).read_text(encoding="utf-8"))
    numero_json = editorial / f"numero-{n3}.json"
    if numero_json.exists():
        data = json.loads(numero_json.read_text(encoding="utf-8"))
        if data.get("es", {}).get("glosario"):
            return {"es": data["es"]["glosario"], "en": data["en"]["glosario"]}
    return json.loads((editorial / f"glosario-{n3}.json").read_text(encoding="utf-8"))


def strip(page: str) -> str:
    page = TERM_LINK.sub(r"\1", page)
    page = GLOSARIO.sub("", page)
    return SCRIPT.sub("", page)


def apply(page: str, glosario, lang: str) -> str:
    page = strip(page)
    page = SECTION.sub(lambda m: ni.link_terms(m.group(0), glosario), page)
    if page.count(FOOTER) != 1:
        raise SystemExit("no se encontró un único <footer class=\"colofon\">")
    page = page.replace(FOOTER, ni.render_glosario(glosario, lang) + "\n\n" + FOOTER)
    m = TOC_SCRIPT.search(page)
    if not m:
        raise SystemExit("no se encontró el script toc-observer.js para anclar glosario.js")
    tag = f'\n<script src="{m.group(1)}assets/glosario.js?v={m.group(2)}" defer></script>'
    return page[:m.end()] + tag + page[m.end():]


def audit(page: str, glosario):
    """Devuelve (enlaces por sección, términos sin enlazar, definiciones largas)."""
    per_section = {}
    for sec in SECTION.findall(page):
        sid = re.search(r'id="([^"]+)"', sec).group(1)
        per_section[sid] = len(re.findall(r'class="term"', sec))
    linked = set(re.findall(r'<a class="term" href="#def-([^"]+)"', page))
    unlinked = [g["id"] for g in glosario if g["id"] not in linked]
    long_defs = [g["id"] for g in glosario
                 if len(re.sub(r"<[^>]+>", " ", g["def"]).split()) > MAX_WORDS]
    return per_section, unlinked, long_defs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=".")
    ap.add_argument("--numero", type=int, required=True)
    ap.add_argument("--fuente", default=None)
    ap.add_argument("--dry", action="store_true", help="no escribe; solo informa")
    args = ap.parse_args()
    site = Path(args.site).resolve()
    n3 = str(args.numero).zfill(3)
    source = load_source(site, args.numero, args.fuente)

    problems = []
    ids = {lang: [g["id"] for g in source[lang]] for lang in ("es", "en")}
    if ids["es"] != ids["en"]:
        problems.append("ES y EN no tienen los mismos ids en el mismo orden")
    for lang, folder in (("es", site / "issues"), ("en", site / "en" / "issues")):
        files = sorted(folder.glob(f"n{n3}-*.html"))
        if len(files) != 1:
            raise SystemExit(f"se esperaba un archivo n{n3}-*.html en {folder}")
        page = apply(files[0].read_text(encoding="utf-8"), source[lang], lang)
        per_section, unlinked, long_defs = audit(page, source[lang])
        total = sum(per_section.values())
        print(f"{files[0].relative_to(site)}: {len(source[lang])} términos, {total} enlaces")
        print("   por sección:", per_section)
        if unlinked:
            problems.append(f"{lang}: términos que no aparecen en el texto: {', '.join(unlinked)}")
        if long_defs:
            problems.append(f"{lang}: definiciones de más de {MAX_WORDS} palabras: {', '.join(long_defs)}")
        if not args.dry:
            files[0].write_text(page, encoding="utf-8")
    for p in problems:
        print("   ✗", p)
    print("glosario:", "CON PROBLEMAS" if problems else ("revisado (sin escribir)" if args.dry else "aplicado"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
