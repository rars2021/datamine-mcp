"""Cambia o agrega filas del mapa de funciones sin leerlo entero. Nunca baja un estado.

  marcar.py ver <id>
  marcar.py set <id> estado=definido via="ParseCommand(...)" nota="..." origen="..." [tools=a,b] [pruebas=x]
  marcar.py nueva <id> canal=comando nombre=... desc=... estado=planeado via=... origen=...
  marcar.py descartar <id> razon="..."      (exige razón técnica comprobada)
"""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPA = os.path.join(RAIZ, "datamine-mcp", "server", "recetas", "funciones.json")
ORDEN = {"descartado": 0, "planeado": 1, "definido": 2, "validado": 3, "registrado": 4}


def kv(args):
    d = {}
    for a in args:
        k, _, v = a.partition("=")
        d[k] = [x for x in v.split(",") if x] if k in ("tools", "pruebas") else v
    return d


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    acc, id_ = sys.argv[1], sys.argv[2]
    fs = json.load(open(MAPA, encoding="utf-8"))
    idx = {f["id"]: i for i, f in enumerate(fs)}
    d = kv(sys.argv[3:])
    if acc == "ver":
        print(json.dumps(fs[idx[id_]], ensure_ascii=False, indent=1) if id_ in idx else f"no existe {id_}")
        return 0
    if acc == "nueva":
        if id_ in idx:
            print(f"ya existe {id_}: usar set")
            return 1
        f = {"id": id_, "canal": d.get("canal", id_.split(":")[0]), "nombre": d.get("nombre", id_.split(":", 1)[-1]),
             "desc": d.get("desc", ""), "estado": d.get("estado", "planeado"), "via": d.get("via", ""),
             "origen": d.get("origen", ""), "tools": d.get("tools", []), "pruebas": d.get("pruebas", []), "nota": d.get("nota", "")}
        if f["estado"] not in ORDEN or f["estado"] == "descartado":
            print("estado inválido para una fila nueva")
            return 1
        fs.append(f)
    elif acc in ("set", "descartar"):
        if id_ not in idx:
            print(f"no existe {id_}")
            return 1
        f = fs[idx[id_]]
        if acc == "descartar":
            if not d.get("razon"):
                print("falta razon=")
                return 1
            f["estado"], f["nota"] = "descartado", ("DESCARTADO: " + d["razon"] + " | " + f.get("nota", "")).strip(" |")
        else:
            nuevo = d.pop("estado", None)
            if nuevo:
                if nuevo not in ORDEN or ORDEN[nuevo] < ORDEN[f["estado"]]:
                    print(f"no se baja un estado ({f['estado']} -> {nuevo})")
                    return 1
                if nuevo in ("registrado", "validado") and not (d.get("pruebas") or f["pruebas"]):
                    print("%s exige pruebas=" % nuevo)
                    return 1
                f["estado"] = nuevo
            for k, v in d.items():
                if k in ("tools", "pruebas"):
                    f[k] = sorted(set(f[k]) | set(v))
                elif k in ("via", "nota", "origen", "desc"):
                    f[k] = v
    else:
        print(__doc__)
        return 1
    with open(MAPA, "w", encoding="utf-8") as fh:
        json.dump(fs, fh, ensure_ascii=False, indent=1)
    print(f"{acc} {id_}: {fs[idx[id_]]['estado'] if id_ in idx else 'nueva'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
