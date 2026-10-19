"""Gestor de la instancia de Studio RM para el MCP (plan V2): un hilo COM, una llamada a la vez, vigilante de diálogos, narración.

- Hilo COM STA propio: toda llamada a Studio RM pasa por `Studio.llamar(f)`, que la encola y espera. Así nunca hay dos llamadas a
  la vez (ParseCommand rechaza "Another command is already running") y los objetos COM no cruzan de hilo.
- Conexión: `Dispatch("Datamine.StudioRM.Application")` se engancha a la instancia abierta (fábrica ATL MULTIPLEUSE; no está en
  la ROT, así que GetActiveObject no sirve). Si no hay ninguna abierta, solo se lanza con `lanzar=True`; arranca oculta (-Embedding)
  y se hace visible para que no se cierre al soltarla. Se espera a que responda `Version` (antes de eso CreateProject da
  RPC_E_SERVERFAULT).
- Vigilante: mientras una llamada espera, lista los diálogos de StudioRM.exe por Win32. Cierra solo los "Error de script" de la
  página de inicio (WM_CLOSE) y reporta los demás en la respuesta. Si se pasa del tope, responde TOPE con los diálogos vistos.
- Sin puntero ni teclado: nada aquí mueve el ratón, envía teclas ni captura la pantalla.
Fuentes: _decomp/com_registro/FICHA.md, KB_Datamine/HECHOS.md, docs/PRUEBAS_EN_VIVO.md.
"""
import concurrent.futures
import os
import queue
import sys
import threading
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "tools"))
import dialogos  # noqa: E402

PROGID = "Datamine.StudioRM.Application"


class Tope(Exception):
    pass


class Studio:
    def __init__(self):
        self._q = queue.Queue()
        self._hilo = threading.Thread(target=self._bucle, name="studio-com", daemon=True)
        self._hilo.start()
        self.app = None              # solo se usa dentro del hilo COM
        self.bloqueado = False       # una llamada quedó colgada (diálogo): las siguientes no se encolan
        self.dialogos_vistos = []

    # ---------------------------------------------------------------- hilo COM
    def _bucle(self):
        import pythoncom
        pythoncom.CoInitialize()
        while True:
            f, fut = self._q.get()
            if not fut.set_running_or_notify_cancel():
                continue
            try:
                fut.set_result(f())
            except BaseException as e:  # noqa: BLE001
                fut.set_exception(e)

    def llamar(self, f, tope=120.0):
        """Ejecuta f() en el hilo COM. Mientras espera, vigila diálogos. Devuelve (resultado, diálogos vistos)."""
        if self.bloqueado:
            raise Tope("Studio RM quedó esperando en una llamada anterior (diálogo abierto): resolverlo o reiniciar el MCP. "
                       "Diálogos: %s" % self.dialogos_vistos)
        fut = concurrent.futures.Future()
        self._q.put((f, fut))
        fin, vistos = time.time() + tope, []
        while True:
            try:
                return fut.result(timeout=0.5), vistos
            except concurrent.futures.TimeoutError:
                pass
            vistos = self._vigilar(vistos)
            if time.time() > fin:
                self.bloqueado = True
                self.dialogos_vistos = vistos
                raise Tope("TOPE de %.0f s: Studio RM no respondió. Diálogos vistos: %s" % (tope, vistos))

    def _vigilar(self, vistos):
        try:
            ventanas = dialogos.listar()
        except Exception:  # noqa: BLE001
            return vistos
        for v in ventanas:
            if v["principal"] or not v["titulo"]:
                continue
            if v["titulo"] == "Error de script":
                dialogos.cerrar("Error de script")
                nota = "cerrado 'Error de script' (página de inicio)"
            elif v["clase"] == "#32770" and v["botones"] in (["Aceptar"], ["OK"]):
                # aviso informativo de un solo botón (p. ej. "Command … is now obsolete"): se confirma y se informa su texto
                texto = " ".join(c["texto"] for c in dialogos.hijos(v["hwnd"]) if c["clase"] == "Static" and c["texto"]).replace("\r", " ")
                dialogos.pulsar(v["titulo"], v["botones"][0])
                nota = "aviso confirmado: %s" % texto[:200]
            else:
                nota = "abierto: %s %s botones=%s" % (v["titulo"], v["textos"][:6], v["botones"])
            if nota not in vistos:
                vistos.append(nota)
        return vistos

    # ---------------------------------------------------------------- conexión
    def abierto(self):
        return bool(dialogos.pids_studio())

    def conectar(self, lanzar=False, espera=90.0):
        if not self.abierto() and not lanzar:
            raise RuntimeError("Studio RM no está abierto. Ábrelo tú, o pide al MCP que lo lance (lanzar=true), solo con permiso del usuario.")

        def _conectar():
            import win32com.client as w
            if self.app is None:
                self.app = w.Dispatch(PROGID)
            fin, ultimo = time.time() + espera, None
            while time.time() < fin:
                try:
                    version = self.app.Version
                    self.app.Visible = True
                    return {"version": version, "titulo": self.app.Caption}
                except Exception as e:  # noqa: BLE001
                    ultimo = e
                    time.sleep(1.0)
            raise RuntimeError("Studio RM no terminó de arrancar en %.0f s: %s" % (espera, ultimo))
        return self.llamar(_conectar, tope=espera + 30)

    def asegurar(self):
        if self.app is None:
            self.conectar()

    def ejecutar(self, f, tope=120.0):
        """Conecta si hace falta y ejecuta f(app) en el hilo COM."""
        self.asegurar()
        return self.llamar(lambda: f(self.app), tope=tope)

    # ---------------------------------------------------------------- narración
    def narrar(self, texto):
        def _n(app):
            try:
                out = app.ControlBars.Output
                out.Visible = True
                out.WriteLine("[MCP] " + texto)
                return True
            except Exception:  # noqa: BLE001
                return False
        try:
            return self.ejecutar(_n, tope=20)[0]
        except Exception:  # noqa: BLE001
            return False
