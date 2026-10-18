"""Tablero del mapa de funciones con la interfaz de Studio RM -> _salidas/mapa/mapa_funciones.html (autocontenido).

Junta: el mapa (funciones.json), FLUJO.md (tareas y funciones que usan), ESTADO.md (siguientes y fallas),
tests/registro_pruebas.json (pruebas y comprobaciones) y _salidas/loop/loop.log (ciclos del loop).
Uso: .venv\\Scripts\\python.exe tools\\generar_tablero.py [--out ruta.html]
"""
import datetime
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPA = os.path.join(RAIZ, "datamine-mcp", "server", "recetas", "funciones.json")
PRUEBAS = os.path.join(RAIZ, "datamine-mcp", "tests", "registro_pruebas.json")
LOOP = os.path.join(RAIZ, "_salidas", "loop", "loop.log")
PLANTILLA = os.path.join(RAIZ, "tools", "tablero_plantilla.html")
OUT = os.path.join(RAIZ, "_salidas", "mapa", "mapa_funciones.html")
COD = {"registrado": "b", "validado": "g", "definido": "y", "planeado": "r", "descartado": "x"}

CANALES = {
    "archivo": "COM DmFile.DmTable / DmSchema: lee y escribe tablas .dm sin abrir Studio RM",
    "proceso": "proceso de Studio RM por línea de comando (&archivos *campos @parámetros)",
    "comando": "comando de diseño o 3D de Studio RM; muchos piden diálogo o clics",
    "com": "objeto COM de Studio RM o de sus componentes (oDmApp, ScriptHelper, DmRender…)",
    "macro": "lenguaje de macros de Datamine (.mac por XRUN/NOXRUN)",
    "modulo": "módulo con su propio motor: MSO, Decline Optimizer, Reshaper…",
    "driver": "Data Source Driver: importar y exportar otros formatos",
    "nativo": "binario nativo de Studio RM con exports: solo para descubrir",
    "net": "ensamblado .NET de Studio RM: solo para descubrir",
}
# Descripción de una licencia solo cuando sus propios comandos la dejan clara (command_tableXML.xml); el resto, solo el código.
LICENCIAS = {
    "CORE": "núcleo",
    "UGM": "diseño subterráneo según sus comandos (ramp-*, link-drive-*, secciones)",
    "WFM": "wireframes y DTM según sus comandos",
    "SCH": "secuenciamiento según sus comandos (mine-face, set-calendar)",
    "STP": "mallas de voladura según sus comandos (blast-layout)",
}
TOPICOS = [
    ("archivo", "Tablas .dm (DmFile)", "Lectura y escritura de tablas de Datamine sin abrir Studio RM: interfaz COM de DmFile.dll."),
    ("proceso", "Procesos", "Los procesos clásicos de Datamine (ESTIMA, HOLES3D, PROTOM…). Los que tienen XML traen su firma completa."),
    ("comando", "Comandos de diseño y 3D", "Comandos de la ventana Design/3D (strings, wireframes, rampas, evaluación), agrupados por licencia."),
    ("com", "Automatización COM", "Objetos de Studio RM y componentes que se manejan desde un script (oDmApp, ScriptHelper, DmRender…)."),
    ("macro", "Lenguaje de macros", "Instrucciones del lenguaje de macros (!IF, !LET, !FIELD…), corridas por XRUN o NOXRUN."),
    ("modulo", "Módulos", "Herramientas con motor propio: Mineable Shape Optimizer, Decline Optimizer, Reshaper, UC, VR, Stereonet."),
    ("driver", "Drivers de formato", "Importación y exportación: Surpac, MineSight, Vulcan, CAD, STL, GDAL, ESRI, ODBC…"),
    ("nativo", "Binarios nativos", "DLL y exe propios de Studio RM con exports; se desglosan al decompilar."),
    ("net", "Ensamblados .NET", "Ensamblados propios de Studio RM (MSO3, Stereonet, scripting)."),
]


def grupo(f):
    c = f["canal"]
    if c == "archivo":
        return f["nombre"].split(".")[0]
    if c in ("proceso", "comando"):
        return f.get("licencia") or "sin licencia en la tabla"
    if c == "com":
        o = f.get("origen", "")
        if "command_tableXML" in o:
            return "oDmApp / oScript (scripting)"
        return o or "otros"
    if c in ("nativo", "net"):
        return os.path.dirname(f.get("origen", "")) or "Bin"
    return {"macro": "Instrucciones", "modulo": "Módulos", "driver": "Formatos"}.get(c, c)


def flujo(filas):
    ids = {f["id"]: i for i, f in enumerate(filas)}
    bloques, actual = [], None
    for linea in open(os.path.join(RAIZ, "FLUJO.md"), encoding="utf-8"):
        m = re.match(r"^## (.+)", linea)
        if m:
            actual = {"titulo": m.group(1).strip(), "tareas": []}
            bloques.append(actual)
            continue
        m = re.match(r"^\| ([A-Z]\d\d) \|(.*)\|\s*$", linea)
        if not m or actual is None:
            continue
        cel = [c.strip() for c in m.group(2).split("|")]
        que, via, canal, tools, estado = (cel + [""] * 5)[:5]
        refs, extra = [], ""
        for tok in re.findall(r"`([^`]+)`", via):
            t = tok.split("(")[0].strip()
            for cand in (f"proceso:{t.upper()}", f"comando:{t.lower()}"):
                if cand in ids and ids[cand] not in refs:
                    refs.append(ids[cand])
            if t.startswith("DmFile"):
                n = sum(1 for f in filas if f["canal"] == "archivo" and f["estado"] in ("definido", "validado", "registrado"))
                extra = f"+ {n} funciones de DmFile definidas"
            if "stopeopt" in t:
                refs.append(ids["modulo:MSO"]) if "modulo:MSO" in ids else None
        for clave, mid in (("Decline Optimizer", "modulo:Decline_Optimizer"), ("MSO (", "modulo:MSO"),
                           ("driver SURPAC", "driver:SURPAC"), ("driver MineSight", "driver:MineSight"), ("driver TEXT", "driver:TEXT")):
            if clave in via and mid in ids and ids[mid] not in refs:
                refs.append(ids[mid])
        actual["tareas"].append({"id": m.group(1), "que": que, "via": via, "canal": canal, "tools": tools,
                                 "estado": estado or "falta", "refs": refs, "extra": extra})
    return [b for b in bloques if b["tareas"]]


def estado_md():
    sig, fal, sec = [], [], None
    p = os.path.join(RAIZ, "ESTADO.md")
    for linea in open(p, encoding="utf-8") if os.path.exists(p) else []:
        if linea.startswith("## "):
            sec = "sig" if "Siguientes" in linea else "fal" if "Fallas" in linea else None
            continue
        m = re.match(r"^\s*(?:\d+\.|-)\s+(.*)", linea)
        if m and sec == "sig":
            sig.append(m.group(1).strip())
        elif m and sec == "fal":
            fal.append(m.group(1).strip())
    return sig, fal


def ciclos():
    out, rama, proc, inicio = [], "", "", ""
    if not os.path.exists(LOOP):
        return out
    for linea in open(LOOP, encoding="utf-8", errors="ignore"):
        m = re.match(r"^(\S+ \S+)\s+=== loop en (\S+) desde", linea)
        if m:
            rama = m.group(2)
            continue
        m = re.match(r"^(\S+ \S+)\s+ciclo \d+/\d+ \((.+?)\)", linea)
        if m:
            proc = m.group(2)
            inicio = m.group(1)
            continue
        m = re.match(r"^(\S+ \S+)\s+ciclo (\d+)[: ](.*)", linea)
        if m and "/" not in m.group(2):
            txt = m.group(3).strip()
            res, _, resto = txt.partition(" | ")
            tur = re.search(r"(\d+) turnos", resto)
            cos = re.search(r"US\$ ([\d.,]+)", resto)
            out.append({"fecha": inicio or m.group(1), "rama": rama, "proc": proc, "res": res.strip(),
                        "turnos": tur.group(1) if tur else "", "costo": ("US$ " + cos.group(1)) if cos else ""})
    return out


def main():
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else OUT
    fs = json.load(open(MAPA, encoding="utf-8"))
    orden_c = [t[0] for t in TOPICOS]
    fs.sort(key=lambda f: (orden_c.index(f["canal"]) if f["canal"] in orden_c else 99))
    topicos, subidx = [], {}
    for ti, (canal, nombre, desc) in enumerate(TOPICOS):
        mine = [f for f in fs if f["canal"] == canal]
        cuenta = {}
        for f in mine:
            cuenta[grupo(f)] = cuenta.get(grupo(f), 0) + 1
        subs = sorted(cuenta, key=lambda s: (s != "CORE", s.startswith("sin licencia"), -cuenta[s]))
        topicos.append([nombre, desc, [s + (f" · {LICENCIAS[s]}" if s in LICENCIAS else "") for s in subs]])
        for si, s in enumerate(subs):
            subidx[(canal, s)] = (ti, si)
    filas = []
    for f in fs:
        ti, si = subidx.get((f["canal"], grupo(f)), (len(TOPICOS) - 1, 0))
        filas.append([COD.get(f["estado"], "r"), f["nombre"], f.get("desc", ""), f.get("via", ""), f["canal"], f.get("origen", ""),
                      f.get("nota", ""), f.get("licencia", ""), f.get("atajo", ""), f.get("v3", ""), f.get("tools", []),
                      f.get("pruebas", []), ti, si, f["id"]])
    sig, fal = estado_md()
    datos = {
        "generado": datetime.datetime.now().strftime("%d-%m-%Y %H:%M"),
        "version": "Datamine Studio RM 1.3.36 (64-bit)",
        "canales": CANALES, "licencias": LICENCIAS, "topicos": topicos, "filas": filas,
        "flujo": flujo(fs), "siguientes": sig, "fallas": fal,
        "pruebas": json.load(open(PRUEBAS, encoding="utf-8")) if os.path.exists(PRUEBAS) else [],
        "ciclos": ciclos(),
        "fuentes": [
            "`Html\\commands\\*.xml`: 323 procesos con archivos, campos y parámetros (`scripts/f2_comandos.py`).",
            "`Html\\scripting\\xml\\command_tableXML.xml`: 1 001 comandos con tipo, licencia, atajo y estado en Studio 3 (`scripts/f4_tabla_comandos.py`).",
            "Typelibs COM registradas: DmFile, ScriptHelper, DmRender, DSDIE3, InterfaceBroker; `StudioRM.exe` solo da nombres de tipo (`scripts/f1_com_api.py`).",
            "42 ayudas CHM decompiladas, 5 378 temas: Command_Help, Process_Help_XML, Macro_Command_Help, MSO, Decline_Optimizer (`scripts/f3_ayuda.py`).",
            "344 binarios con exports e imports (`scripts/f0_binarios.py`).",
            "FLUJO.md, ESTADO.md, `tests/registro_pruebas.json` y el log del loop.",
        ],
    }
    js = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = open(PLANTILLA, encoding="utf-8").read().replace("/*DATOS*/", js)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(html)
    print(f"{out} · {len(filas)} funciones · {sum(len(b['tareas']) for b in datos['flujo'])} tareas · "
          f"{len(datos['pruebas'])} pruebas · {len(datos['ciclos'])} ciclos · {len(html) // 1024} KB")


if __name__ == "__main__":
    sys.exit(main())
