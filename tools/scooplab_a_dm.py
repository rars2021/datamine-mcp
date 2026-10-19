"""Red de galerías de Scooplab -> tablas .dm de Datamine (DmFile, sin abrir Studio RM).

Lee los JSON de Scooplab (solo lectura; no importa su motor, para que la prueba compare contra él) y escribe por caso,
en _salidas/ciclos/<caso>/:
  ejes.dm       strings de eje por tramo (XP YP ZP PTN PVALUE + TRAMO SECCION PEND ANCHO ALTO), por los nodos del trazo
  curvas.dm     strings de las curvas, arco muestreado cada <= 0.5 m (RADIO, ANGULO, CORR = r·δ − 2r·tan(δ/2) en planta)
  nodos.dm      puntos (XPT YPT ZPT + NODO TIPO NOMBRE)
  segmentos.dm  un registro por borde de la ruta y equipo: FASE (acarreo/retorno), MARCHA, longitud y pendiente en el
                sentido de la marcha, más los datos que la regla de velocidad necesita (VPLANO, MASA, POT); el tiempo lo
                calcula Datamine (F3)
  ruta.dm       la ruta como strings de dos puntos por segmento (PVALUE = SEG), para colorear por velocidad o tiempo
  ciclo.dm      tiempos fijos del ciclo (carga, descarga, demoras) por equipo

Convención de longitudes (la de Scooplab, engine/red.py): borde = planta · sqrt(1 + i²) con la pendiente nominal del tramo;
cada tramo de ruta (leg) se escala por FCURVA = (Σ bordes + Σ correcciones de curva) / Σ bordes. LONG = LPOLI · FCURVA.
Los trazos son de diseño, no topografía.

Uso: python -I tools\\scooplab_a_dm.py [--casos rampa_fernando,subida] [--equipos 2,1]
"""
import argparse
import json
import math
import os
import sys

import win32com.client as w

SCOOPLAB_DATOS = r"C:\Dev-Rars\softmin\scooplab\datos"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "_salidas", "ciclos")
RECTO = 1e-3          # rad, como Scooplab
PASO_ARCO = 0.5       # m entre puntos del arco
ADVERTENCIA = "Trazo de diseño de Scooplab, no topografía"

# campos: (nombre, "N" | "A", bytes para texto). Texto: DmFile guarda 4 caracteres por cada 8 bytes declarados.
C_EJES = [("XP", "N"), ("YP", "N"), ("ZP", "N"), ("PTN", "N"), ("PVALUE", "N"), ("TRAMO", "A", 48), ("SECCION", "A", 64),
          ("TIPO", "A", 16), ("PEND", "N"), ("ANCHO", "N"), ("ALTO", "N")]
C_CURVAS = [("XP", "N"), ("YP", "N"), ("ZP", "N"), ("PTN", "N"), ("PVALUE", "N"), ("CURVA", "A", 48), ("NODO", "A", 16),
            ("RADIO", "N"), ("ANGULO", "N"), ("CORR", "N"), ("SOBREANC", "N"), ("LARCO", "N")]
C_NODOS = [("XPT", "N"), ("YPT", "N"), ("ZPT", "N"), ("NODO", "A", 16), ("TIPO", "A", 32), ("NOMBRE", "A", 96)]
C_SEG = [("EQUIPO", "N"), ("SEG", "N"), ("FASE", "A", 16), ("LEG", "N"), ("MARCHA", "A", 16), ("DESDE", "A", 16),
         ("HASTA", "A", 16), ("TRAMO", "A", 48), ("SECCION", "A", 64), ("CARGADO", "N"), ("LPLANTA", "N"), ("LPOLI", "N"),
         ("FCURVA", "N"), ("LONG", "N"), ("PEND", "N"), ("DZ", "N"), ("VPLANO", "N"), ("MASA", "N"), ("POT", "N")]
C_RUTA = [("XP", "N"), ("YP", "N"), ("ZP", "N"), ("PTN", "N"), ("PVALUE", "N"), ("SEG", "N"), ("FASE", "A", 16),
          ("TRAMO", "A", 48)]
C_CICLO = [("EQUIPO", "N"), ("TCARGA", "N"), ("TDESC", "N"), ("DEMORAS", "N"), ("CAPTCS", "N"), ("DM", "N"), ("UE", "N")]


def leer_json(rel):
    with open(os.path.join(SCOOPLAB_DATOS, rel), encoding="utf-8") as fh:
        return json.load(fh)


def escribir(ruta, campos, filas, descripcion):
    """Tabla .dm de precisión extendida con DmFile.DmTable; filas = listas en el orden de campos."""
    if os.path.exists(ruta):
        os.remove(ruta)
    s = w.Dispatch("DmFile.DmSchema")
    s.DoublePrecision = True
    for c in campos:
        if c[1] == "N":
            s.AddNumericColumn(c[0], -1e30, 0)
        else:
            s.AddStringColumn(c[0], c[2], "", 0)
    s.Description = descripcion[:64]
    t = w.Dispatch("DmFile.DmTable")
    t.Create(ruta, s)
    for f in filas:
        t.AddRow()
        for j, (c, v) in enumerate(zip(campos, f), 1):
            if c[1] == "N":
                t.SetColumnDouble(j, float(v))
            else:
                t.SetColumnString(j, str(v)[: c[2] // 2])
    t.FlushChanges()
    t.Close()
    return len(filas)


class Red:
    """Geometría mínima de un caso: la misma convención que Scooplab, escrita aparte para que la prueba la contraste."""

    def __init__(self, doc, secciones):
        self.doc = doc
        self.nodos = {n["id"]: n for n in doc["nodos"]}
        self.secciones = secciones
        self.borde = {}
        for t in doc["tramos"]:
            for a, b in zip(t["nodos"], t["nodos"][1:]):
                self.borde[frozenset((a, b))] = t

    def xy(self, n):
        return self.nodos[n]["x"], self.nodos[n]["y"]

    def planta(self, a, b):
        (xa, ya), (xb, yb) = self.xy(a), self.xy(b)
        return math.hypot(xb - xa, yb - ya)

    def pend(self, a, b):
        t = self.borde[frozenset((a, b))]
        ns = t["nodos"]
        return t.get("pendiente_pct", 0.0) * (1 if ns.index(b) == ns.index(a) + 1 else -1)

    def deflexion(self, a, b, c):
        (xa, ya), (xb, yb), (xc, yc) = self.xy(a), self.xy(b), self.xy(c)
        u, v = (xb - xa, yb - ya), (xc - xb, yc - yb)
        return math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])

    def curva(self, a, b, c):
        for cv in self.doc["curvas"]:
            if cv["nodo"] == b and set(cv["entre"]) == {a, c}:
                return cv
        return None

    def corr(self, cv, delta):
        r = cv["radio_m"]
        return r * delta - 2.0 * r * math.tan(delta / 2.0)

    def arco(self, cv):
        """Puntos (x, y, z) del arco de una curva, de la tangente de entrada a la de salida."""
        a, c = cv["entre"]
        b = cv["nodo"]
        d = self.deflexion(a, b, c)
        delta, r = abs(d), cv["radio_m"]
        if delta < RECTO:
            return [], delta
        tg = r * math.tan(delta / 2.0)
        (xa, ya), (xb, yb), (xc, yc) = self.xy(a), self.xy(b), self.xy(c)
        lab, lbc = self.planta(a, b), self.planta(b, c)
        ux, uy = (xb - xa) / lab, (yb - ya) / lab
        wx, wy = (xc - xb) / lbc, (yc - yb) / lbc
        p1 = (xb - ux * tg, yb - uy * tg)
        s = 1.0 if d > 0 else -1.0                      # izquierda positiva
        cx, cy = p1[0] - s * uy * r, p1[1] + s * ux * r
        z = lambda n: self.nodos[n]["z"]               # noqa: E731
        z1 = z(b) + (z(a) - z(b)) * min(1.0, tg / lab)
        z2 = z(b) + (z(c) - z(b)) * min(1.0, tg / lbc)
        a0 = math.atan2(p1[1] - cy, p1[0] - cx)
        n = max(2, int(math.ceil(r * delta / PASO_ARCO)))
        pts = []
        for k in range(n + 1):
            f = k / n
            ang = a0 + s * delta * f
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang), z1 + (z2 - z1) * f))
        return pts, delta


def convertir(caso, archivo, params, equipos, secciones_doc):
    doc = leer_json(archivo)
    sec = {s["clave"]: s for s in secciones_doc}
    red = Red(doc, sec)
    carpeta = os.path.join(SALIDA, caso)
    os.makedirs(carpeta, exist_ok=True)
    salida = {}

    filas = []
    for k, t in enumerate(doc["tramos"], 1):
        s = sec[t["seccion"]]
        for p, n in enumerate(t["nodos"], 1):
            nd = red.nodos[n]
            filas.append([nd["x"], nd["y"], nd["z"], p, k, t["id"], t["seccion"], t.get("tipo", ""),
                          t.get("pendiente_pct", 0.0), s["ancho_mm"] / 1000.0, s["alto_mm"] / 1000.0])
    salida["ejes"] = escribir(os.path.join(carpeta, "ejes.dm"), C_EJES, filas, "Ejes %s. %s" % (caso, ADVERTENCIA))

    filas = []
    for k, cv in enumerate(doc["curvas"], 1):
        pts, delta = red.arco(cv)
        larco = cv["radio_m"] * delta
        for p, (x, y, z) in enumerate(pts, 1):
            filas.append([x, y, z, p, k, cv["id"], cv["nodo"], cv["radio_m"], math.degrees(delta), red.corr(cv, delta),
                          cv.get("sobreancho_mm", 0.0), larco])
    salida["curvas"] = escribir(os.path.join(carpeta, "curvas.dm"), C_CURVAS, filas, "Curvas %s. %s" % (caso, ADVERTENCIA))

    filas = [[n["x"], n["y"], n["z"], n["id"], n.get("tipo", ""), n.get("nombre", "")] for n in doc["nodos"]]
    salida["nodos"] = escribir(os.path.join(carpeta, "nodos.dm"), C_NODOS, filas, "Nodos %s. %s" % (caso, ADVERTENCIA))

    seg, ruta = [], []
    for n_eq in equipos:
        e = equipos[n_eq]
        num = 0
        for fase in ("acarreo", "retorno"):
            cargado = fase == "acarreo"
            vplano = params["velocidad_cargado"] if cargado else params["velocidad_vacio"]
            masa = e["peso_kg"] + (e["carga_util_kg"] if cargado else 0.0)
            for i_leg, leg in enumerate(doc["ruta"][fase], 1):
                ns = leg["nodos"]
                bordes = []
                for a, b in zip(ns, ns[1:]):
                    p = red.pend(a, b)
                    lp = red.planta(a, b)
                    bordes.append((a, b, p, lp, lp * math.sqrt(1.0 + (p / 100.0) ** 2)))
                corr = 0.0
                for a, b, c in zip(ns, ns[1:], ns[2:]):
                    cv = red.curva(a, b, c)
                    delta = abs(red.deflexion(a, b, c))
                    if cv is not None and delta >= RECTO:
                        corr += red.corr(cv, delta)
                suma = sum(x[4] for x in bordes)
                fc = (suma + corr) / suma
                for a, b, p, lp, lpoli in bordes:
                    num += 1
                    t = red.borde[frozenset((a, b))]
                    dz = red.nodos[b]["z"] - red.nodos[a]["z"]
                    seg.append([n_eq, num, fase, i_leg, leg.get("marcha", ""), a, b, t["id"], t["seccion"], int(cargado),
                                lp, lpoli, fc, lpoli * fc, p, dz, vplano, masa, e["potencia_kw"]])
                    if n_eq == min(equipos):
                        for k, n in enumerate((a, b), 1):
                            nd = red.nodos[n]
                            ruta.append([nd["x"], nd["y"], nd["z"], k, num, num, fase, t["id"]])
    salida["segmentos"] = escribir(os.path.join(carpeta, "segmentos.dm"), C_SEG, seg, "Segmentos %s. %s" % (caso, ADVERTENCIA))
    salida["ruta"] = escribir(os.path.join(carpeta, "ruta.dm"), C_RUTA, ruta, "Ruta %s. %s" % (caso, ADVERTENCIA))

    filas = []
    for n_eq, e in equipos.items():
        cap = e["cuchara_m3"] * params["densidad_mineral_in_situ"] / (1 + params["esponjamiento"]) * params["factor_de_llenado"]
        filas.append([n_eq, params["tiempo_de_carga"], params["tiempo_de_descarga"], params["demoras_variables"], cap,
                      params["disponibilidad_mecanica"], params["utilizacion_efectiva"]])
    salida["ciclo"] = escribir(os.path.join(carpeta, "ciclo.dm"), C_CICLO, filas, "Ciclo fijo %s (Excel B27 B30 B33)" % caso)
    return salida, seg, filas


# F3: los 4 casos en una tabla (CASO = orden en casos.json) y la macro que calcula el ciclo con procesos de Datamine.
# Regla de velocidad de engine/red.py; en bajada (RES <= 0) manda VPLANO. ACCMLT y STATS suman por separado (se contrastan).
# Las macros leen líneas de 80 caracteres: lo que sigue se pierde sin aviso; un proceso largo sigue en la línea siguiente tras una coma.
MACRO = """!START CICLO
!REM Ciclo de acarreo de Scooplab con procesos de Datamine.
!REM Trazos de diseno, no topografia. Lineas de 80: seguir tras coma.
!EXTRA &IN(segtodos),&OUT(segv),@APPROX=0,@PRINT=0
RES;n = MASA * 9.81 * (0.03 + PEND / 100)
V;n = VPLANO
if (RES > 0)
  V = min(VPLANO, 0.49 * POT * 1000 / RES * 3.6)
end
T;n = LONG / 1000 / V * 60
go
!MGSORT &IN(segv),&OUT(segs),*KEY1(CASO),*KEY2(EQUIPO),*KEY3(FASE)
!ACCMLT &IN(segs),&OUT(fases),*KEY1(CASO),*KEY2(EQUIPO),*KEY3(FASE)
!STATS &IN(segs),&OUT(stfase),*F1(T),*F2(LONG),*F3(DZ),
       *KEY1(CASO),*KEY2(EQUIPO),*KEY3(CARGADO)
!MGSORT &IN(segv),&OUT(segt),*KEY1(CASO),*KEY2(EQUIPO),
        *KEY3(FASE),*KEY4(TRAMO)
!ACCMLT &IN(segt),&OUT(tramos),*KEY1(CASO),*KEY2(EQUIPO),
        *KEY3(FASE),*KEY4(TRAMO)
!ACCMLT &IN(segs),&OUT(tot),*KEY1(CASO),*KEY2(EQUIPO)
!JOIN &IN1(tot),&IN2(ciclotod),&OUT(totc),*KEY1(CASO),*KEY2(EQUIPO)
!EXTRA &IN(totc),&OUT(ciclos),@APPROX=0,@PRINT=0
CICLO;n = TCARGA + T + TDESC + DEMORAS
REND;n = CAPTCS * 60 / CICLO
REFEC;n = REND * DM * UE
go
!END
"""


def combinar(por_caso, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    c_seg = [("CASO", "N"), ("CASOID", "A", 32)] + C_SEG
    c_cic = [("CASO", "N"), ("CASOID", "A", 32)] + C_CICLO
    seg, cic = [], []
    for i, (caso, s, c) in enumerate(por_caso, 1):
        seg += [[i, caso] + f for f in s]
        cic += [[i, caso] + f for f in sorted(c)]
    n1 = escribir(os.path.join(carpeta, "segtodos.dm"), c_seg, seg, "Segmentos de los casos. " + ADVERTENCIA)
    n2 = escribir(os.path.join(carpeta, "ciclotod.dm"), c_cic, cic, "Ciclo fijo por caso y equipo (Excel)")
    with open(os.path.join(carpeta, "ciclo.mac"), "w", encoding="ascii", newline="\r\n") as fh:
        fh.write(MACRO)
    return n1, n2


def cargar_entradas(lista_equipos=None):
    params = {c["clave"]: c["valor"] for g in leer_json("params.json")["grupos"] for c in g["campos"]}
    todos = {e["n"]: e for e in leer_json("equipos.json")["equipos"]}
    if lista_equipos is None:
        lista_equipos = sorted({int(params["n_de_equipo"]), 1} & set(todos))
    equipos = {n: todos[n] for n in lista_equipos}
    return params, equipos, leer_json("secciones.json")["secciones"], leer_json("casos.json")["casos"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--casos")
    ap.add_argument("--equipos")
    a = ap.parse_args()
    params, equipos, secciones, casos = cargar_entradas([int(x) for x in a.equipos.split(",")] if a.equipos else None)
    elegidos = a.casos.split(",") if a.casos else [c["id"] for c in casos]
    por_caso = []
    for c in casos:
        if c["id"] in elegidos:
            r, seg, cic = convertir(c["id"], c["archivo"], params, equipos, secciones)
            por_caso.append((c["id"], seg, cic))
            print(c["id"], " ".join("%s=%d" % kv for kv in r.items()))
    if not a.casos:
        print("dm: segtodos=%d ciclotod=%d + ciclo.mac" % combinar(por_caso, os.path.join(SALIDA, "dm")))
    print("tablas en", SALIDA)


if __name__ == "__main__":
    sys.exit(main())
