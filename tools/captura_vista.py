"""Exporta la vista 3D de Studio RM a un archivo por la API (IDmDesign.SaveViewAsVectorFormat), sin capturar la pantalla.

Uso: timeout 60 python -I tools\\captura_vista.py <salida.(emf|svg|pdf|wmf)> [parametros]
Si el formato es EMF/WMF, se convierte a PNG con Pillow para poder verlo.
"""
import os
import sys

import pythoncom
import win32com.client as w


def main():
    salida = os.path.abspath(sys.argv[1])
    params = sys.argv[2] if len(sys.argv) > 2 else ""
    pythoncom.CoInitialize()
    app = w.Dispatch("Datamine.StudioRM.Application")
    d = app.ActiveProject.Design
    d.SaveViewAsVectorFormat(salida, params)
    print("escrito" if os.path.exists(salida) else "no escrito", salida, os.path.getsize(salida) if os.path.exists(salida) else 0)
    if os.path.exists(salida) and salida.lower().endswith((".emf", ".wmf")):
        try:
            from PIL import Image
            png = os.path.splitext(salida)[0] + ".png"
            Image.open(salida).save(png)
            print("png", png)
        except Exception as e:  # noqa: BLE001
            print("sin png:", e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
