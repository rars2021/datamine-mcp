"""Cámara de la ventana 3D de Studio RM por COM, sin puntero.

Dirección: `view-by-three-points @point=x,y,z,1 ×3` por ParseCommand. Fija la vista normal al plano de los tres puntos (la
forma que graban los scripts para un clic en la vista). Se arma el plano perpendicular a la dirección pedida que pasa por el centro.
Zoom y centro: `ActiveProject.Design.ViewDef.SetViewExtents` (ViewSizeH/V y Scale son de solo lectura) + `redraw-display`.
`Design.ViewDef.SetViewDirection` no gira la ventana 3D, y `VR.ViewDef` es la ventana VR (lee ceros).

  camara.py leer
  camara.py ver <azi> <elev> <xc> <yc> <zc> <tam>    azimut (grados desde el norte, hacia el este) desde donde se mira,
                                                     elevación sobre el horizonte (90 = planta) y tamaño horizontal (m)
"""
import json
import math
import sys

import pythoncom
import win32com.client as w


def conectar():
    pythoncom.CoInitialize()
    return w.Dispatch("Datamine.StudioRM.Application")


def leer(app):
    v = app.ActiveProject.Design.ViewDef
    r = {}
    for k in ("ViewAzimuth", "ViewDip", "ViewCentreX", "ViewCentreY", "ViewCentreZ", "ViewSizeH", "ViewSizeV"):
        try:
            r[k] = getattr(v, k)
        except Exception as e:  # noqa: BLE001
            r[k] = "error %s" % (e.excepinfo[5] if getattr(e, "excepinfo", None) else e)
    return r


def puntos_plano(azi, elev, c, lado=10.0):
    """Tres puntos del plano que pasa por c, perpendicular a la visual desde (azi, elev), ordenados para que la normal mire al ojo."""
    a, e = math.radians(azi), math.radians(elev)
    ojo = (math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))       # del centro hacia el observador
    der = (math.cos(a), -math.sin(a), 0.0)                                            # derecha en pantalla (horizontal)
    arr = (ojo[1] * der[2] - ojo[2] * der[1], ojo[2] * der[0] - ojo[0] * der[2], ojo[0] * der[1] - ojo[1] * der[0])
    p1 = c
    p2 = tuple(c[i] + lado * der[i] for i in range(3))
    p3 = tuple(c[i] + lado * arr[i] for i in range(3))
    return p1, p2, p3


def ver(app, azi, elev, centro, tam, invertir=False):
    p1, p2, p3 = puntos_plano(azi, elev, centro)
    if invertir:
        p2, p3 = p3, p2
    app.ParseCommand("view-by-three-points " + " ".join("@point=%.3f,%.3f,%.3f,1" % p for p in (p1, p2, p3)))
    v = app.ActiveProject.Design.ViewDef
    prop = v.ViewSizeV / v.ViewSizeH if v.ViewSizeH else 0.55
    v.SetViewExtents(centro[0], centro[1], centro[2], tam, tam * prop, -3 * tam, 3 * tam)
    app.ParseCommand("redraw-display")
    app.PumpMessages()


if __name__ == "__main__":
    app = conectar()
    if sys.argv[1:2] == ["ver"]:
        a = [float(x) for x in sys.argv[2:8]]
        ver(app, a[0], a[1], (a[2], a[3], a[4]), a[5], invertir="--invertir" in sys.argv)
    print(json.dumps(leer(app), indent=1, default=str))
