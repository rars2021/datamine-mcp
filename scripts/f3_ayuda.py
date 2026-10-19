"""F3 · Decompila las ayudas CHM de Datamine (hh.exe -decompile) e indexa sus temas.

Salida: C:\\Datos-Rars\\datamine-mcp\\ayuda\\<chm>\\...   y   _inventario/ayuda_temas.csv (chm, archivo, título, palabras)
Uso:    .venv\\Scripts\\python.exe scripts\\f3_ayuda.py
"""
import csv
import glob
import html
import os
import re
import shutil
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INV = os.path.join(RAIZ, "_inventario")
DEST = r"C:\Datos-Rars\datamine-mcp\ayuda"
FUENTES = [r"C:\Program Files\Datamine\StudioRM\**\*.chm", r"C:\Program Files\Datamine\Data Source Drivers\**\*.chm",
           r"C:\Program Files (x86)\Datamine\Data Converter\*.chm", r"C:\Program Files (x86)\Datamine\Table Editor\*.chm"]


def main():
    os.makedirs(INV, exist_ok=True)
    chms = sorted({os.path.normcase(c): c for f in FUENTES for c in glob.glob(f, recursive=True)}.values())
    filas = []
    for chm in chms:
        nombre = os.path.splitext(os.path.basename(chm))[0]
        out = os.path.join(DEST, nombre)
        if not os.path.isdir(out) or not os.listdir(out):
            # hh.exe falla en silencio con rutas con espacios: se copia el chm a una ruta sin espacios.
            tmp = os.path.join(DEST, "_chm")
            os.makedirs(tmp, exist_ok=True)
            os.makedirs(out, exist_ok=True)
            copia = os.path.join(tmp, re.sub(r"\s+", "_", os.path.basename(chm)))
            shutil.copyfile(chm, copia)
            subprocess.run(["hh.exe", "-decompile", out, copia], timeout=600)
        n = 0
        for dp, _, fs in os.walk(out):
            for f in fs:
                if not f.lower().endswith((".htm", ".html")):
                    continue
                ruta = os.path.join(dp, f)
                with open(ruta, encoding="utf-8", errors="ignore") as fh:
                    t = fh.read()
                m = re.search(r"(?is)<title>(.*?)</title>", t)
                titulo = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip() if m else ""
                cuerpo = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
                palabras = len(re.sub(r"<[^>]+>", " ", cuerpo).split())
                filas.append({"chm": nombre, "archivo": os.path.relpath(ruta, DEST), "titulo": titulo,
                              "palabras": palabras})
                n += 1
        print(f"{nombre}: {n} temas")
    with open(os.path.join(INV, "ayuda_temas.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["chm", "archivo", "titulo", "palabras"])
        w.writeheader()
        w.writerows(filas)
    print(f"total: {len(chms)} chm, {len(filas)} temas")


if __name__ == "__main__":
    sys.exit(main())
