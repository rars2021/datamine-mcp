"""F2 · Catálogo de comandos de proceso de Studio RM (Html/commands/*.xml + descripciones).

Cada comando se corre en Studio RM con la sintaxis  NOMBRE &ARCHIVO=x *CAMPO=y @PARAM=z
(&: archivos, *: campos, @: parámetros). Esa es la vía principal del MCP.

Salida: _inventario/comandos.json
Uso:    .venv\\Scripts\\python.exe scripts\\f2_comandos.py
"""
import glob
import html
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INV = os.path.join(RAIZ, "_inventario")
CMD = r"C:\Program Files\Datamine\StudioRM\Html\commands"


def texto(ruta, n=600):
    try:
        with open(ruta, encoding="utf-8", errors="ignore") as fh:
            t = fh.read()
    except OSError:
        return ""
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t).strip()[:n]


def main():
    comandos = []
    for x in sorted(glob.glob(os.path.join(CMD, "*.xml"))):
        try:
            r = ET.parse(x).getroot()
        except ET.ParseError as e:
            comandos.append({"nombre": os.path.basename(x)[:-4].upper(), "error": str(e)})
            continue
        if r.tag != "Command":
            continue
        a = r.attrib
        c = {"nombre": a.get("name", "").upper(), "corto": a.get("shortdesc", ""), "desc": a.get("desc", "").strip(),
             "xml": os.path.basename(x), "archivos": [], "campos": [], "parametros": []}
        for f in r.iter("File"):
            c["archivos"].append({k: (v.strip() if isinstance(v, str) else v) for k, v in f.attrib.items()})
        for f in r.iter("Field"):
            c["campos"].append({k: v.strip() for k, v in f.attrib.items() if k not in ("value",)})
        for p in r.iter("Parameter"):
            d = {k: v.strip() for k, v in p.attrib.items() if k not in ("value",)}
            ops = [{"valor": o.get("name"), "desc": o.get("desc", "").strip()} for o in p.iter("Option")]
            if ops:
                d["opciones"] = ops
            c["parametros"].append(d)
        fd = a.get("FullDescription")
        if fd:
            c["descripcion_htm"] = fd
            c["resumen"] = texto(os.path.join(CMD, "Descriptions", fd))
        comandos.append(c)
    with open(os.path.join(INV, "comandos.json"), "w", encoding="utf-8") as fh:
        json.dump(comandos, fh, ensure_ascii=False, indent=1)
    print(f"comandos: {len(comandos)}; con descripción: {sum('resumen' in c for c in comandos)}; "
          f"archivos {sum(len(c.get('archivos', [])) for c in comandos)}, "
          f"campos {sum(len(c.get('campos', [])) for c in comandos)}, "
          f"parámetros {sum(len(c.get('parametros', [])) for c in comandos)}")


if __name__ == "__main__":
    sys.exit(main())
