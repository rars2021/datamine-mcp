"""Imagen de la ventana de Studio RM por PrintWindow (PW_RENDERFULLCONTENT), sin capturar la pantalla ni mover nada.

Toma IDmApplication.WindowHandle por COM y copia el contenido de esa ventana a un PNG, aunque esté detrás de otras.
Uso: timeout 60 python -I tools\\captura_ventana.py <salida.png>
"""
import ctypes
import os
import sys

import pythoncom
import win32com.client as w
import win32gui
import win32ui

PW_RENDERFULLCONTENT = 2


def capturar(hwnd, salida):
    l, t, r, b = win32gui.GetWindowRect(hwnd)
    ancho, alto = r - l, b - t
    hdc = win32gui.GetWindowDC(hwnd)
    dc = win32ui.CreateDCFromHandle(hdc)
    mem = dc.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap()
    bmp.CreateCompatibleBitmap(dc, ancho, alto)
    mem.SelectObject(bmp)
    ok = ctypes.windll.user32.PrintWindow(hwnd, mem.GetSafeHdc(), PW_RENDERFULLCONTENT)
    bmp.SaveBitmapFile(mem, salida)          # BMP; la .venv no trae Pillow: convertir aparte si hace falta PNG
    win32gui.DeleteObject(bmp.GetHandle())
    mem.DeleteDC()
    dc.DeleteDC()
    win32gui.ReleaseDC(hwnd, hdc)
    return ok, (ancho, alto)


def main():
    salida = os.path.abspath(sys.argv[1])
    pythoncom.CoInitialize()
    hwnd = int(w.Dispatch("Datamine.StudioRM.Application").WindowHandle)
    ok, tam = capturar(hwnd, salida)
    print("PrintWindow=%s %dx%d %s" % (ok, tam[0], tam[1], salida))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
