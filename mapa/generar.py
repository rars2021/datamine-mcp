"""Mapa del MCP de Datamine en el esquema neutro mapa-mcp/1 (el mismo del Mapa MinePlan MCP; ver su ESQUEMA.md).

Lee: datamine-mcp/server/recetas/funciones.json (mapa), FLUJO.md (tareas), ESTADO.md, datamine-mcp/tests/registro_pruebas.json
(inventarios y revisiones), _salidas/corridas/*.json (mapa/correr_pruebas.py), _salidas/eval/* (evaluaciones),
datamine-mcp/tests/casos_usuario.json, mapa/fuentes/flujo_minero.json (si existe) y _salidas/loop/loop.log.
Escribe: _salidas/mapa/datos/mapa.json, _salidas/mapa/index.html (offline) y _salidas/mapa/_artifact/index.html (para publicar).

Uso: .venv\\Scripts\\python.exe mapa\\generar.py [--out ruta.html]   (--out: copia extra del cuerpo para publicar)
"""
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
MAPA = RAIZ / "datamine-mcp" / "server" / "recetas" / "funciones.json"
TESTS = RAIZ / "datamine-mcp" / "tests"
SAL = RAIZ / "_salidas"
OUT = SAL / "mapa"
ESQUEMA = "mapa-mcp/1"

ESTADOS = {
    "registrado": {"corto": "b", "nombre": "Registrado", "color": "reg", "avance": True,
                   "desc": "El MCP la usa por una tool con prueba automática que pasa."},
    "validado": {"corto": "g", "nombre": "Validado", "color": "val", "avance": True,
                 "desc": "Probada a mano contra Datamine, aún sin tool."},
    "definido": {"corto": "y", "nombre": "Definido", "color": "def", "avance": True,
                 "desc": "Se conoce la vía y la firma (proceso con su XML, método COM, comando sin clics)."},
    "planeado": {"corto": "r", "nombre": "Planeado", "color": "pla", "avance": True,
                 "desc": "Existe en Studio RM (ayuda o tabla de comandos); falta saber cómo llamarla sin la interfaz."},
    "descartado": {"corto": "x", "nombre": "Descartado", "color": "des", "avance": False,
                   "desc": "Sin vía, con razón técnica comprobada. Fuera del porcentaje."},
}
ESTADOS_TAREA = {
    "vivo": {"nombre": "Vivo", "color": "val", "desc": "Probado en Studio RM con prueba automática."},
    "consola": {"nombre": "Consola", "color": "reg", "desc": "Prueba automática sin abrir Studio RM que usa la tool."},
    "manual": {"nombre": "Manual", "color": "def", "desc": "Probado a mano, sin prueba automática."},
    "definido": {"nombre": "Definido", "color": "def", "desc": "Vía de Datamine conocida en el mapa; sin tool ni prueba."},
    "planeado": {"nombre": "Planeado", "color": "pla", "desc": "La función existe en Studio RM; falta la vía."},
    "falta": {"nombre": "Falta", "color": "pla", "desc": "Sin prueba ni tool."},
    "fuera": {"nombre": "Fuera", "color": "des", "desc": "No lo hace Datamine o está fuera del alcance."},
}
ORDEN_TAREA = ["vivo", "consola", "manual", "definido", "planeado", "falta", "fuera"]
CANALES = {
    "archivo": "COM DmFile.DmTable / DmSchema: lee y escribe tablas .dm sin abrir Studio RM",
    "proceso": "proceso de Studio RM por línea de comando (&archivos *campos @parámetros)",
    "comando": "comando de diseño o 3D de Studio RM; muchos piden diálogo o clics",
    "com": "objeto COM de Studio RM o de sus componentes (oDmApp, ScriptHelper, DmRender…)",
    "macro": "lenguaje de macros de Datamine (.mac por XRUN/NOXRUN)",
    "modulo": "módulo con motor propio: MSO, Decline Optimizer, Reshaper…",
    "driver": "Data Source Driver: importar y exportar otros formatos",
    "nativo": "binario nativo de Studio RM con exports: solo para descubrir",
    "net": "ensamblado .NET de Studio RM: solo para descubrir",
}
LICENCIAS = {"CORE": "núcleo", "UGM": "diseño subterráneo (según sus comandos)", "WFM": "wireframes y DTM (según sus comandos)",
             "SCH": "secuenciamiento (según sus comandos)", "STP": "mallas de voladura (según sus comandos)"}
GRUPOS = [  # canal, título, subtítulo
    ("archivo", "Tablas .dm (DmFile)", "Leer y escribir tablas de Datamine sin abrir Studio RM"),
    ("proceso", "Procesos", "ESTIMA, HOLES3D, PROTOM… · por licencia"),
    ("comando", "Comandos de diseño y 3D", "Strings, wireframes, rampas, evaluación · por licencia"),
    ("com", "Automatización COM", "oDmApp, ScriptHelper, DmRender, DSDIE3"),
    ("macro", "Lenguaje de macros", "!IF, !LET, !FIELD… por XRUN / NOXRUN"),
    ("modulo", "Módulos", "MSO, Decline Optimizer, Reshaper, UC, VR"),
    ("driver", "Drivers de formato", "Surpac, MineSight, Vulcan, CAD, STL, GDAL…"),
    ("nativo", "Binarios nativos", "DLL y exe de Studio RM con exports"),
    ("net", "Ensamblados .NET", "MSO3, Stereonet, scripting"),
]
CARRILES = {"A": "datos", "B": "geo", "C": "geo", "D": "geo", "E": "geo", "F": "ug", "G": "ug"}
DEPENDE = {"B": ["A"], "C": ["B"], "D": ["C"], "E": ["D"], "F": ["C", "E"], "G": ["F"]}


def leer(p, defecto=""):
    try:
        return Path(p).read_text(encoding="utf-8-sig")
    except OSError:
        return defecto


def cargar_json(p, defecto):
    try:
        return json.loads(leer(p)) if Path(p).exists() else defecto
    except ValueError:
        return defecto


def sid(s):
    """Id seguro para enlaces profundos de la plantilla (letras, dígitos, . _ -)."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", s.replace(":", "."))


def grupo_de(f):
    c = f["canal"]
    if c == "archivo":
        return f["nombre"].split(".")[0]
    if c in ("proceso", "comando"):
        return f.get("licencia") or "sin licencia en la tabla"
    if c == "com":
        o = f.get("origen", "")
        return "oDmApp / oScript (scripting)" if "command_tableXML" in o else (o or "otros")
    if c in ("nativo", "net"):
        return os.path.dirname(f.get("origen", "")) or "Bin"
    return {"macro": "Instrucciones", "modulo": "Módulos", "driver": "Formatos"}.get(c, c)


def armar_funciones(fs):
    grupos, funciones, usados = [], [], set()
    for gi, (canal, titulo, sub) in enumerate(GRUPOS):
        mine = [f for f in fs if f["canal"] == canal]
        cuenta = {}
        for f in mine:
            cuenta[grupo_de(f)] = cuenta.get(grupo_de(f), 0) + 1
        orden = sorted(cuenta, key=lambda s: (s != "CORE", s.startswith("sin licencia"), -cuenta[s]))
        gid = "g%02d" % gi
        secs = [{"id": "%s.%02d" % (gid, si), "titulo": s + (" · " + LICENCIAS[s] if s in LICENCIAS else "")} for si, s in enumerate(orden)]
        grupos.append({"id": gid, "titulo": titulo, "subtitulo": sub, "secciones": secs})
        for f in mine:
            i = sid(f["id"])
            while i in usados:
                i += "_"
            usados.add(i)
            si = orden.index(grupo_de(f))
            extra = {k: v for k, v in (("licencia", f.get("licencia", "")), ("atajo", f.get("atajo", "")),
                                       ("studio3", f.get("v3", "")), ("via", f.get("via", "")), ("descripcion", f.get("desc", ""))) if v}
            funciones.append({"id": i, "nombre": f["nombre"], "estado": f["estado"], "grupo": gid, "seccion": secs[si]["id"],
                              "canal": f["canal"], "origen": f.get("origen", ""),
                              "nota": f.get("nota") or f.get("desc", "") or f.get("via", ""),
                              "tools": f.get("tools", []), "recetas": [], "prompts": [], "componentes": [],
                              "pruebas": f.get("pruebas", []), "extra": extra, "_mapa": f["id"]})
    return grupos, funciones


def cargar_flujo(funciones):
    por_mapa = {f["_mapa"]: f for f in funciones}
    bloques, actual = [], None
    for linea in leer(RAIZ / "FLUJO.md").splitlines():
        m = re.match(r"^## ([A-Z]) · (.+)", linea)
        if m:
            actual = {"id": m.group(1), "titulo": m.group(2).strip(), "tareas": []}
            bloques.append(actual)
            continue
        m = re.match(r"^\| ([A-Z]\d\d) \|(.*)\|\s*$", linea)
        if not m or actual is None:
            continue
        que, via, canal, tools, estado = ([c.strip() for c in m.group(2).split("|")] + [""] * 5)[:5]
        refs, nombres = [], []
        for tok in re.findall(r"`([^`]+)`", via):
            t = tok.split("(")[0].strip()
            for cand in ("proceso:" + t.upper(), "comando:" + t.lower()):
                if cand in por_mapa and por_mapa[cand]["id"] not in refs:
                    refs.append(por_mapa[cand]["id"])
                    nombres.append(por_mapa[cand]["nombre"])
        for clave, mid in (("Decline Optimizer", "modulo:Decline_Optimizer"), ("MSO", "modulo:MSO"),
                           ("driver SURPAC", "driver:SURPAC"), ("driver MineSight", "driver:MineSight"), ("driver TEXT", "driver:TEXT")):
            if clave in via and mid in por_mapa and por_mapa[mid]["id"] not in refs:
                refs.append(por_mapa[mid]["id"])
                nombres.append(por_mapa[mid]["nombre"])
        if "DmFile" in via:
            for f in funciones:
                if f["canal"] == "archivo" and f["nombre"].split(".")[0] in ("DmTable", "DmSchema") and f["id"] not in refs:
                    refs.append(f["id"])
        pr = re.findall(r"`([a-z0-9_]+\.py)`", tools)
        actual["tareas"].append({"id": m.group(1), "que": que, "motor": via, "tools": [x for x in re.findall(r"`([a-z0-9_]+)`", tools) if not x.endswith("_py")],
                                 "estado": estado if estado in ESTADOS_TAREA else "falta", "estado_texto": estado,
                                 "pruebas": pr, "html": "", "funciones": refs, "nombres": nombres, "capturas": [], "nota": canal})
    return [b for b in bloques if b["tareas"]]


def estado_por_funciones(ids, fmap):
    est = [fmap[i]["estado"] for i in ids if i in fmap]
    if not est:
        return None
    if all(e in ("registrado", "validado") for e in est):
        return "consola"
    if all(e in ("registrado", "validado", "definido") for e in est):
        return "definido"
    return "planeado"


def minero_desde_flujo(bloques, fmap):
    """Flujo minero mínimo: una etapa por bloque de FLUJO.md (hasta que haya mapa/fuentes/flujo_minero.json)."""
    etapas = []
    for b in bloques:
        subs = []
        for t in b["tareas"]:
            e = t["estado"]
            origen = "FLUJO.md " + t["id"]
            ef = estado_por_funciones(t["funciones"], fmap)
            if e == "falta" and ef in ("definido", "consola"):
                e, origen = ef, "mapa de funciones (FLUJO.md %s dice falta)" % t["id"]
            subs.append({"id": t["id"].lower(), "que": t["que"], "entradas": "", "salidas": "", "mineplan": re.sub(r"`", "", t["motor"]),
                         "tools": t["tools"], "funciones": t["nombres"], "funciones_ids": t["funciones"], "flujo": [t["id"]],
                         "estado": e, "origen_estado": origen, "pruebas": t["pruebas"], "capturas": []})
        cnt = {}
        for s in subs:
            cnt[s["estado"]] = cnt.get(s["estado"], 0) + 1
        etapas.append({"id": b["id"], "carril": CARRILES.get(b["id"], "geo"), "titulo": b["titulo"], "corto": b["titulo"].split(" ")[0],
                       "resumen": "%d tareas de FLUJO.md, bloque %s." % (len(subs), b["id"]), "entradas": [], "salidas": [],
                       "depende": DEPENDE.get(b["id"], []), "cuenta": cnt, "subtareas": subs})
    return {"titulo": "Del dato de sondaje al diseño subterráneo", "fuente": "FLUJO.md",
            "carriles": [{"id": "datos", "titulo": "Datos"}, {"id": "geo", "titulo": "Geología y recursos"},
                         {"id": "ug", "titulo": "Subterráneo e integración"}], "etapas": etapas}


def enlazar_minero(minero, funciones, fmap, tareas):
    """flujo_minero.json trae nombres de funciones: aquí se pasan a ids, se deduce el estado que falte y se cuenta por etapa."""
    por_nombre = {}
    for f in funciones:
        por_nombre.setdefault(f["nombre"].lower(), []).append(f["id"])
    for e in minero.get("etapas", []):
        for s in e["subtareas"]:
            ids = []
            for n in s.get("funciones", []):
                ids += [i for i in por_nombre.get(n.lower(), []) if i not in ids]
            s["funciones_ids"] = ids
            s.setdefault("pruebas", [])
            s.setdefault("capturas", [])
            dedu = estado_por_funciones(ids, fmap)
            fl = [tareas[x] for x in s.get("flujo", []) if x in tareas]
            if s.get("estado"):
                s["origen_estado"] = "fijado en mapa/fuentes/flujo_minero.json"
                if dedu and s["estado"] not in ("fuera",) and ORDEN_TAREA.index(dedu) < ORDEN_TAREA.index(s["estado"]):
                    s["discrepancia"] = "el mapa ya da '%s' para sus funciones; el archivo dice '%s'" % (dedu, s["estado"])
            elif fl:
                s["estado"] = max((t["estado"] for t in fl), key=ORDEN_TAREA.index)
                s["origen_estado"] = "FLUJO.md " + ", ".join(t["id"] for t in fl)
            else:
                s["estado"] = dedu or "falta"
                s["origen_estado"] = "mapa de funciones" if dedu else "sin función en el mapa"
        cnt = {}
        for s in e["subtareas"]:
            cnt[s["estado"]] = cnt.get(s["estado"], 0) + 1
        e["cuenta"] = cnt


def cargar_estado():
    t = leer(RAIZ / "ESTADO.md")
    secc, actual = {"_": []}, "_"
    for linea in t.splitlines():
        if linea.startswith("## "):
            actual = linea[3:].strip().lower()
            secc[actual] = []
        else:
            secc[actual].append(linea)
    cab = "\n".join(secc["_"])
    fecha = re.search(r"#\s*Estado\s*—\s*(.+)", cab)

    def items(nombre, patron):
        for k, v in secc.items():
            if k.startswith(nombre):
                return [re.sub(patron, "", l).strip() for l in v if re.match(patron, l)]
        return []
    return {"fecha": fecha.group(1).strip() if fecha else "",
            "resumen": [p.strip() for p in re.split(r"\n\s*\n", cab) if p.strip() and not p.strip().startswith("#")],
            "siguientes": items("siguientes", r"^\d+\.\s+"), "fallas": items("fallas", r"^-\s+")}


def cargar_ciclos(ruta):
    ciclos, rama, inicio, loops = [], "", {}, []
    for linea in leer(ruta).splitlines():
        m = re.match(r"^﻿?(\S+ \S+)\s+(.*)$", linea)
        if not m:
            continue
        fecha, txt = m.groups()
        g = re.match(r"=== loop (?:del mapa )?en (\S+) desde (\w+): (.*)", txt)
        if g:
            rama = g.group(1)
            loops.append({"inicio": fecha, "rama": rama, "base": g.group(2), "plan": g.group(3), "fin": ""})
            continue
        g = re.match(r"=== fin tras ([\d.,]+) h", txt)
        if g and loops:
            loops[-1].update(fin=fecha, horas=g.group(1))
            continue
        g = re.match(r"ciclo (\d+)/(\d+) \(([^)]+)\)", txt)
        if g:
            inicio[(rama, g.group(1))] = (fecha, g.group(3))
            continue
        g = re.match(r"ciclo (\d+): (.*?)(?: \| ([\d,.]+) s, (\d+) turnos, costo equivalente US\$ ([\d.,]+))?$", txt)
        if g:
            f0, proc = inicio.get((rama, g.group(1)), (fecha, ""))
            res = g.group(2).strip()
            ciclos.append({"inicio": f0, "fin": fecha, "rama": rama, "n": int(g.group(1)), "proc": proc, "resultado": res,
                           "segundos": float(g.group(3).replace(",", "")) if g.group(3) else None,
                           "turnos": int(g.group(4)) if g.group(4) else None,
                           "costo": float(g.group(5).replace(",", "")) if g.group(5) else None,
                           "clase": "ok" if res.startswith("CICLO_OK") else ("falla" if re.search(r"FALLA|cortado|sin JSON", res) else "nd")})
    for l in loops:
        l["en_curso"] = not l["fin"]
    return ciclos, loops


def cargar_corridas():
    out = {}
    for f in glob.glob(str(SAL / "corridas" / "*.json")):
        d = cargar_json(f, None)
        if d and d.get("prueba"):
            out[d["prueba"]] = d
    return out


def cargar_evaluaciones():
    evs = []
    for d in sorted(glob.glob(str(SAL / "eval" / "*"))):
        pr = cargar_json(Path(d) / "resultados.json", None)
        if not pr:
            continue
        inf = leer(Path(d) / "informe.md")
        cab = re.search(r"modelo (\S+) / esfuerzo (\S+), toolset (\S+):", inf)
        evs.append({"id": Path(d).name, "fecha": dt.datetime.strptime(Path(d).name, "%Y%m%d_%H%M%S").strftime("%Y-%m-%d %H:%M"),
                    "modelo": cab.group(1) if cab else "", "esfuerzo": cab.group(2) if cab else "", "toolset": cab.group(3) if cab else "",
                    "aciertos": sum(1 for p in pr if p.get("ok")), "total": len(pr),
                    "llamadas": round(sum(len(p.get("tools", [])) for p in pr) / max(1, len(pr)), 1),
                    "costo": round(sum(p.get("costo_usd", 0) or 0 for p in pr), 2),
                    "preguntas": [{"n": p["n"], "pregunta": p["pregunta"], "esperado": p["esperado"], "respuesta": p["respuesta"],
                                   "ok": p["ok"], "tools": p.get("tools", []), "errores": p.get("tool_errors", 0),
                                   "segundos": p.get("segundos")} for p in pr]})
    return evs


def docstring(p):
    m = re.search(r'^[^"\']*?[rR]?("""|\'\'\')(.*?)\1', leer(p), re.S)
    return " ".join(m.group(2).split())[:300] if m else ""


def git():
    def g(*a):
        try:
            return subprocess.run(["git", "-C", str(RAIZ)] + list(a), capture_output=True, text=True, encoding="utf-8").stdout.strip()
        except OSError:
            return ""
    return {"commit": g("rev-parse", "--short", "HEAD"), "rama": g("branch", "--show-current"),
            "fecha": g("log", "-1", "--format=%cd", "--date=format:%Y-%m-%d %H:%M"),
            "ultimos": [l for l in g("log", "-8", "--format=%h|%cd|%s", "--date=format:%Y-%m-%d %H:%M").splitlines() if l]}


def numeros_ciclos(informes):
    """Caso Scooplab: ciclo de acarreo por caso (tesis, Excel, Scooplab, Datamine) en los informes de F07 y F09."""
    p = SAL / "ciclos" / "scooplab_dorado.json"
    if not p.exists():
        return
    dor = json.loads(leer(p))
    dm = {}
    proyectos = sorted((SAL / "ciclos").glob("proyecto_*/ciclos.dm"))
    if proyectos:
        sys.path.insert(0, str(TESTS))
        import _dm_formato as F
        r = F.leer(str(proyectos[-1]))
        nom = [c["nombre"] for c in r["campos"]]
        for f in r["filas"]:
            x = dict(zip(nom, f))
            dm[(int(x["CASO"]), int(x["EQUIPO"]))] = x["CICLO"]
    filas = []
    for n, e in sorted(dor["equipos"].items(), key=lambda kv: not kv[1]["seleccionado"]):
        for i, c in enumerate(dor["casos"], 1):
            r = e["casos"][c["id"]]
            d = dm.get((i, int(n)))
            filas.append({"prueba": "%s · %s" % (e["modelo"], c["id"]),
                          "texto": "ciclo min: tesis %.1f · Excel %.2f · Scooplab %.3f · Datamine %s | ida %.2f m, vuelta %.2f m, desnivel %+.2f m" % (
                              dor["tesis"]["ciclo_min"], dor["excel"]["ciclo_min"], r["ciclo"], "%.3f" % d if d is not None else "pendiente (F09, Studio RM)",
                              r["d_acarreo"], r["d_retorno"], r["desnivel"])})
    for inf in informes:
        if inf["id"] in ("F07", "F09"):
            inf["numeros"] = filas + inf["numeros"]
            inf["validado_contra"] = "motor de Scooplab (_salidas/ciclos/scooplab_dorado.json); tesis PDF 72-73; Excel B34. Trazos de diseño, no topografía."


def armar():
    fs = json.loads(leer(MAPA))
    grupos, funciones = armar_funciones(fs)
    fmap = {f["id"]: f for f in funciones}
    bloques = cargar_flujo(funciones)
    tareas = {t["id"]: dict(t, bloque=b["id"]) for b in bloques for t in b["tareas"]}
    minero = cargar_json(AQUI / "fuentes" / "flujo_minero.json", None)
    if minero:
        enlazar_minero(minero, funciones, fmap, tareas)
    else:
        minero = minero_desde_flujo(bloques, fmap)
    corridas = cargar_corridas()
    ciclos, loops = cargar_ciclos(SAL / "loop" / "loop.log")
    estado = cargar_estado()
    avisos = []

    # pruebas: archivos de datamine-mcp/tests (con su corrida) + comprobaciones del registro (inventarios, CLI, revisiones)
    pruebas = {}
    for p in sorted(TESTS.glob("test_*.py")) + sorted(TESTS.glob("live_*.py")):
        pruebas[p.name] = {"id": p.name, "tipo": "vivo" if p.name.startswith("live_") else "consola", "descripcion": docstring(p),
                           "tareas": [t["id"] for t in tareas.values() if p.name in t["pruebas"]], "subtareas": [],
                           "funciones": sum(1 for f in funciones if p.name in f["pruebas"]), "existe": True,
                           "corrida": corridas.get(p.name) or ({"omitida": "abre Studio RM"} if p.name.startswith("live_") else None)}
    for t in tareas.values():
        for p in t["pruebas"]:
            if p not in pruebas:
                avisos.append("FLUJO %s: la prueba %s no existe en datamine-mcp/tests" % (t["id"], p))
    for i, r in enumerate(cargar_json(TESTS / "registro_pruebas.json", [])):
        pid = "reg%02d_%s" % (i + 1, sid(r["prueba"].split(" ")[0])[:40])
        res = {"OK": "OK", "PARCIAL": "FALLA", "OBS": "FALLA", "FALLA": "FALLA"}.get(r["resultado"], r["resultado"])
        lineas = [x.strip() for x in re.split(r";\s*|\.\s+", r["numeros"]) if x.strip()]
        pruebas[pid] = {"id": pid, "tipo": r["tipo"], "descripcion": "%s (%s). Fuente: %s" % (r["prueba"], r["resultado"], r["fuente"]),
                        "tareas": [], "subtareas": [], "funciones": 0, "existe": True,
                        "corrida": {"inicio": r["fecha"], "segundos": None, "codigo": 0 if res == "OK" else 1, "resultado": res,
                                    "ok": lineas if res == "OK" else [], "falla": [] if res == "OK" else lineas}}

    # informes: uno por tarea, solo desde las fuentes (nada redactado todavía)
    informes = []
    for t in tareas.values():
        corr = [corridas[p] for p in t["pruebas"] if p in corridas]
        if t["estado"] == "fuera":
            resultado, clase = "fuera del alcance de Datamine", "nd"
        elif not t["pruebas"]:
            resultado, clase = "sin prueba", "falla"
        elif corr:
            malas = [c for c in corr if c.get("resultado") != "OK"]
            resultado, clase = ("PASA", "ok") if not malas else ("FALLA en " + ", ".join(c["prueba"] for c in malas), "falla")
        else:
            resultado, clase = "sin corrida registrada", "nd"
        nf = [fmap[i] for i in t["funciones"] if i in fmap]
        cnt = {}
        for f in nf:
            cnt[f["estado"]] = cnt.get(f["estado"], 0) + 1
        informes.append({
            "id": t["id"], "titulo": t["que"], "bloque": t["bloque"], "estado_tarea": t["estado"],
            "que_se_hizo": "Todavía nada: la tarea no tiene tool ni prueba. Vía prevista en Studio RM: %s." % re.sub(r"`", "", t["motor"]),
            "pasos": [], "numeros": [{"prueba": "mapa de funciones", "texto": "%d funciones del mapa: %s" % (len(nf), ", ".join("%d %s" % (v, k) for k, v in cnt.items()) or "ninguna")}],
            "validado_contra": "", "trampas": [f["nombre"] + ": " + f["nota"] for f in nf if "interacción" in f.get("nota", "")][:6],
            "resultado": resultado, "clase": clase, "tiempo_s": round(sum(c.get("segundos") or 0 for c in corr), 1) if corr else None,
            "evidencia_previa": "", "corridas": [{"prueba": c["prueba"], "inicio": c.get("inicio"), "segundos": c.get("segundos"),
                                                  "resultado": c.get("resultado"), "mcp": c.get("mcp", {})} for c in corr],
            "pruebas": t["pruebas"], "tools": t["tools"], "motor": t["motor"], "capturas": [], "conclusion": "",
            "autor": "mapa/generar.py (desde FLUJO.md y el mapa; sin redactar)", "redactado": False})

    numeros_ciclos(informes)

    cnt = {}
    for f in funciones:
        cnt[f["estado"]] = cnt.get(f["estado"], 0) + 1
    vivas = sum(v for k, v in cnt.items() if ESTADOS[k]["avance"])
    reg = cnt.get("registrado", 0) + cnt.get("validado", 0)
    ft = {}
    for t in tareas.values():
        ft[t["estado"]] = ft.get(t["estado"], 0) + 1
    con_corrida = [p for p in pruebas.values() if p["corrida"] and not p["corrida"].get("omitida")]
    tools = sorted({tl for f in funciones for tl in f["tools"]} | {tl for t in tareas.values() for tl in t["tools"]})
    gm = git()
    meta = {
        "esquema": ESQUEMA, "producto": "Studio RM", "version": "Datamine Studio RM 1.3.56 (exe; instalador 1.3.36)", "mcp": "Datamine MCP",
        "titulo": "Mapa del MCP de Datamine", "sigla": "DM",
        "subtitulo": "Funciones de Studio RM, flujo de trabajo, pruebas con evidencia y loop de desarrollo",
        "generado": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "repo": str(RAIZ), "git": gm,
        "ventanas": {"arbol": "Project Files", "visor": "3D", "propiedades": "Properties", "mensajes": "Output"},
        "filtros_extra": ["licencia"],
        "reglas": ["Cada número sale de Datamine (procesos, DmFile, COM de Studio RM); un cálculo propio solo comprueba.",
                   "Las pruebas trabajan sobre copias en _salidas; las tablas del usuario no se tocan.",
                   "Studio RM no se abre sin pedido explícito: las pruebas live_* no se corren solas."],
    }
    resumen = {"funciones": cnt, "vivas": vivas, "registradas": reg, "pct": round(100.0 * reg / vivas, 1) if vivas else 0,
               "tareas_flujo": ft, "n_tareas": len(tareas), "tools_flujo": len(tools), "tools": len(tools),
               "pruebas": len(pruebas), "corridas": len(con_corrida),
               "corridas_ok": sum(1 for p in con_corrida if p["corrida"].get("resultado") == "OK"), "capturas": 0, "informes_redactados": 0}
    fuentes = [
        "`datamine-mcp/server/recetas/funciones.json`: %d funciones en %d grupos (estado, canal, vía, licencia, origen)." % (len(funciones), len(grupos)),
        "`FLUJO.md`: %d tareas en %d bloques; el flujo minero sale de los mismos bloques%s." % (len(tareas), len(bloques), "" if (AQUI / "fuentes" / "flujo_minero.json").exists() else " (sin `mapa/fuentes/flujo_minero.json` todavía)"),
        "`_salidas/corridas/*.json`: %d corridas de `mapa/correr_pruebas.py` (las live_* no: abren Studio RM)." % len([p for p in con_corrida if not p["id"].startswith("reg")]),
        "`datamine-mcp/tests/registro_pruebas.json`: %d comprobaciones de inventario, CLI y revisión." % len([p for p in pruebas if p.startswith("reg")]),
        "`ESTADO.md`, `datamine-mcp/tests/casos_usuario.json`, `_salidas/loop/loop.log` (%d ciclos en %d corridas del loop)." % (len(ciclos), len(loops)),
        "Plantilla: la neutra `mapa-mcp/1` del Mapa MinePlan MCP adaptada por `mapa/adaptar_plantilla.py` (tema Datamine).",
        "Repo `%s`, rama %s, commit %s." % (RAIZ, gm.get("rama"), gm.get("commit")),
    ]
    for f in funciones:
        f.pop("_mapa", None)
    for t in tareas.values():
        t.pop("nombres", None)
    for b in bloques:
        for t in b["tareas"]:
            t.pop("nombres", None)
    casos = cargar_json(TESTS / "casos_usuario.json", {"casos": []}).get("casos", [])
    return {"meta": meta, "resumen": resumen, "estados": ESTADOS, "estados_tarea": ESTADOS_TAREA, "canales": CANALES,
            "grupos": grupos, "funciones": funciones,
            "tools": [{"id": tl, "desc": "", "flujo": True, "funciones": sum(1 for f in funciones if tl in f["tools"])} for tl in tools],
            "flujo": {"titulo": "Flujo de trabajo en Datamine (FLUJO.md)", "bloques": bloques},
            "minero": minero, "informes": informes, "pruebas": sorted(pruebas.values(), key=lambda p: (p["id"].startswith("reg"), p["id"])),
            "capturas": [], "estado": estado, "ciclos": ciclos, "loops": loops, "ciclos_mapa": [], "loops_mapa": [],
            "evaluaciones": cargar_evaluaciones(), "casos": casos, "fuentes": fuentes, "avisos": avisos}


def main():
    datos = armar()
    (OUT / "datos").mkdir(parents=True, exist_ok=True)
    (OUT / "datos" / "mapa.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    plantilla = leer(AQUI / "plantilla.html")
    marca = '<script type="application/json" id="datos">{}</script>'
    if plantilla.count(marca) != 1:
        raise SystemExit("mapa/plantilla.html no tiene el marcador; correr mapa/adaptar_plantilla.py")
    js = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = plantilla.replace(marca, marca.replace("{}", js)).replace("<title>Mapa del MCP</title>", "<title>%s</title>" % datos["meta"]["titulo"])
    cab = '<!doctype html>\n<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>\n'
    (OUT / "index.html").write_text(cab + html + "\n</body></html>\n", encoding="utf-8")
    (OUT / "_artifact").mkdir(exist_ok=True)
    (OUT / "_artifact" / "index.html").write_text(html, encoding="utf-8")
    if "--out" in sys.argv:
        Path(sys.argv[sys.argv.index("--out") + 1]).write_text(html, encoding="utf-8")
    r = datos["resumen"]
    print("mapa: %d funciones (%d registradas / %d vivas, %.1f %%) · %d tareas · %d etapas · %d pruebas (%d corridas, %d OK) · %d ciclos · %d KB"
          % (len(datos["funciones"]), r["registradas"], r["vivas"], r["pct"], r["n_tareas"], len(datos["minero"]["etapas"]),
             r["pruebas"], r["corridas"], r["corridas_ok"], len(datos["ciclos"]), len(html) // 1024))
    for a in datos["avisos"]:
        print("AVISO:", a)


if __name__ == "__main__":
    sys.exit(main())
