"""F4 · Tabla oficial de comandos de Studio (Html/scripting/xml/command_tableXML.xml).

Por comando: tipo (Design, Visualizer…), licencia (CORE, ACV…), atajo, estado en Studio 3 (Unchanged, Replaced,
Obsolete…), comando de script que lo reemplaza y ejemplo. Sirve para saber qué se puede llamar por script y con qué licencia.

Salida: _inventario/tabla_comandos.json
Uso:    .venv\\Scripts\\python.exe scripts\\f4_tabla_comandos.py
"""
import collections
import json
import os
import sys
import xml.etree.ElementTree as ET

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INV = os.path.join(RAIZ, "_inventario")
XML = r"C:\Program Files\Datamine\StudioRM\Html\scripting\xml\command_tableXML.xml"
NS = "{http://www.datamine.co.uk/StudioCommands}"


def main():
    filas = []
    for c in ET.parse(XML).getroot().iter(NS + "COMMAND"):
        d = {e.tag.replace(NS, ""): (e.text or "").strip() for e in c}
        filas.append(d)
    with open(os.path.join(INV, "tabla_comandos.json"), "w", encoding="utf-8") as fh:
        json.dump(filas, fh, ensure_ascii=False, indent=1)
    print(f"comandos en la tabla: {len(filas)}")
    for k in ("Type", "License", "V3Status"):
        print(f"  {k}: " + " · ".join(f"{a} {b}" for a, b in collections.Counter(f.get(k, "") for f in filas).most_common()))
    print(f"  con V3ScriptCommand: {sum(1 for f in filas if f.get('V3ScriptCommand'))}")


if __name__ == "__main__":
    sys.exit(main())
