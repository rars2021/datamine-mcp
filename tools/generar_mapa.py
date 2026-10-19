"""Mapa de funciones de Datamine Studio RM: lo arma desde _inventario y lo FUSIONA con el existente.

Cada fila es una función real de Datamine que el MCP puede (o podría) usar:
  id       canal:nombre (p. ej. proceso:ESTIMA, comando:create-ramp-string, com:DmApplication)
  canal    proceso | comando | macro | com | archivo | modulo | driver | nativo | net
  estado   registrado (tool + prueba que pasa) · validado (probado a mano contra Datamine) ·
           definido (vía y firma conocidas) · planeado (existe, vía por descubrir) · descartado (razón técnica)
Las filas ya presentes conservan estado, tools, pruebas y nota: regenerar nunca baja un estado.

Uso: .venv\\Scripts\\python.exe tools\\generar_mapa.py
"""
import csv
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INV = os.path.join(RAIZ, "_inventario")
MAPA = os.path.join(RAIZ, "datamine-mcp", "server", "recetas", "funciones.json")
AYUDA = r"C:\Datos-Rars\datamine-mcp\ayuda\StudioRM"
ORDEN = {"descartado": 0, "planeado": 1, "definido": 2, "validado": 3, "registrado": 4}
MODULOS = {
    "MSO": ("Mineable Shape Optimizer v3 (tajeos)", "Bin\\stopeopt.exe · Bin\\MSO3\\MsoCore.dll · DmMineableShapeOptimizerX.dll"),
    "Decline_Optimizer": ("Decline Optimizer (rampas subterráneas)", "Bin\\DeclineOptimizer.dll · DmDeclineOptimizerU.dll"),
    "Reshaper": ("Reshaper: wireframe desde puntos", "ayuda Reshaper"),
    "Uniform_Conditioning": ("Condicionamiento uniforme (recursos recuperables)", "proceso UNIFCOND · LUNICOND"),
    "VR_Help": ("Visualizador VR / 3D", "Bin\\DmGuide.dll · VR\\"),
    "Stereonet": ("Estereonet", "Bin\\Datamine.Stereonet.Control.dll"),
}


def fila(id_, canal, nombre, desc, estado, via, origen):
    return {"id": id_, "canal": canal, "nombre": nombre, "desc": (desc or "")[:240], "estado": estado, "via": via,
            "origen": origen, "tools": [], "pruebas": [], "nota": ""}


def coclase_idl_previo(nombre):
    ruta = os.path.join(INV, "com_idl.json")
    if not os.path.exists(ruta):
        return None
    if not hasattr(coclase_idl_previo, "cache"):
        coclase_idl_previo.cache = {c["nombre"]: c for c in json.load(open(ruta, encoding="utf-8"))["coclases"]}
    return coclase_idl_previo.cache.get(nombre)


def desde_inventario():
    filas = []
    # Procesos (Html/commands/*.xml): firma completa conocida -> definido.
    for c in json.load(open(os.path.join(INV, "comandos.json"), encoding="utf-8")):
        n = c["nombre"]
        firma = " ".join([f"&{a['name']}" for a in c.get("archivos", [])][:6] + [f"*{a['name']}" for a in c.get("campos", [])][:4]
                         + [f"@{a['name']}" for a in c.get("parametros", [])][:6])
        filas.append(fila(f"proceso:{n}", "proceso", n, c.get("desc") or c.get("corto"), "definido",
                          f"ParseCommand('{n} {firma}')", f"Html\\commands\\{c.get('xml')}"))
    # Comandos interactivos (ayuda Command_Help): existen, falta saber si corren sin clics.
    d = os.path.join(AYUDA, "Command_Help")
    if os.path.isdir(d):
        for dp, _, fs in os.walk(d):
            for f in sorted(fs):
                b, e = os.path.splitext(f)
                if e.lower() != ".htm" or "COMMAND TABLE" in b.upper() or b.lower().startswith(("commandtable", "ribbon")):
                    continue
                filas.append(fila(f"comando:{b.lower()}", "comando", b.lower(), "", "planeado", "ParseCommand('<comando>') + respuestas",
                                  os.path.relpath(os.path.join(dp, f), AYUDA)))
    d = os.path.join(AYUDA, "Macro_Command_Help")
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            b, e = os.path.splitext(f)
            if e.lower() == ".htm":
                filas.append(fila(f"macro:!{b.upper()}", "macro", "!" + b.upper(), "", "planeado", "macro .mac por XRUN/NOXRUN",
                                  "Macro_Command_Help\\" + f))
    # COM
    for tl in json.load(open(os.path.join(INV, "com_api.json"), encoding="utf-8")):
        lib = tl["typelib"]
        corto = os.path.basename(tl.get("ruta", ""))
        for t in tl.get("tipos", []):
            if t["tipo"] in ("enum", "alias", "record", "coclass"):
                continue
            ui = corto.lower().endswith(".ocx")
            metodos = [m for m in t["miembros"] if "clase" in m]
            if t.get("error") or not metodos or ui:
                c_idl = coclase_idl_previo(t["nombre"])
                if c_idl and not ui:
                    defecto = next((x["nombre"] for x in c_idl["interfaces"] if x["default"] and not x["source"]), "")
                    filas.append(fila(f"com:{corto}:{t['nombre']}", "com", t["nombre"], c_idl["helpstring"] or t.get("ayuda") or lib,
                                      "definido", f"COM coclase {t['nombre']} (interfaz {defecto}: miembros en com:{defecto}.*)",
                                      f"{corto} · ayuda IDL {c_idl['idl']}.idl"))
                    continue
                filas.append(fila(f"com:{corto}:{t['nombre']}", "com", t["nombre"], t.get("ayuda") or lib, "planeado",
                                  f"COM {lib}" + (" (control de interfaz)" if ui else " (miembros por leer)"), corto))
                continue
            canal = "archivo" if "File" in lib else "com"
            for m in metodos:
                ps = ", ".join(p["nombre"] for p in m["params"])
                filas.append(fila(f"{canal}:{t['nombre']}.{m['nombre']}" + (f"[{m['clase']}]" if m["clase"] in ("put", "putref") else ""),
                                  canal, f"{t['nombre']}.{m['nombre']}", m.get("ayuda"), "definido",
                                  f"COM {t['nombre']}.{m['nombre']}({ps}) -> {m['retorno']}", corto))
    # COM desde los IDL de la ayuda (tools/extraer_idl.py): cubre la typelib SYS_WIN32 de StudioRM.exe, ilegible desde x64.
    ruta_idl = os.path.join(INV, "com_idl.json")
    idl = json.load(open(ruta_idl, encoding="utf-8")) if os.path.exists(ruta_idl) else {"interfaces": [], "coclases": []}
    for i in idl["interfaces"]:
        canal = "archivo" if i["idl"] == "DmFile" else "com"
        for m in i["miembros"]:
            if m.get("restricted"):
                continue
            ps = ", ".join("%s %s" % (p["tipo"], p["nombre"]) for p in m["params"])
            suf = {"propput": "[put]", "propputref": "[putref]"}.get(m["clase"], "")
            filas.append(fila(f"{canal}:{i['nombre']}.{m['nombre']}{suf}", canal, f"{i['nombre']}.{m['nombre']}",
                              m["helpstring"] or m["clase"], "definido", f"COM {i['nombre']}.{m['nombre']}({ps}) -> {m['retorno']}",
                              f"ayuda IDL {i['idl']}.idl"))
    # Tabla oficial de comandos (scripts\f4): comandos y procesos sin ayuda propia + miembros COM citados por scripting.
    ruta_tabla = os.path.join(INV, "tabla_comandos.json")
    tabla = json.load(open(ruta_tabla, encoding="utf-8")) if os.path.exists(ruta_tabla) else []
    ids = {f["id"] for f in filas}
    for c in tabla:
        n, tipo = c.get("Name", ""), c.get("Type", "")
        nota = c.get("V3Notes", "")
        if tipo == "Design" and f"comando:{n.lower()}" not in ids:
            filas.append(fila(f"comando:{n.lower()}", "comando", n.lower(), nota, "planeado",
                              "ParseCommand('<comando>') + respuestas", "Html\\scripting\\xml\\command_tableXML.xml"))
        elif tipo == "Process" and f"proceso:{n.upper()}" not in ids:
            filas.append(fila(f"proceso:{n.upper()}", "proceso", n.upper(), nota, "planeado",
                              "proceso sin XML de firma", "Html\\scripting\\xml\\command_tableXML.xml"))
        elif tipo == "Scripting" and c.get("V3ScriptCommand", "").startswith(("oDmApp.", "oScript.")):
            m = c["V3ScriptCommand"].split("=")[0].strip()
            filas.append(fila(f"com:script:{m}", "com", m, f"Reemplaza a {n} (Studio 2). {nota}".strip(), "definido",
                              f"COM {m}", "Html\\scripting\\xml\\command_tableXML.xml"))
    for k, (desc, via) in MODULOS.items():
        filas.append(fila(f"modulo:{k}", "modulo", k, desc, "planeado", via, f"ayuda StudioRM\\{k}"))
    # Drivers de formato (Data Source Drivers): un driver por formato con ayuda propia.
    for f in sorted(os.listdir(r"C:\Program Files\Datamine\Data Source Drivers")) if os.path.isdir(r"C:\Program Files\Datamine\Data Source Drivers") else []:
        b, e = os.path.splitext(f)
        if e.lower() == ".chm" and b not in ("DSD_Common_Topics", "ExpressionWizard"):
            filas.append(fila(f"driver:{b}", "driver", b, f"Importar/exportar formato {b}", "planeado",
                              "Data Source Drivers (DataProvider / DSDIE3)", f"Data Source Drivers\\{f}"))
    # Binarios propios: una fila por binario hasta desglosarlo.
    for b in csv.DictReader(open(os.path.join(INV, "binarios.csv"), encoding="utf-8")):
        if b["tercero"] == "1" or b["tipo"] not in ("nativo", "NET") or "StudioRM" not in b["ruta"]:
            continue
        if b["tipo"] == "nativo" and int(b["n_exports"] or 0) == 0 and not b["nombre"].lower().endswith(".exe"):
            continue
        canal = "net" if b["tipo"] == "NET" else "nativo"
        filas.append(fila(f"{canal}:{b['nombre']}", canal, b["nombre"], f"{b['producto']} {b['version']}".strip(), "planeado",
                          f"{b['n_exports']} exports" if canal == "nativo" else "ensamblado .NET",
                          b["ruta"].replace(r"C:\Program Files\Datamine\StudioRM" + "\\", "")))
    # Licencia, tipo, atajo y estado en Studio 3 de cada comando o proceso, según la tabla oficial.
    meta = {c.get("Name", "").lower(): c for c in tabla}
    for f in filas:
        if f["canal"] in ("comando", "proceso"):
            c = meta.get(f["nombre"].lower())
            if c:
                f["licencia"], f["atajo"] = c.get("License", ""), c.get("Quickkey", "")
                f["v3"] = c.get("V3Status", "").capitalize()
    return filas


def main():
    nuevo = desde_inventario()
    viejo = {}
    if os.path.exists(MAPA):
        viejo = {f["id"]: f for f in json.load(open(MAPA, encoding="utf-8"))}
    salida, vistos = [], set()
    for f in nuevo:
        if f["id"] in vistos:
            continue
        vistos.add(f["id"])
        v = viejo.get(f["id"])
        if v:
            for k in ("tools", "pruebas", "nota", "via", "desc", "origen"):  # lo que agregó un desglose no se pierde
                if v.get(k) and not (k in ("via", "desc", "origen") and "(miembros por leer)" in v.get("via", "")):
                    f[k] = v[k]
            if ORDEN.get(v.get("estado"), 0) >= ORDEN[f["estado"]] or v.get("estado") == "descartado":
                f["estado"] = v["estado"]
        salida.append(f)
    for i, v in viejo.items():  # filas agregadas a mano o por desglose: nunca se pierden
        if i not in vistos:
            salida.append(v)
    os.makedirs(os.path.dirname(MAPA), exist_ok=True)
    with open(MAPA, "w", encoding="utf-8") as fh:
        json.dump(salida, fh, ensure_ascii=False, indent=1)
    cuenta = {}
    for f in salida:
        cuenta.setdefault(f["canal"], {}).setdefault(f["estado"], 0)
        cuenta[f["canal"]][f["estado"]] += 1
    vivas = [f for f in salida if f["estado"] != "descartado"]
    reg = sum(f["estado"] == "registrado" for f in salida)
    print(f"funciones: {len(salida)} · vivas {len(vivas)} · registradas {reg} ({100 * reg / max(1, len(vivas)):.1f} %)")
    for c, d in sorted(cuenta.items()):
        print(f"  {c:9} " + " · ".join(f"{k} {v}" for k, v in sorted(d.items(), key=lambda x: -ORDEN[x[0]])))


if __name__ == "__main__":
    sys.exit(main())
