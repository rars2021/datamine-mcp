"""El inventario y los números que muestra el mapa coinciden con la instalación de Studio RM: versión del exe, 323 XML de
procesos, tabla oficial de 1 001 comandos, typelibs COM legibles y ayudas decompiladas."""
import glob
import json
import os
import sys
import xml.etree.ElementTree as ET

import win32api

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INV = os.path.join(RAIZ, "_inventario")
RM = r"C:\Program Files\Datamine\StudioRM"
fallas = 0


def check(cond, texto):
    global fallas
    print(("OK " if cond else "FALLA ") + texto)
    fallas += not cond


exe = os.path.join(RM, "Bin", "StudioRM.exe")
try:
    i = win32api.GetFileVersionInfo(exe, "\\")
    ver = "%d.%d.%d" % (i["FileVersionMS"] >> 16, i["FileVersionMS"] & 0xFFFF, i["FileVersionLS"] >> 16)
except Exception as e:  # noqa: BLE001
    ver = "ilegible (%s)" % e
check(ver.startswith("1.3.56"), "StudioRM.exe versión %s (el instalador registra 1.3.36; el exe es un parche posterior)" % ver)
xmls = glob.glob(os.path.join(RM, "Html", "commands", "*.xml"))
cmds = json.load(open(os.path.join(INV, "comandos.json"), encoding="utf-8"))
check(len(cmds) == 323 and len(xmls) >= 323, "procesos con XML: %d en el inventario, %d XML en Html\\commands" % (len(cmds), len(xmls)))
ns = "{http://www.datamine.co.uk/StudioCommands}"
tabla = list(ET.parse(os.path.join(RM, "Html", "scripting", "xml", "command_tableXML.xml")).getroot().iter(ns + "COMMAND"))
inv_tabla = json.load(open(os.path.join(INV, "tabla_comandos.json"), encoding="utf-8"))
check(len(tabla) == len(inv_tabla) == 1001, "tabla oficial de comandos: %d en Studio RM, %d en el inventario" % (len(tabla), len(inv_tabla)))
com = json.load(open(os.path.join(INV, "com_api.json"), encoding="utf-8"))
legibles = [t for t in com if "tipos" in t and any(x.get("miembros") for x in t["tipos"])]
check(len(com) >= 8 and len(legibles) >= 7, "typelibs de Datamine: %d registradas, %d con miembros legibles" % (len(com), len(legibles)))
rm = next((t for t in com if "Studio RM" in t["typelib"]), None)
check(rm is not None and len(rm.get("tipos", [])) == 65, "typelib de StudioRM.exe: %s tipos (métodos por leer: SYS_WIN32)" % (len(rm.get("tipos", [])) if rm else "sin"))
ayuda = r"C:\Datos-Rars\datamine-mcp\ayuda"
chm = [d for d in glob.glob(os.path.join(ayuda, "*")) if os.path.isdir(d) and not d.endswith("_chm") and os.listdir(d)]
check(len(chm) >= 40, "ayudas decompiladas: %d carpetas con contenido en %s" % (len(chm), ayuda))
check(os.path.isdir(os.path.join(ayuda, "StudioRM", "Command_Help")), "ayuda de comandos 3D presente (StudioRM\\Command_Help)")
sys.exit(1 if fallas else 0)
