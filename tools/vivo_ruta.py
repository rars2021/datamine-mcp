"""Modo vivo: construye la ruta del scoop tramo a tramo en la vista 3D de Studio RM, con cámara que acerca, rota y encuadra.

Requiere el proyecto activo de live_ciclo_scooplab.py + mostrar_caso.py (tabla <p>vel.dm: ruta con V, T y COLOUR calculados por
Datamine). Por cada segmento (en orden de la ruta): escribe <p>anim.dm con los segmentos 1..k (DmFile, solo presentación),
lo recarga en la vista, mueve la cámara al segmento en oblicuo y narra en la ventana Output. Al final, órbita de 360° y planta.
Todo por COM y ParseCommand (cámara: tools/camara.py), sin puntero. Trazo de diseño, no topografía.

Uso: timeout 300 python -I tools\\vivo_ruta.py [caso] [pausa_s]      (por defecto rampa_fernando 0.8)
"""
import math
import os
import sys
import time

import pythoncom
import win32com.client as w

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camara  # noqa: E402

PREF = {"rampa_fernando": "rf", "subida": "su", "ventana_negativa": "vn", "ciclo_minado": "cm"}
CAMPOS = ("XP", "YP", "ZP", "PTN", "PVALUE", "COLOUR", "V", "T", "PEND", "LONG")


def leer_dm(ruta):
    t = w.Dispatch("DmFile.DmTable")
    t.Open(ruta, 1)
    sc = t.Schema
    nom = [sc.GetFieldName(j) for j in range(1, sc.FieldCount + 1)]
    filas = []
    t.GetFirstRow()
    for _ in range(t.GetRowCount()):
        filas.append(dict(zip(nom, [v.rstrip() if isinstance(v, str) else v for v in (t.GetColumn(j) for j in range(1, len(nom) + 1))])))
        t.GetNextRow()
    t.Close()
    return filas


def escribir_anim(ruta, filas):
    if os.path.exists(ruta):
        os.remove(ruta)
    s = w.Dispatch("DmFile.DmSchema")
    s.DoublePrecision = True
    for c in CAMPOS:
        s.AddNumericColumn(c, -1e30, 0)
    s.AddStringColumn("FASE", 16, "", 0)
    s.Description = "Animacion de la ruta (presentacion)"
    t = w.Dispatch("DmFile.DmTable")
    t.Create(ruta, s)
    for f in filas:
        t.AddRow()
        for j, c in enumerate(CAMPOS, 1):
            t.SetColumnDouble(j, float(f[c]))
        t.SetColumnString(len(CAMPOS) + 1, f.get("FASE", "")[:8])
    t.FlushChanges()
    t.Close()


def main():
    caso = sys.argv[1] if len(sys.argv) > 1 else "rampa_fernando"
    pausa = float(sys.argv[2]) if len(sys.argv) > 2 else 0.8
    p = PREF[caso]
    pythoncom.CoInitialize()
    app = w.Dispatch("Datamine.StudioRM.Application")
    proj = app.ActiveProject
    carpeta = proj.Folder
    out = app.ControlBars.Output

    def di(texto):
        print(texto)
        try:
            out.WriteLine("[MCP] " + texto)
        except Exception:  # noqa: BLE001
            pass

    vel = leer_dm(os.path.join(carpeta, p + "vel.dm"))
    segs = {}
    for f in vel:
        segs.setdefault(int(f["PVALUE"]), []).append(f)
    orden = sorted(segs)
    xs, ys, zs = [f["XP"] for f in vel], [f["YP"] for f in vel], [f["ZP"] for f in vel]
    centro = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2)
    tam_red = 1.3 * max(max(xs) - min(xs), max(ys) - min(ys))
    anim = os.path.join(carpeta, p + "anim.dm")

    for n in (p + "vel", p + "anim"):
        try:
            proj.Data.UnloadObjectByName(n)
        except Exception:  # noqa: BLE001
            pass
    di("Modo vivo · %s: construyo la ruta del scoop segmento por segmento (%d segmentos). Rojo: ≤ 8 km/h, azul: < 11.9, verde: ≥ 11.9." % (caso, len(orden)))
    camara.ver(app, 0, 90, centro, tam_red)
    time.sleep(1.5)

    hechas, t_acum = [], {"acarreo": 0.0, "retorno": 0.0}
    for k, s in enumerate(orden, 1):
        pts = sorted(segs[s], key=lambda f: f["PTN"])
        hechas += pts
        escribir_anim(anim, hechas)
        try:
            proj.Data.UnloadObjectByName(p + "anim")
        except Exception:  # noqa: BLE001
            pass
        proj.Data.LoadFile(anim)
        a, b = pts[0], pts[-1]
        rumbo = math.degrees(math.atan2(b["XP"] - a["XP"], b["YP"] - a["YP"]))
        medio = ((a["XP"] + b["XP"]) / 2, (a["YP"] + b["YP"]) / 2, (a["ZP"] + b["ZP"]) / 2)
        largo = math.dist((a["XP"], a["YP"], a["ZP"]), (b["XP"], b["YP"], b["ZP"]))
        fase = a.get("FASE", "") or ("acarreo" if k <= len(orden) / 2 else "retorno")
        t_acum[fase if fase in t_acum else "acarreo"] += a["T"]
        camara.ver(app, (rumbo + 90 + 25 * math.sin(k / 3)) % 360, 32, medio, max(22.0, 2.2 * largo))
        di("Seg %2d/%d · %s · pendiente %+.0f %% · %.1f m · V %.1f km/h · %.1f s (acumulado %s %.2f min)" % (
            k, len(orden), fase, a["PEND"], a["LONG"], a["V"], a["T"] * 60, fase, t_acum.get(fase, 0.0)))
        time.sleep(pausa)

    di("Órbita alrededor de la red: así se ve el desnivel de la rampa y el retorno en subida.")
    for azi in range(0, 361, 15):
        camara.ver(app, azi, 35, centro, tam_red)
        time.sleep(0.25)
    camara.ver(app, 0, 90, centro, tam_red)
    di("Ruta completa: ida %.2f min, vuelta %.2f min (de Datamine). Vista final en planta." % (t_acum["acarreo"], t_acum["retorno"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
