"""Caso Scooplab (F1): la red de galerías y las rutas de los 4 casos, convertidas a tablas .dm por tools/scooplab_a_dm.py,
se releen con DmFile y con el lector propio (_dm_formato.py) y se contrastan con el motor de Scooplab:
longitud de ida y vuelta y desnivel por ruta = los de Scooplab (tolerancia 1 cm), ejes = nodos y secciones del JSON,
curvas = arcos de su radio. Escribe en _salidas/pruebas_scooplab/<fecha>; Scooplab es solo lectura (se comprueba al final).
Los trazos son de diseño, no topografía. Sin Studio RM.
Cada línea OK nombra entre corchetes las funciones del mapa que comprueba (tools/subir_por_prueba.py las usa)."""
import glob
import hashlib
import json
import math
import os
import subprocess
import sys
import time

import win32com.client as w

sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "tools"))
import _dm_formato as F  # noqa: E402
import scooplab_a_dm as C  # noqa: E402

SCOOPLAB = r"C:\Dev-Rars\softmin\scooplab"
DORADO = os.path.join(RAIZ, "_salidas", "ciclos", "scooplab_dorado.json")
TRAB = os.path.join(RAIZ, "_salidas", "pruebas_scooplab", time.strftime("%Y%m%d_%H%M%S"))
TOL_M, TOL_MIN = 0.01, 0.01
fallas = 0


def check(cond, ids, texto):
    global fallas
    print(("OK " if cond else "FALLA ") + ("[%s] " % ",".join("archivo:" + i for i in ids) if ids else "") + texto)
    fallas += not cond


def nota(texto):
    print("NOTA " + texto)


def igual(a, b):
    if isinstance(a, str) or isinstance(b, str):
        return str(a).rstrip() == str(b).rstrip()
    return a == b or abs(a - b) <= 1e-9 * max(1.0, abs(a))


def huellas():
    fs = glob.glob(os.path.join(SCOOPLAB, "datos", "**", "*.json"), recursive=True) + \
        glob.glob(os.path.join(SCOOPLAB, "engine", "*.py"))
    return {f: hashlib.sha1(open(f, "rb").read()).hexdigest() for f in fs}


def dmfile(ruta):
    """Lee una tabla con DmFile.DmTable: (nombres, filas)."""
    t = w.Dispatch("DmFile.DmTable")
    t.Open(ruta, 1)
    sc = t.Schema
    nombres = [sc.GetFieldName(j) for j in range(1, sc.FieldCount + 1)]
    filas = []
    t.GetFirstRow()
    for _ in range(t.GetRowCount()):
        filas.append([t.GetColumn(j) for j in range(1, len(nombres) + 1)])
        t.GetNextRow()
    t.Close()
    return nombres, filas


def como_dict(ref):
    nom = [c["nombre"] for c in ref["campos"]]
    return [dict(zip(nom, [v.rstrip() if isinstance(v, str) else v for v in f])) for f in ref["filas"]]


antes = huellas()
git_antes = subprocess.run(["git", "-C", SCOOPLAB, "status", "--porcelain"], capture_output=True, text=True).stdout

# --- dorado: el JSON guardado sigue siendo lo que da el motor de Scooplab hoy
dor = json.load(open(DORADO, encoding="utf-8"))
sys.path.insert(0, SCOOPLAB)
from engine.modelo import Modelo  # noqa: E402

m = Modelo()
dif = 0
for n, e in dor["equipos"].items():
    for k, r in e["casos"].items():
        m.usar_caso(k)
        v = m.ciclo_en_red(m.equipo(int(n)))
        dif += any(abs(v[c] - r[c]) > 1e-5 for c in ("ciclo", "d_acarreo", "d_retorno", "desnivel", "t_acarreo", "t_retorno"))
check(dif == 0, [], "dorado %s = motor de Scooplab hoy en %d equipos x %d casos" % (os.path.basename(DORADO), len(dor["equipos"]),
                                                                                 len(dor["equipos"]["2"]["casos"])))
ref_n2 = {k: round(r["ciclo"], 3) for k, r in dor["equipos"]["2"]["casos"].items()}
check(ref_n2 == {"rampa_fernando": 3.193, "subida": 3.119, "ventana_negativa": 2.947, "ciclo_minado": 2.418},
      [], "ciclos de referencia del LH307 (n=2): %s" % ref_n2)

# --- conversión a una carpeta de prueba
C.SALIDA = TRAB
params, equipos, secciones, casos = C.cargar_entradas()
check(sorted(equipos) == [1, 2], [], "equipos convertidos: %s" % ", ".join(equipos[n]["modelo"] for n in sorted(equipos)))
tot = {"tablas": 0, "filas": 0, "celdas": 0, "dif": 0}
por_caso = []
for c in casos:
    _, s, cc = C.convertir(c["id"], c["archivo"], params, equipos, secciones)
    por_caso.append((c["id"], s, cc))
C.combinar(por_caso, os.path.join(TRAB, "dm"))
for c in casos + [{"id": "dm"}]:
    for p in sorted(glob.glob(os.path.join(TRAB, c["id"], "*.dm"))):
        ref = F.leer(p)
        nombres, filas = dmfile(p)
        tot["tablas"] += 1
        tot["filas"] += len(filas)
        if nombres != [x["nombre"] for x in ref["campos"]] or len(filas) != len(ref["filas"]):
            tot["dif"] += 1
            continue
        for fa, fb in zip(filas, ref["filas"]):
            for a, b in zip(fa, fb):
                tot["celdas"] += 1
                tot["dif"] += not igual(a, b)
check(tot["dif"] == 0 and tot["tablas"] == 6 * len(casos) + 2,
      ["IDmSchema.AddNumericColumn", "IDmSchema.AddStringColumn", "IDmSchema.DoublePrecision[put]", "IDmSchema.Description[put]",
       "IDmTable.Create", "IDmTable.AddRow", "IDmTable.SetColumnDouble", "IDmTable.SetColumnString", "IDmTable.FlushChanges",
       "IDmTable.Open", "IDmTable.Schema", "IDmSchema.FieldCount", "IDmSchema.GetFieldName", "IDmTable.GetRowCount",
       "IDmTable.GetFirstRow", "IDmTable.GetNextRow", "IDmTable.GetColumn", "IDmTable.Close"],
      "%d tablas, %d filas, %d celdas escritas con DmFile y releídas con DmFile = lector propio (diferencias %d)" % (
          tot["tablas"], tot["filas"], tot["celdas"], tot["dif"]))

sec = {s["clave"]: s for s in secciones}
for c in casos:
    k = c["id"]
    doc = C.leer_json(c["archivo"])
    nodos = {n["id"]: n for n in doc["nodos"]}
    d = os.path.join(TRAB, k)
    seg = como_dict(F.leer(os.path.join(d, "segmentos.dm")))

    # longitudes y desnivel por ruta y equipo contra el motor de Scooplab
    peor_l = peor_z = peor_t = 0.0
    for n in equipos:
        r = dor["equipos"][str(n)]["casos"][k]
        s = [x for x in seg if x["EQUIPO"] == n]
        for fase, clave in (("acarreo", "d_acarreo"), ("retorno", "d_retorno")):
            peor_l = max(peor_l, abs(sum(x["LONG"] for x in s if x["FASE"] == fase) - r[clave]))
        peor_z = max(peor_z, abs(sum(x["DZ"] for x in s if x["FASE"] == "acarreo") - r["desnivel"]))
        # comprobación propia (no Datamine): con estos campos la regla de engine/red.py da los tiempos de Scooplab
        for fase, clave in (("acarreo", "t_acarreo"), ("retorno", "t_retorno")):
            t = 0.0
            for x in s:
                if x["FASE"] != fase:
                    continue
                res = x["MASA"] * 9.81 * (0.03 + x["PEND"] / 100.0)
                v = x["VPLANO"] if res <= 0 else min(x["VPLANO"], 0.49 * x["POT"] * 1000.0 / res * 3.6)
                t += x["LONG"] / 1000.0 / v * 60.0
            peor_t = max(peor_t, abs(t - r[clave]))
    r2 = dor["equipos"]["2"]["casos"][k]
    check(peor_l <= TOL_M and peor_z <= TOL_M, [],
          "%s: ida %.2f m, vuelta %.2f m, desnivel %+.2f m de segmentos.dm = Scooplab (peor diferencia %.4f m y %.4f m)" % (
              k, r2["d_acarreo"], r2["d_retorno"], r2["desnivel"], peor_l, peor_z))
    check(peor_t <= TOL_MIN / 10, [], "%s: comprobación propia de los tiempos con los campos de segmentos.dm = Scooplab "
          "(peor %.5f min): la tabla trae lo que EXTRA necesita en F3" % (k, peor_t))

    # ejes: un string por tramo, por sus nodos, con la sección del tramo
    ejes = como_dict(F.leer(os.path.join(d, "ejes.dm")))
    ok = len({x["PVALUE"] for x in ejes}) == len(doc["tramos"])
    for i, t in enumerate(doc["tramos"], 1):
        pts = sorted((x for x in ejes if x["PVALUE"] == i), key=lambda x: x["PTN"])
        s = sec[t["seccion"]]
        ok &= [x["TRAMO"] for x in pts] == [t["id"]] * len(t["nodos"])
        ok &= all(abs(x["XP"] - nodos[n]["x"]) + abs(x["YP"] - nodos[n]["y"]) + abs(x["ZP"] - nodos[n]["z"]) < 1e-9
                  for x, n in zip(pts, t["nodos"])) and len(pts) == len(t["nodos"])
        ok &= all(x["PEND"] == t.get("pendiente_pct", 0.0) and abs(x["ANCHO"] * 1000 - s["ancho_mm"]) < 1e-6 and
                  abs(x["ALTO"] * 1000 - s["alto_mm"]) < 1e-6 and x["SECCION"] == t["seccion"] for x in pts)
    check(ok, [], "%s: ejes.dm = %d tramos del JSON (nodos, pendiente, sección %s)" % (
        k, len(doc["tramos"]), ", ".join(sorted({"%gx%g" % (sec[t["seccion"]]["ancho_mm"] / 1e3, sec[t["seccion"]]["alto_mm"] / 1e3)
                                                 for t in doc["tramos"]}))))

    # curvas: cada arco a distancia r de un centro y de largo r·δ
    cur = como_dict(F.leer(os.path.join(d, "curvas.dm")))
    peor = 0.0
    for i, cv in enumerate(doc["curvas"], 1):
        pts = sorted((x for x in cur if x["PVALUE"] == i), key=lambda x: x["PTN"])
        if not pts:
            continue
        larco = sum(math.hypot(b["XP"] - a["XP"], b["YP"] - a["YP"]) for a, b in zip(pts, pts[1:]))
        peor = max(peor, abs(larco - pts[0]["LARCO"]), abs(pts[0]["RADIO"] - cv["radio_m"]))
    check(peor <= TOL_M, [], "%s: %d curvas muestreadas; largo en planta = r·δ (peor %.4f m)" % (k, len(doc["curvas"]), peor))

    # nodos
    nd = como_dict(F.leer(os.path.join(d, "nodos.dm")))
    check(len(nd) == len(nodos) and all(abs(x["XPT"] - nodos[x["NODO"]]["x"]) + abs(x["ZPT"] - nodos[x["NODO"]]["z"]) < 1e-9 for x in nd),
          [], "%s: nodos.dm = %d nodos (%s)" % (k, len(nd), ", ".join(sorted({x["TIPO"] for x in nd}))))

    # diferencia de convención, informativa: Scooplab mide cada borde con la pendiente nominal; las cotas dan otra cosa
    s2 = [x for x in seg if x["EQUIPO"] == 2]
    l3d = sum(math.dist((nodos[x["DESDE"]]["x"], nodos[x["DESDE"]]["y"], nodos[x["DESDE"]]["z"]),
                        (nodos[x["HASTA"]]["x"], nodos[x["HASTA"]]["y"], nodos[x["HASTA"]]["z"])) for x in s2)
    nota("%s: poligonal de la ruta con pendiente nominal %.3f m, con las cotas de los nodos %.3f m (diferencia %+.3f m)" % (
        k, sum(x["LPOLI"] for x in s2), l3d, l3d - sum(x["LPOLI"] for x in s2)))

# tabla combinada y macro de F3
segt = como_dict(F.leer(os.path.join(TRAB, "dm", "segtodos.dm")))
cict = como_dict(F.leer(os.path.join(TRAB, "dm", "ciclotod.dm")))
peor = 0.0
for i, c in enumerate(casos, 1):
    for n in equipos:
        r = dor["equipos"][str(n)]["casos"][c["id"]]
        for fase, clave in (("acarreo", "d_acarreo"), ("retorno", "d_retorno")):
            peor = max(peor, abs(sum(x["LONG"] for x in segt if x["CASO"] == i and x["EQUIPO"] == n and x["FASE"] == fase) - r[clave]))
mac = open(os.path.join(TRAB, "dm", "ciclo.mac"), encoding="ascii").read()
check(peor <= TOL_M and len(cict) == len(casos) * len(equipos) and all(x["CASOID"] == casos[int(x["CASO"]) - 1]["id"] for x in cict)
      and all(k in mac for k in ("!EXTRA", "!ACCMLT", "!STATS", "!JOIN", "go", "!END")), [],
      "dm/segtodos.dm (%d segmentos de %d casos, peor %.4f m), ciclotod.dm (%d filas) y ciclo.mac listos para F3" % (
          len(segt), len(casos), peor, len(cict)))

check(huellas() == antes and subprocess.run(["git", "-C", SCOOPLAB, "status", "--porcelain"], capture_output=True,
                                            text=True).stdout == git_antes, [], "Scooplab sin cambios (datos y motor)")
print("tablas de la prueba en", TRAB)
sys.exit(1 if fallas else 0)
