"""Corre las pruebas de consola del MCP de Datamine (nunca live_*, que abren Studio RM) y guarda cada corrida en
_salidas/corridas/<prueba>.json (inicio, segundos, código, commit, líneas OK / FALLA) y la salida completa en .txt.
Mismo formato que el corredor del Mapa MinePlan MCP: las pruebas imprimen 'OK texto' / 'FALLA texto' y salen con 1 si algo falla.

Uso:
  .venv\\Scripts\\python.exe mapa\\correr_pruebas.py                 # todas las test_*.py
  .venv\\Scripts\\python.exe mapa\\correr_pruebas.py test_catalogo.py
  .venv\\Scripts\\python.exe mapa\\correr_pruebas.py --tope 600        # segundos por prueba (por defecto 900)
  .venv\\Scripts\\python.exe mapa\\correr_pruebas.py --vivo live_x.py   # una prueba viva (Studio RM; con permiso)
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TESTS = RAIZ / "datamine-mcp" / "tests"
PY = RAIZ / ".venv" / "Scripts" / "python.exe"
CORRIDAS = RAIZ / "_salidas" / "corridas"


def commit():
    def g(*a):
        return subprocess.run(["git", "-C", str(RAIZ)] + list(a), capture_output=True, text=True).stdout.strip()
    try:
        return {"commit": g("rev-parse", "--short", "HEAD"), "rama": g("branch", "--show-current"),
                "con_cambios": bool(g("status", "--porcelain", "--untracked-files=no"))}
    except OSError:
        return {}


def analizar(salida, codigo):
    ok, falla = [], []
    for l in salida.splitlines():
        s = l.rstrip()
        if s.startswith("OK "):
            ok.append(s[3:].strip())
        elif s.startswith("FALLA"):
            falla.append(s[5:].strip(" :"))
    mala = codigo != 0 or falla
    return {"ok": ok[:80], "falla": falla[:40], "resultado": ("TOPE" if codigo == "tope" else "FALLA") if mala else "OK"}


def correr(nombre, tope, vivo=False):
    ruta = TESTS / nombre
    if nombre.startswith("live_") and not vivo:
        return {"prueba": nombre, "omitida": "abre Studio RM: no se corre sin pedido del usuario"}
    if not ruta.exists():
        return {"prueba": nombre, "omitida": "no existe en datamine-mcp\\tests"}
    inicio, t0 = dt.datetime.now(), time.time()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    try:
        p = subprocess.run([str(PY), "-B", str(ruta)], cwd=str(RAIZ), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=tope, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        salida, codigo = p.stdout + ("\n[stderr]\n" + p.stderr[-4000:] if p.stderr.strip() else ""), p.returncode
    except subprocess.TimeoutExpired as e:
        salida = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        salida, codigo = salida + "\n[cortada a los %d s]" % tope, "tope"
    (CORRIDAS / (nombre[:-3] + ".txt")).write_text(salida, encoding="utf-8")
    return dict(analizar(salida, codigo), prueba=nombre, inicio=inicio.strftime("%Y-%m-%d %H:%M"),
                segundos=round(time.time() - t0, 1), codigo=codigo, mcp=commit())


def main():
    a = argparse.ArgumentParser()
    a.add_argument("pruebas", nargs="*")
    a.add_argument("--tope", type=int, default=900)
    a.add_argument("--vivo", action="store_true", help="permite live_* nombradas (abren Studio RM: solo con permiso del usuario)")
    o = a.parse_args()
    CORRIDAS.mkdir(parents=True, exist_ok=True)
    lista = o.pruebas or sorted(p.name for p in TESTS.glob("test_*.py"))
    malas = 0
    for n in lista:
        r = correr(n, o.tope, o.vivo and n in o.pruebas)
        (CORRIDAS / (n[:-3] + ".json")).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        print("%s %-28s %s %s s  (%d OK / %d FALLA)" % (time.strftime("%H:%M:%S"), n, r.get("resultado") or r.get("omitida"),
                                                     r.get("segundos", ""), len(r.get("ok", [])), len(r.get("falla", []))), flush=True)
        malas += r.get("resultado") not in ("OK", None)
    return 1 if malas else 0


if __name__ == "__main__":
    sys.exit(main())
