"""Muestra en vivo un caso de Scooplab en la vista 3D de Studio RM (COM, sin puntero).

Sobre el proyecto activo (el de live_ciclo_scooplab.py, que ya tiene segv.dm con V y T por segmento):
  1. deja visibles las ventanas Command y Output y narra cada paso en Output (IDmOutputControlBar.WriteLine);
  2. copia y agrega al proyecto los ejes, curvas, nodos y ruta del caso (trazo de diseño, no topografía);
  3. corre la macro VISTA: COPY por caso y equipo, MGSORT, JOIN ruta + velocidades, EXTRA con COLOUR según la velocidad
     (lo calcula Datamine) y MGSORT por PVALUE/PTN para que sean strings;
  4. carga todo en la vista 3D (IDmData.LoadFile) con pausas y encuadra (zoom-all-extents).
Uso: timeout 240 python -I tools\\mostrar_caso.py [caso] [equipo] [pausa_s]      (por defecto rampa_fernando 2 3)
"""
import os
import shutil
import sys
import time

import pythoncom
import win32com.client as w

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CICLOS = os.path.join(RAIZ, "_salidas", "ciclos")
CASOS = ["rampa_fernando", "subida", "ventana_negativa", "ciclo_minado"]
PREF = {"rampa_fernando": "rf", "subida": "su", "ventana_negativa": "vn", "ciclo_minado": "cm"}

MACRO = """!START VISTA
!REM Ruta del caso coloreada por velocidad (Datamine). Trazo de diseno.
!COPY &IN(segv),&OUT({p}seg1),CASO={caso}
!COPY &IN({p}seg1),&OUT({p}seg2),EQUIPO={eq}
!MGSORT &IN({p}seg2),&OUT({p}segk),*KEY1(SEG)
!MGSORT &IN({p}ruta),&OUT({p}rutk),*KEY1(SEG)
!JOIN &IN1({p}rutk),&IN2({p}segk),&OUT({p}rutj),*KEY1(SEG)
!EXTRA &IN({p}rutj),&OUT({p}rutc),@PRINT=1
COLOUR;n = 3
if (V < 11.9)
  COLOUR = 6
end
if (V < 8.1)
  COLOUR = 2
end
go
!MGSORT &IN({p}rutc),&OUT({p}vel),*KEY1(PVALUE),*KEY2(PTN)
!END
"""


class Narrador:
    def __init__(self, app):
        self.out = None
        try:
            self.out = app.ControlBars.Output
            app.ControlBars.Output.Visible = True
        except Exception:  # noqa: BLE001
            self.out = None
        try:
            app.ControlBars.Command.Visible = True
        except Exception:  # noqa: BLE001
            pass

    def __call__(self, texto):
        print(texto)
        if self.out is not None:
            try:
                self.out.WriteLine("[MCP] " + texto)
            except Exception:  # noqa: BLE001
                self.out = None


def main():
    caso = sys.argv[1] if len(sys.argv) > 1 else "rampa_fernando"
    eq = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    pausa = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
    p = PREF[caso]
    pythoncom.CoInitialize()
    app = w.Dispatch("Datamine.StudioRM.Application")
    app.Visible = True
    proj = app.ActiveProject
    carpeta = proj.Folder
    di = Narrador(app)
    di("Caso %s, equipo n=%d, proyecto %s. Trazo de diseño de Scooplab, no topografía." % (caso, eq, proj.Title))
    if not os.path.exists(os.path.join(carpeta, "segv.dm")):
        di("Falta segv.dm en el proyecto: correr antes live_ciclo_scooplab.py")
        return 1
    for t in ("ejes", "curvas", "nodos", "ruta"):
        dst = os.path.join(carpeta, "%s%s.dm" % (p, t))
        shutil.copy2(os.path.join(CICLOS, caso, t + ".dm"), dst)
        proj.AddFile(dst)
    di("Tablas del caso agregadas al proyecto: %sejes, %scurvas, %snodos, %sruta" % (p, p, p, p))
    time.sleep(pausa)

    mac = os.path.join(carpeta, "vista.mac")
    with open(mac, "w", encoding="ascii", newline="\r\n") as fh:
        fh.write(MACRO.format(p=p, caso=CASOS.index(caso) + 1, eq=eq))
    meta = os.path.join(carpeta, p + "vel.dm")
    if os.path.exists(meta):
        os.remove(meta)
    di("Macro VISTA: COPY, MGSORT, JOIN y EXTRA (COLOUR por velocidad: 2 si V <= 8 km/h, 6 si V < 11.9, 3 si V >= 11.9)")
    app.ParseCommand("xrun vista.mac VISTA")
    fin = time.time() + 90
    while time.time() < fin and not os.path.exists(meta):
        app.PumpMessages()
        time.sleep(0.5)
    if not os.path.exists(meta):
        di("La macro VISTA no escribió %svel.dm: ver la ventana Command" % p)
        return 1
    time.sleep(pausa)

    datos = proj.Data
    for t, texto in (("ejes", "ejes de las labores por tramo"), ("curvas", "curvas muestreadas con su radio"),
                     ("nodos", "nodos: frente, cámara, echadero"), ("vel", "ruta del scoop coloreada por velocidad")):
        di("Cargando en la vista 3D: %s%s (%s)" % (p, t, texto))
        datos.LoadFile(os.path.join(carpeta, "%s%s.dm" % (p, t)))
        app.ParseCommand("zoom-all-extents")
        app.PumpMessages()
        time.sleep(pausa)
    di("Listo: %d objetos cargados en la vista 3D." % datos.GetObjectCount())
    return 0


if __name__ == "__main__":
    sys.exit(main())
