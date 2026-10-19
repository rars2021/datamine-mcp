"""F3 del caso Scooplab, EN VIVO (abre o reutiliza Studio RM: solo con pedido del usuario en el momento).

Copia _salidas/ciclos/dm (segtodos.dm, ciclotod.dm, ciclo.mac, de tools/scooplab_a_dm.py) a un proyecto nuevo en
_salidas/ciclos/proyecto_<fecha>, corre la macro CICLO (EXTRA velocidad y tiempo por segmento con la regla de
engine/red.py; MGSORT; ACCMLT por fase, por tramo y total; STATS por fase; JOIN con los tiempos fijos; EXTRA ciclo)
y compara con el dorado de Scooplab: ciclo de Datamine = Scooplab (tolerancia 0.01 min) en los 4 casos y los 2 equipos;
ACCMLT = STATS (dos procesos de Datamine) en tiempo, longitud y desnivel. Trazos de diseño, no topografía.

El trabajo con Studio RM va en un proceso hijo con tope de tiempo (si un diálogo lo deja esperando, se corta y se
informa TOPE); Studio RM queda abierto. Vía: --via xrun (ParseCommand("xrun <mac> CICLO"), la de la ayuda de macros)
o --via runmacro (ActiveProject.RunMacroFile).
Uso: .venv\\Scripts\\python.exe datamine-mcp\\tests\\live_ciclo_scooplab.py [--via xrun|runmacro] [--tope 300]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
import _dm_formato as F  # noqa: E402

ORIGEN = os.path.join(RAIZ, "_salidas", "ciclos", "dm")
DORADO = os.path.join(RAIZ, "_salidas", "ciclos", "scooplab_dorado.json")
TABLAS = ("segtodos.dm", "ciclotod.dm")
SALIDAS = ("segv", "segs", "fases", "stfase", "segt", "tramos", "tot", "totc", "ciclos")
TOL_MIN = 0.01
fallas = 0


def check(cond, ids, texto):
    global fallas
    print(("OK " if cond else "FALLA ") + ("[%s] " % ",".join(ids) if ids else "") + texto)
    fallas += not cond


def hijo(carpeta, via, espera):
    """Corre en un proceso aparte: Studio RM, proyecto, macro. Imprime ESTADO <texto> por paso."""
    import pythoncom
    import win32com.client as w
    pythoncom.CoInitialize()
    # Dispatch se conecta a la instancia abierta (no está en la ROT, pero la fábrica la reutiliza); si no hay, lanza una
    app = w.Dispatch("Datamine.StudioRM.Application")
    print("ESTADO conectado a %s (versión %s)" % (app.Caption, app.Version))
    app.Visible = True
    proj = app.CreateProject("ciclos_scooplab", carpeta, "")
    print("ESTADO proyecto creado en %s" % carpeta)
    for t in TABLAS:
        proj.AddFile(os.path.join(carpeta, t))
    print("ESTADO tablas agregadas")
    mac = os.path.join(carpeta, "ciclo.mac")
    if via == "xrun":
        # XRUN toma el nombre relativo a la carpeta del proyecto: con ruta absoluta, cada "\" corta el comando (ERR 62)
        app.ParseCommand("xrun %s CICLO" % os.path.basename(mac))
    else:
        app.ActiveProject.RunMacroFile(mac, "CICLO")
    print("ESTADO macro lanzada por %s" % via)
    fin = time.time() + espera
    meta = os.path.join(carpeta, "ciclos.dm")
    while time.time() < fin and not os.path.exists(meta):
        app.PumpMessages()
        time.sleep(0.5)
    print("ESTADO ciclos.dm %s" % ("escrito" if os.path.exists(meta) else "no apareció"))
    sys.path.insert(0, os.path.join(RAIZ, "tools"))
    import leer_consola  # noqa: E402
    for c, t in leer_consola.textos(app.ControlBars.Command.WindowHandle):
        lineas = [x.rstrip() for x in t.replace("\r", "").split("\n") if x.strip()]
        print("CONSOLA " + "\nCONSOLA ".join(lineas[-25:]))


def tabla(carpeta, nombre):
    """Salida de Datamine leída con DmFile (validado). El lector propio no cubre cabeceras de más de 69 entradas."""
    import win32com.client as w
    t = w.Dispatch("DmFile.DmTable")
    t.Open(os.path.join(carpeta, nombre + ".dm"), 1)
    sc = t.Schema
    nom = [sc.GetFieldName(j) for j in range(1, sc.FieldCount + 1)]
    filas = []
    t.GetFirstRow()
    for _ in range(t.GetRowCount()):
        filas.append(dict(zip(nom, [v.rstrip() if isinstance(v, str) else v for v in (t.GetColumn(j) for j in range(1, len(nom) + 1))])))
        t.GetNextRow()
    t.Close()
    return filas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--via", choices=("xrun", "runmacro"), default="xrun")
    ap.add_argument("--tope", type=int, default=300)
    ap.add_argument("--hijo")
    a = ap.parse_args()
    if a.hijo:
        hijo(a.hijo, a.via, a.tope - 30)
        return 0

    carpeta = os.path.realpath(os.path.join(RAIZ, "_salidas", "ciclos", "proyecto_" + time.strftime("%Y%m%d_%H%M%S")))
    os.makedirs(carpeta)
    for f in TABLAS + ("ciclo.mac",):
        shutil.copy2(os.path.join(ORIGEN, f), carpeta)
    # el hijo trabaja con Studio RM; aquí el vigilante cierra los "Error de script" de la página de inicio y reporta otros diálogos
    sys.path.insert(0, os.path.join(RAIZ, "tools"))
    import dialogos  # noqa: E402
    p = subprocess.Popen([sys.executable, "-I", "-X", "utf8", __file__, "--hijo", carpeta, "--via", a.via, "--tope", str(a.tope)],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
    fin, vistos = time.time() + a.tope, set()
    while p.poll() is None and time.time() < fin:
        for v in dialogos.listar():
            if v["principal"] or not v["titulo"]:
                continue
            if v["titulo"] == "Error de script":
                dialogos.cerrar("Error de script")
                print("VIGILANTE cerrado 'Error de script' (página de inicio)")
            elif v["hwnd"] not in vistos:
                vistos.add(v["hwnd"])
                print("VIGILANTE diálogo abierto: %s %s botones=%s" % (v["titulo"], v["textos"][:6], v["botones"]))
        time.sleep(1)
    if p.poll() is None:
        p.kill()
        out, err = p.communicate()
        print(out.rstrip())
        check(False, [], "TOPE de %d s con Studio RM (diálogos vistos: %d)" % (a.tope, len(vistos)))
        return 1
    out, err = p.communicate()
    print(out.rstrip())
    if p.returncode:
        print(err.rstrip()[-1500:])
    hechas = [s for s in SALIDAS if os.path.exists(os.path.join(carpeta, s + ".dm"))]
    via_id = "proceso:XRUN" if a.via == "xrun" else "com:script:oDmApp.ActiveProject.RunMacroFile"
    check(len(hechas) == len(SALIDAS), [via_id, "macro:!START", "macro:!END", "macro:!REM"],
          "macro CICLO por %s: %d de %d tablas de salida (%s)" % (a.via, len(hechas), len(SALIDAS), ", ".join(hechas)))
    if len(hechas) != len(SALIDAS):
        return 1

    dor = json.load(open(DORADO, encoding="utf-8"))
    casos = [c["id"] for c in dor["casos"]]
    seg = tabla(carpeta, "segv")
    peor_v = 0.0
    for x in seg:
        res = x["MASA"] * 9.81 * (0.03 + x["PEND"] / 100.0)
        v = x["VPLANO"] if res <= 0 else min(x["VPLANO"], 0.49 * x["POT"] * 1000.0 / res * 3.6)
        peor_v = max(peor_v, abs(x["V"] - v), abs(x["T"] - x["LONG"] / 1000.0 / v * 60.0))
    check(peor_v < 1e-9, ["proceso:EXTRA"], "EXTRA: V y T de %d segmentos = regla de engine/red.py (comprobación propia, peor %.2e)" % (
        len(seg), peor_v))

    fases, st = tabla(carpeta, "fases"), tabla(carpeta, "stfase")
    peor_ast = 0.0
    for f in fases:
        for campo in ("T", "LONG", "DZ"):
            s = [x for x in st if x["CASO"] == f["CASO"] and x["EQUIPO"] == f["EQUIPO"] and x["CARGADO"] == (1 if f["FASE"] == "acarreo" else 0) and x["FIELD"] == campo]
            peor_ast = max(peor_ast, abs(s[0]["TOTAL"] - f[campo]) if s else 1e9)
    check(peor_ast < 1e-6 and len(fases) == 2 * len(casos) * len(dor["equipos"]), ["proceso:ACCMLT", "proceso:STATS", "proceso:MGSORT"],
          "ACCMLT = STATS (TOTAL) en T, LONG y DZ por caso, equipo y fase (%d grupos, peor %.2e; STATS por CARGADO: pierde claves de texto)" % (len(fases), peor_ast))

    cic = tabla(carpeta, "ciclos")
    peor, filas = 0.0, []
    for x in cic:
        r = dor["equipos"][str(int(x["EQUIPO"]))]["casos"][casos[int(x["CASO"]) - 1]]
        d = abs(x["CICLO"] - r["ciclo"])
        peor = max(peor, d)
        filas.append("%s n=%d %.3f/%.3f" % (casos[int(x["CASO"]) - 1], x["EQUIPO"], x["CICLO"], r["ciclo"]))
    check(peor <= TOL_MIN and len(cic) == len(casos) * len(dor["equipos"]), ["proceso:JOIN", "proceso:EXTRA", "proceso:ACCMLT"],
          "ciclo de Datamine = dorado de Scooplab (Datamine/Scooplab, min; peor %.4f): %s" % (peor, "; ".join(filas)))
    tr = tabla(carpeta, "tramos")
    check(len(tr) > 0, ["proceso:ACCMLT"], "ACCMLT por tramo: %d filas (caso, equipo, fase, tramo) en tramos.dm" % len(tr))
    print("proyecto en", carpeta)
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
