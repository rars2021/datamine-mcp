"""Sube a 'validado' las funciones que una prueba comprobó contra Datamine, leyendo su última corrida.

Solo si la corrida (_salidas/corridas/<prueba>.json, de mapa/correr_pruebas.py) es OK. Toma los ids entre corchetes de
cada línea 'OK [canal:función,...] texto'; si un id aparece también en una línea FALLA, no sube. Nunca baja estados:
una fila registrada o validada solo suma la prueba. La nota conserva lo que tenía y antepone 'Validado por <prueba>'.

Uso: .venv\\Scripts\\python.exe tools\\subir_por_prueba.py test_dmfile.py [--simular]
"""
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPA = os.path.join(RAIZ, "datamine-mcp", "server", "recetas", "funciones.json")
CORR = os.path.join(RAIZ, "_salidas", "corridas")
ID_RE = r"^\[((?:[^\[\]]|\[[a-z]+\])+)\]"  # admite ids con [put]
ORDEN = {"descartado": 0, "planeado": 1, "definido": 2, "validado": 3, "registrado": 4}


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    prueba, simular = sys.argv[1], "--simular" in sys.argv
    c = json.load(open(os.path.join(CORR, prueba[:-3] + ".json"), encoding="utf-8"))
    if c.get("resultado") != "OK":
        print("la corrida de %s no es OK (%s): no se sube nada" % (prueba, c.get("resultado") or c.get("omitida")))
        return 1
    ok, malos = {}, set()
    for l in c.get("ok", []):
        m = re.match(ID_RE + r"\s*(.*)", l)
        if m:
            for i in m.group(1).split(","):
                ok.setdefault(i.strip(), m.group(2)[:140])
    for l in c.get("falla", []):
        m = re.match(ID_RE, l)
        if m:
            malos |= {i.strip() for i in m.group(1).split(",")}
    fs = json.load(open(MAPA, encoding="utf-8"))
    idx = {f["id"]: f for f in fs}
    subidas, solo_prueba, faltan = [], [], []
    for i, texto in sorted(ok.items()):
        if i in malos:
            continue
        f = idx.get(i)
        if not f:
            faltan.append(i)
            continue
        if prueba not in f["pruebas"]:
            f["pruebas"] = sorted(set(f["pruebas"]) | {prueba})
        if ORDEN[f["estado"]] < ORDEN["validado"] and f["estado"] != "descartado":
            f["estado"] = "validado"
            f["nota"] = ("Validado por %s (%s): %s." % (prueba, c.get("inicio", ""), texto) + (" | " + f["nota"] if f.get("nota") else ""))
            subidas.append(i)
        else:
            solo_prueba.append(i)
    if not simular:
        with open(MAPA, "w", encoding="utf-8") as fh:
            json.dump(fs, fh, ensure_ascii=False, indent=1)
    print("%s%s: %d suben a validado, %d ya estaban validadas o registradas (suman la prueba), %d ids sin fila%s"
          % ("[simulación] " if simular else "", prueba, len(subidas), len(solo_prueba), len(faltan), (": " + ", ".join(faltan)) if faltan else ""))
    return 1 if faltan else 0


if __name__ == "__main__":
    sys.exit(main())
