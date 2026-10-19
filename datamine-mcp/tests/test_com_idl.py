"""Superficie COM de Studio RM desde los IDL de la ayuda (tools/extraer_idl.py -> _inventario/com_idl.json), sin Studio RM.
Contrasta lo extraído con dos fuentes independientes: las páginas Doxygen de cada interfaz (`index/interface*-members.html`,
otra salida del mismo IDL) y las typelibs binarias que sí se leen desde x64 (`_inventario/com_api.json`: DmFile.dll con
nombres, DISPID y get/put; StudioRM.exe con los nombres de sus 65 tipos). Comprueba que cada miembro tiene su fila en el mapa
y que la API de control que el gestor de instancia (V2) necesita está declarada. No abre Studio RM."""
import html
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
INV = os.path.join(RAIZ, "_inventario")
IDX = os.path.join(RAIZ, "KB_Datamine", "_ayuda_decompilada", "index")
MAPA = os.path.join(RAIZ, "datamine-mcp", "server", "recetas", "funciones.json")
fallas = 0


def check(cond, texto):
    global fallas
    print(("OK " if cond else "FALLA ") + texto)
    fallas += not cond


idl = json.load(open(os.path.join(INV, "com_idl.json"), encoding="utf-8"))
api = json.load(open(os.path.join(INV, "com_api.json"), encoding="utf-8"))
mapa = {f["id"]: f for f in json.load(open(MAPA, encoding="utf-8"))}

# 1. los 7 IDL, línea por línea
dif = []
for x in idl["idl"]:
    fuente = open(os.path.join(IDX, os.path.basename(x["fuente"])), encoding="utf-8", errors="replace").read()
    n_html = fuente.count('<div class="line">')
    texto = open(os.path.join(INV, "idl", x["nombre"] + ".idl"), encoding="utf-8").read()
    if n_html != x["lineas"] or texto.count("\n") != n_html:
        dif.append(x["nombre"])
check(len(idl["idl"]) == 7 and not dif, "%d IDL reconstruidos con todas sus líneas (%s)%s" % (
    len(idl["idl"]), ", ".join("%s %d" % (x["nombre"], x["lineas"]) for x in idl["idl"]), " · distintos: %s" % dif if dif else ""))
n_if, n_m = len(idl["interfaces"]), sum(len(i["miembros"]) for i in idl["interfaces"])
check(n_if >= 100 and n_m >= 1900, "%d interfaces con %d miembros, %d de eventos, %d coclases, %d enums" % (
    n_if, n_m, len(idl["dispinterfaces"]), len(idl["coclases"]), len(idl["enums"])))

# 2. contra las páginas Doxygen de miembros (otra salida del mismo IDL)
comparadas, malas = 0, []
for i in idl["interfaces"] + idl["dispinterfaces"]:
    pags = [f for f in os.listdir(IDX) if f.endswith("_1_1%s-members.html" % i["nombre"])]
    if not pags:
        continue
    t = open(os.path.join(IDX, pags[0]), encoding="utf-8", errors="replace").read()
    nombres = {html.unescape(m) for m in re.findall(r'<a class="el" href="[^"]*">([A-Za-z_]\w*)</a>', t)}
    nombres.discard(i["nombre"])
    propios = {m["nombre"] for m in i["miembros"]}
    comparadas += 1
    if not propios <= nombres:           # la página también lista lo heredado
        malas.append("%s (faltan en Doxygen: %s)" % (i["nombre"], sorted(propios - nombres)[:3]))
check(comparadas >= 90 and not malas, "miembros de %d interfaces = páginas Doxygen de la ayuda%s" % (
    comparadas, " · distintas: %s" % malas[:4] if malas else ""))

# 3. contra la typelib binaria de DmFile.dll (nombres, DISPID y get/put)
tl = next(t for t in api if t["typelib"].startswith("Datamine File"))
bin_if = {t["nombre"]: t for t in tl["tipos"] if t["tipo"] in ("dispatch", "interface")}
peor, n, extras = [], 0, set()
for i in idl["interfaces"]:
    b = bin_if.get(i["nombre"])
    if i["idl"] != "DmFile" or not b:
        continue
    clase = {"propget": "get", "propput": "put", "propputref": "putref", "method": "func"}
    a = {(m["nombre"], clase[m["clase"]], int(m["dispid"], 0) if m["dispid"] else None) for m in i["miembros"]}
    c = {(m["nombre"], m["clase"] if m["clase"] in ("get", "put", "putref") else "func", m.get("dispid")) for m in b["miembros"] if "clase" in m}
    n += len(c)
    if not c <= a:
        peor.append("%s: %d solo typelib" % (i["nombre"], len(c - a)))
    extras |= {m for m, _, _ in a - c}
check(n > 0 and not peor, "typelib registrada de DmFile (%s) ⊆ DmFile.idl en %d miembros (nombre, get/put, DISPID)%s" % (
    tl["ruta"], n, " · " + "; ".join(peor) if peor else ""))
# lo que el IDL trae de más: la typelib registrada es la copia de MinePlan; la DmFile de Datamine debe tenerlo
dm = open(r"C:\Program Files\Common Files\Datamine\Components\DmFile.dll", "rb").read()
ausentes = sorted(x for x in extras if x.encode() not in dm and x.encode("utf-16-le") not in dm)
check(not ausentes, "los %d miembros solo del IDL (%s) están en Common Files\\Datamine\\Components\\DmFile.dll%s" % (
    len(extras), ", ".join(sorted(extras)), " · ausentes %s" % ausentes if ausentes else ""))

# 4. coclases de Studio.idl = los 65 tipos de la typelib de StudioRM.exe
tl = next(t for t in api if t["typelib"].startswith("Datamine Studio RM"))
exe = {t["nombre"] for t in tl["tipos"]}
cocl = {c["nombre"] for c in idl["coclases"] if c["idl"] == "Studio"}
check(exe == cocl, "Studio.idl: %d coclases = los %d tipos de la typelib de StudioRM.exe%s" % (
    len(cocl), len(exe), "" if exe == cocl else " · solo exe %s, solo IDL %s" % (sorted(exe - cocl)[:4], sorted(cocl - exe)[:4])))

# 5. cada miembro tiene su fila en el mapa, definida o más
sin_fila = []
for i in idl["interfaces"]:
    canal = "archivo" if i["idl"] == "DmFile" else "com"
    for m in i["miembros"]:
        if m.get("restricted"):
            continue
        k = "%s:%s.%s%s" % (canal, i["nombre"], m["nombre"], {"propput": "[put]", "propputref": "[putref]"}.get(m["clase"], ""))
        if k not in mapa or mapa[k]["estado"] in ("planeado", "descartado"):
            sin_fila.append(k)
check(not sin_fila, "todos los miembros del IDL están en el mapa como definido o más%s" % (" · faltan %s" % sin_fila[:4] if sin_fila else ""))

# 6. la API de control que necesita el gestor de instancia (V2) y el servidor (V3)
ifs = {i["nombre"]: {m["nombre"] for m in i["miembros"]} for i in idl["interfaces"]}
necesarias = {
    "IDmApplication": {"Visible", "Left", "Top", "Right", "Bottom", "WindowHandle", "Version", "ParseCommand", "ExecuteCommand", "XMLCommand",
                       "PumpMessages", "CreateProject", "NewProject", "OpenProject", "ActiveProject", "OpenFile", "Quit", "ControlBars",
                       "Commands", "Options", "LockCommandLicense"},
    "IDmProject": {"AddFile", "RemoveFile", "ContainsFile", "RunMacroFile", "SetNameForMacro", "DBObjExists", "GetDBObjFilePath",
                   "SyncProjectWithFolder", "CloseNoSave", "Folder", "Data", "Design"},
}
faltan = {k: sorted(v - ifs.get(k, set())) for k, v in necesarias.items() if v - ifs.get(k, set())}
check(not faltan, "API de control declarada: %s%s" % ("; ".join("%s %d" % (k, len(v)) for k, v in necesarias.items()),
                                                     " · faltan %s" % faltan if faltan else ""))
print("NOTA interfaces de eventos (para avisos sin sondeo): %s" % ", ".join(sorted(d["nombre"] for d in idl["dispinterfaces"])[:20]))
sys.exit(1 if fallas else 0)
