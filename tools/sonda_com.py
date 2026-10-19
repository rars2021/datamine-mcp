"""Sonda COM de Studio RM (con permiso del usuario): se conecta a la instancia abierta y lee o cambia opciones.

`Dispatch("Datamine.StudioRM.Application")` se conecta a la instancia que ya está abierta (comprobado el 18-10-2026:
GetActiveObject falla, Dispatch no). Siempre se corre con tope: `timeout 60 python tools\\sonda_com.py ...`.

  sonda_com.py leer                       estado de la app, proyecto activo y opciones que generan diálogos
  sonda_com.py opcion <Nombre> <valor>    cambia una opción de IDmOptions y guarda el valor previo en _salidas\\opciones_previas.json
"""
import datetime as dt
import json
import os
import sys

import pythoncom
import win32com.client as w

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIAS = os.path.join(RAIZ, "_salidas", "opciones_previas.json")
OPCIONES = ("DefaultStartPage", "StartUpCommand", "UseOnlineSystems", "WarnWhenOverwritingFiles", "ProjectSwitchWarning",
            "ConfirmSaveDataOnUnload", "ShowTipOfTheDay", "ScriptRecordMode", "ProjectConfirmWFPFilename")


def app():
    pythoncom.CoInitialize()
    return w.Dispatch("Datamine.StudioRM.Application")


def leer():
    a = app()
    r = {"Caption": a.Caption, "Version": a.Version, "Visible": a.Visible, "WindowHandle": a.WindowHandle,
         "ventana": [a.Left, a.Top, a.Right, a.Bottom]}
    try:
        p = a.ActiveProject
        r["proyecto"] = {"Title": p.Title, "Folder": p.Folder, "FullName": getattr(p, "FullName", None)} if p else None
    except Exception as e:  # noqa: BLE001
        r["proyecto"] = "error: %s" % e
    o = a.Options
    r["opciones"] = {k: getattr(o, k) for k in OPCIONES}
    return r


def opcion(nombre, valor):
    a = app()
    o = a.Options
    previo = getattr(o, nombre)
    v = {"true": True, "false": False}.get(valor.lower(), valor)
    if isinstance(previo, int) and not isinstance(previo, bool) and not isinstance(v, bool):
        v = int(v)
    setattr(o, nombre, v)
    previas = json.load(open(PREVIAS, encoding="utf-8")) if os.path.exists(PREVIAS) else {}
    previas.setdefault(nombre, {"valor": previo, "fecha": dt.datetime.now().isoformat(timespec="seconds")})
    os.makedirs(os.path.dirname(PREVIAS), exist_ok=True)
    json.dump(previas, open(PREVIAS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return {"opcion": nombre, "previo": previo, "nuevo": getattr(o, nombre)}


if __name__ == "__main__":
    if sys.argv[1:2] == ["leer"]:
        print(json.dumps(leer(), ensure_ascii=False, indent=1, default=str))
    elif sys.argv[1:2] == ["opcion"] and len(sys.argv) == 4:
        print(json.dumps(opcion(sys.argv[2], sys.argv[3]), ensure_ascii=False, default=str))
    else:
        print(__doc__)
