"""Coherencia del mapa de funciones: ids únicos, estados y canales válidos, registradas con tool y prueba, descartadas con
razón, procesos definidos con su XML en Studio RM, FLUJO.md sin nombres inventados y ningún estado más bajo que en el último commit."""
import json
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAPA = os.path.join(RAIZ, "datamine-mcp", "server", "recetas", "funciones.json")
CMD = r"C:\Program Files\Datamine\StudioRM\Html\commands"
ORDEN = {"descartado": 0, "planeado": 1, "definido": 2, "validado": 3, "registrado": 4}
CANALES = {"archivo", "proceso", "comando", "com", "macro", "modulo", "driver", "nativo", "net"}
fallas = 0


def check(cond, texto):
    global fallas
    print(("OK " if cond else "FALLA ") + texto)
    fallas += not cond


fs = json.load(open(MAPA, encoding="utf-8"))
ids = [f["id"] for f in fs]
check(len(ids) == len(set(ids)), "ids únicos: %d filas" % len(ids))
malos = [f["id"] for f in fs if f["estado"] not in ORDEN]
check(not malos, "estados válidos" + (": " + ", ".join(malos[:5]) if malos else ""))
malos = [f["id"] for f in fs if f["canal"] not in CANALES]
check(not malos, "canales válidos" + (": " + ", ".join(malos[:5]) if malos else ""))
malos = [f["id"] for f in fs if f["estado"] == "registrado" and not (f.get("tools") and f.get("pruebas"))]
check(not malos, "registradas con tool y prueba (%d registradas)" % sum(f["estado"] == "registrado" for f in fs))
malos = [f["id"] for f in fs if f["estado"] == "descartado" and "DESCARTADO:" not in f.get("nota", "")]
check(not malos, "descartadas con razón (%d descartadas)" % sum(f["estado"] == "descartado" for f in fs))
xml = [f for f in fs if f["canal"] == "proceso" and f["origen"].lower().endswith(".xml") and "command_table" not in f["origen"]]
sin = [f["id"] for f in xml if not os.path.exists(os.path.join(CMD, os.path.basename(f["origen"])))]
check(not sin, "procesos con XML: %d, todos presentes en Html\\commands" % len(xml) + (" (faltan %s)" % ", ".join(sin[:5]) if sin else ""))
nombres = {f["nombre"].lower() for f in fs}
flujo = open(os.path.join(RAIZ, "FLUJO.md"), encoding="utf-8").read()
tokens = set()
for fila in re.findall(r"^\| [A-Z]\d\d \|[^|]*\|([^|]*)\|", flujo, re.M):
    for t in re.findall(r"`([^`]+)`", fila):
        t = t.split("(")[0].strip()
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", t) and not t.startswith(("Dm", "Bin")):
            tokens.add(t)
inventados = sorted(t for t in tokens if t.lower() not in nombres)
check(not inventados, "FLUJO.md nombra %d procesos o comandos y todos están en el mapa" % len(tokens)
      + (" (no están: %s)" % ", ".join(inventados) if inventados else ""))
try:
    previo = subprocess.run(["git", "-C", RAIZ, "show", "HEAD:datamine-mcp/server/recetas/funciones.json"],
                            capture_output=True, text=True, encoding="utf-8").stdout
    antes = {f["id"]: f["estado"] for f in json.loads(previo)} if previo.strip() else {}
except (OSError, ValueError):
    antes = {}
ahora = {f["id"]: f["estado"] for f in fs}
bajadas = [i for i, e in antes.items() if i in ahora and ORDEN[ahora[i]] < ORDEN[e] and ahora[i] != "descartado"]
perdidas = [i for i in antes if i not in ahora]
check(not bajadas, "ningún estado bajó respecto del último commit (%d filas comparadas)" % len(antes)
      + (" (bajaron: %s)" % ", ".join(bajadas[:5]) if bajadas else ""))
check(not perdidas, "ninguna fila del último commit se perdió" + (" (%s)" % ", ".join(perdidas[:5]) if perdidas else ""))
sys.exit(1 if fallas else 0)
