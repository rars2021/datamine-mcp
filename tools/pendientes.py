"""Pendientes del mapa: conteo por canal y estado, y las próximas funciones candidatas (sin leer funciones.json entero).

Uso: .venv\\Scripts\\python.exe tools\\pendientes.py [canal] [n]
"""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPA = os.path.join(RAIZ, "datamine-mcp", "server", "recetas", "funciones.json")
# Prioridad: lo que alimenta el flujo de FLUJO.md primero.
PRIORIDAD = ["archivo", "proceso", "com", "modulo", "comando", "macro", "driver", "nativo", "net"]


def main():
    fs = json.load(open(MAPA, encoding="utf-8"))
    args = sys.argv[1:]
    n = int(args.pop()) if args and args[-1].isdigit() else 10
    canal = args[0] if args else None
    vivas = [f for f in fs if f["estado"] != "descartado"]
    reg = sum(f["estado"] == "registrado" for f in fs)
    print(f"mapa: {reg} registradas / {len(vivas)} vivas ({100 * reg / max(1, len(vivas)):.1f} %)")
    for c in PRIORIDAD:
        d = {}
        for f in fs:
            if f["canal"] == c:
                d[f["estado"]] = d.get(f["estado"], 0) + 1
        print(f"  {c:8} " + " · ".join(f"{k} {v}" for k, v in d.items()))
    flujo = open(os.path.join(RAIZ, "FLUJO.md"), encoding="utf-8").read() if os.path.exists(os.path.join(RAIZ, "FLUJO.md")) else ""
    cand = [f for f in fs if f["estado"] in ("definido", "planeado") and (not canal or f["canal"] == canal)]
    cand.sort(key=lambda f: (f["nombre"] not in flujo, f["estado"] != "definido",
                             PRIORIDAD.index(f["canal"]) if f["canal"] in PRIORIDAD else 99))
    print("candidatas (primero las que usa FLUJO.md):")
    for f in cand[:n]:
        print(f"  {f['id']:45} {f['estado']:9} {f['via'][:70]}")


if __name__ == "__main__":
    sys.exit(main())
