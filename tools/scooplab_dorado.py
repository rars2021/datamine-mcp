"""Dorado de Scooplab: ciclo de acarreo por caso con el motor de Scooplab (solo lectura), para compararlo con Datamine.

Corre `engine.modelo.Modelo().usar_caso(k)` y `ciclo_en_red(e)` para el equipo seleccionado (params B5) y el ST3.5 (n=1),
más el ciclo del Excel (`ciclo_calculado`, 80 m) y el de la tesis. Escribe _salidas/ciclos/scooplab_dorado.json.
Las rutas de los casos son de diseño (red.json, casos/*.json), no topografía.

Uso: python -I tools\\scooplab_dorado.py
"""
import datetime as dt
import json
import os
import subprocess
import sys

SCOOPLAB = r"C:\Dev-Rars\softmin\scooplab"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "_salidas", "ciclos", "scooplab_dorado.json")

sys.dont_write_bytecode = True  # Scooplab es solo lectura
sys.path.insert(0, SCOOPLAB)
from engine.modelo import Modelo  # noqa: E402


def git(*a):
    return subprocess.run(["git", "-C", SCOOPLAB] + list(a), capture_output=True, text=True).stdout.strip()


def main():
    m = Modelo()
    p = m.p
    sel = int(p.n_de_equipo)
    equipos = {}
    for n in sorted({sel, 1}):
        e = m.equipo(n)
        casos = {}
        for c in m.casos:
            m.usar_caso(c["id"])
            r = m.ciclo_en_red(e)
            casos[c["id"]] = {k: round(v, 6) for k, v in r.items()}
        equipos[str(n)] = {"id": e.id, "modelo": e.modelo, "peso_kg": e.peso_kg, "carga_util_kg": e.carga_util_kg,
                           "potencia_kw": e.potencia_kw, "cuchara_m3": e.cuchara_m3,
                           "capacidad_cuchara_tcs": round(m.capacidad_cuchara(e), 6),
                           "seleccionado": n == sel, "casos": casos}
    m.usar_caso(m.casos[0]["id"])
    doc = {
        "origen": "motor de Scooplab (engine.modelo.Modelo.ciclo_en_red), rama %s, commit %s" % (git("branch", "--show-current"),
                                                                                                 git("rev-parse", "--short", "HEAD")),
        "fecha": dt.datetime.now().isoformat(timespec="seconds"),
        "advertencia": "Las rutas de los casos son trazos de diseño (red.json, casos/*.json), no topografía de la mina.",
        "parametros": {k: p.get(k) for k in ("tiempo_de_carga", "tiempo_de_descarga", "demoras_variables", "velocidad_cargado",
                                             "velocidad_vacio", "distancia_ida_cargado", "distancia_retorno_vacio",
                                             "disponibilidad_mecanica", "utilizacion_efectiva", "ciclo_de_la_tesis")},
        "regla_velocidad": "v = min(v_plano, 0.49 x P / (m x g x (0.03 + pendiente))), g = 9.81; t = L / v (engine/red.py)",
        "casos": [{"id": c["id"], "nombre": c["nombre"], "archivo": c["archivo"]} for c in m.casos],
        "equipos": equipos,
        "excel": {"ciclo_min": round(m.ciclo_calculado(), 6), "fuente": "Caso_Practico_Scoop_Uchucchacua v3.xlsx, Datos_Entrada B34"},
        "tesis": {"ciclo_min": 3.0, "rend_nominal_tcsh": 83.4, "capacidad_cuchara_tcs": 4.17, "pdf_pag": 72, "impresa_pag": 60,
                  "dm": 0.80, "ue": 0.75, "dm_ue_pdf_pag": 73, "fuente": "Deudor Yalico 2019, Tablas 21 y 22"},
    }
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    with open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    for n, e in equipos.items():
        for k, r in e["casos"].items():
            print("%s %-22s ciclo %.3f min  ida %.2f m  vuelta %.2f m  desnivel %+.2f m" % (
                e["modelo"][-6:], k, r["ciclo"], r["d_acarreo"], r["d_retorno"], r["desnivel"]))
    print("escrito", SALIDA)


if __name__ == "__main__":
    main()
