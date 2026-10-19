"""Vigilante de diálogos de Studio RM (gestor de instancia, plan V2): los lista y los responde por mensajes Win32.

Sin puntero ni teclado: busca las ventanas de nivel superior del proceso StudioRM.exe que no son la principal
(diálogos modales, "Error de script" del navegador embebido, avisos) y pulsa un botón por su texto con BM_CLICK
(PostMessage, no bloquea). Así un cliente COM que quedó esperando por un diálogo se libera.

Uso:
  python -I tools\\dialogos.py listar
  python -I tools\\dialogos.py pulsar "<título o parte>" "<texto del botón>"     p. ej. pulsar "Error de script" "No"
"""
import json
import sys

import win32api
import win32con
import win32gui
import win32process

BM_CLICK = 0x00F5


def pids_studio():
    import subprocess
    salida = subprocess.run(["tasklist", "/fi", "imagename eq StudioRM.exe", "/fo", "csv", "/nh"], capture_output=True, text=True).stdout
    return {int(l.split('","')[1]) for l in salida.splitlines() if l.startswith('"StudioRM.exe"')}


def hijos(hwnd):
    out = []

    def cb(h, _):
        out.append({"hwnd": h, "clase": win32gui.GetClassName(h), "texto": win32gui.GetWindowText(h),
                    "visible": bool(win32gui.IsWindowVisible(h)), "id": win32gui.GetDlgCtrlID(h)})
        return True
    try:
        win32gui.EnumChildWindows(hwnd, cb, None)
    except win32gui.error:
        pass
    return out


def listar():
    pids = pids_studio()
    ventanas = []

    def cb(h, _):
        if not win32gui.IsWindowVisible(h):
            return True
        _, pid = win32process.GetWindowThreadProcessId(h)
        if pid in pids:
            clase, titulo = win32gui.GetClassName(h), win32gui.GetWindowText(h)
            ventanas.append({"hwnd": h, "pid": pid, "clase": clase, "titulo": titulo,
                             # la principal es la ventana MFC sin dueño; un MessageBox también se titula "Studio RM"
                             "principal": clase.startswith("Afx:") and not win32gui.GetWindow(h, win32con.GW_OWNER),
                             "dueno": win32gui.GetWindow(h, win32con.GW_OWNER),
                             "textos": [c["texto"] for c in hijos(h) if c["texto"] and c["visible"]][:20],
                             "botones": [c["texto"] for c in hijos(h) if c["clase"] == "Button" and c["visible"] and c["texto"]]})
        return True
    win32gui.EnumWindows(cb, None)
    return ventanas


def pulsar(titulo, boton):
    for v in listar():
        if v["principal"] or titulo.lower() not in v["titulo"].lower():
            continue
        for c in hijos(v["hwnd"]):
            if c["clase"] == "Button" and c["texto"].replace("&", "").strip().lower() == boton.lower():
                win32api.PostMessage(c["hwnd"], BM_CLICK, 0, 0)
                return {"pulsado": c["texto"], "dialogo": v["titulo"], "hwnd": v["hwnd"]}
        return {"error": "sin botón '%s'" % boton, "botones": v["botones"], "dialogo": v["titulo"]}
    return {"error": "sin diálogo '%s'" % titulo}


def cerrar(titulo):
    """WM_CLOSE al diálogo (la X): sirve para los diálogos HTML de Trident, cuyos botones no son controles Win32."""
    hechos = []
    for v in listar():
        if not v["principal"] and titulo.lower() in v["titulo"].lower():
            win32api.PostMessage(v["hwnd"], win32con.WM_CLOSE, 0, 0)
            hechos.append({"cerrado": v["titulo"], "clase": v["clase"], "hwnd": v["hwnd"]})
    return hechos or {"error": "sin diálogo '%s'" % titulo}


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "listar":
        print(json.dumps(listar(), ensure_ascii=False, indent=1))
    elif len(sys.argv) >= 3 and sys.argv[1] == "cerrar":
        print(json.dumps(cerrar(sys.argv[2]), ensure_ascii=False))
    elif len(sys.argv) >= 4 and sys.argv[1] == "pulsar":
        print(json.dumps(pulsar(sys.argv[2], sys.argv[3]), ensure_ascii=False))
    else:
        print(__doc__)
