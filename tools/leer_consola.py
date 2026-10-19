"""Lee el texto de las ventanas Command y Output de Studio RM (solo lectura, mensajes Win32; sin puntero).

Toma los WindowHandle de IDmApplication.ControlBars.Command / .Output por COM y lee el texto de sus controles de edición
con WM_GETTEXT. Uso: timeout 60 python -I tools\\leer_consola.py [lineas]
"""
import ctypes
import sys

import pythoncom
import win32com.client as w
import win32con
import win32gui

WM_GETTEXT, WM_GETTEXTLENGTH = 0x000D, 0x000E


def texto(h):
    n = ctypes.windll.user32.SendMessageW(h, WM_GETTEXTLENGTH, 0, 0)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    ctypes.windll.user32.SendMessageW(h, WM_GETTEXT, n + 1, buf)
    return buf.value


def textos(raiz):
    out = []

    def cb(h, _):
        c = win32gui.GetClassName(h)
        if any(k in c.lower() for k in ("edit", "rich", "listbox", "static")):
            t = texto(h)
            if t.strip():
                out.append((c, t))
        return True
    win32gui.EnumChildWindows(raiz, cb, None)
    return out


def leer(n=60):
    pythoncom.CoInitialize()
    app = w.Dispatch("Datamine.StudioRM.Application")
    res = {}
    for nombre in ("Command", "Output"):
        try:
            h = getattr(app.ControlBars, nombre).WindowHandle
            res[nombre] = textos(h)
        except Exception as e:  # noqa: BLE001
            res[nombre] = [("error", str(e))]
    for nombre, lst in res.items():
        print("===== %s" % nombre)
        for c, t in lst:
            lineas = t.replace("\r", "").split("\n")
            print("-- %s (%d líneas)" % (c, len(lineas)))
            print("\n".join(lineas[-n:]))


if __name__ == "__main__":
    leer(int(sys.argv[1]) if len(sys.argv) > 1 else 60)
