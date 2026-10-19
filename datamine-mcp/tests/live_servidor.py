"""Servidor MCP de Datamine EN VIVO, por protocolo MCP (stdio), con experiencia de usuario completa (docs/PRUEBAS_EN_VIVO.md).

Solo con pedido del usuario: se conecta a su Studio RM abierto. Por tools del MCP: crea un proyecto, agrega las tablas del caso
Scooplab, recalcula el ciclo de acarreo con procesos (EXTRA, MGSORT, ACCMLT, STATS, JOIN, COPY) y lo compara con el dorado. Después
lo muestra: ejes, curvas y nodos en la vista 3D; la ruta se construye segmento a segmento con la cámara siguiéndola; órbita y
planta. Cada paso va narrado en Output. Verifica cada función COM contra otra cosa: archivo en disco, ContainsFile, texto de
Output, número de objetos, cámara leída de vuelta, imagen de la ventana. Trazo de diseño, no topografía.
Uso: .venv\\Scripts\\python.exe mapa\\correr_pruebas.py --vivo live_servidor.py
"""
import json
import math
import os
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
SERVIDOR = os.path.join(RAIZ, "datamine-mcp", "server", "servidor.py")
CIC = os.path.join(RAIZ, "_salidas", "ciclos")
DORADO = os.path.join(CIC, "scooplab_dorado.json")
PAUSA = 0.7
fallas = 0


def check(cond, ids, texto):
    global fallas
    print(("OK " if cond else "FALLA ") + ("[%s] " % ",".join(ids) if ids else "") + texto, flush=True)
    fallas += not cond


LOG = os.path.join(RAIZ, "_salidas", "live_servidor_stderr.log")
p = subprocess.Popen([sys.executable, "-B", SERVIDOR], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(LOG, "w"),
                     text=True, encoding="utf-8", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
_id = 0


def rpc(metodo, params=None, aviso=False):
    global _id
    m = {"jsonrpc": "2.0", "method": metodo}
    if params is not None:
        m["params"] = params
    if not aviso:
        _id += 1
        m["id"] = _id
    p.stdin.write(json.dumps(m) + "\n")
    p.stdin.flush()
    if aviso:
        return None
    while True:
        linea = p.stdout.readline()
        if not linea:
            raise RuntimeError("servidor cerrado; ver %s" % LOG)
        r = json.loads(linea)
        if r.get("id") == _id:
            if "error" in r:
                raise RuntimeError(r["error"])
            return r["result"]


def tool(_tool, **args):
    r = rpc("tools/call", {"name": _tool, "arguments": args})
    txt = r["content"][0]["text"] if r.get("content") else ""
    out = r.get("structuredContent") or json.loads(txt)
    if out.get("error"):
        print("  ! %s: %s" % (_tool, out["error"]), flush=True)
    if out.get("dialogos"):
        print("  · diálogos: %s" % out["dialogos"], flush=True)
    return out


def narrar(t):
    tool("dm_narrar", texto=t)
    time.sleep(PAUSA)


try:
    rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "live", "version": "0"}})
    rpc("notifications/initialized", aviso=True)
    dor = json.load(open(DORADO, encoding="utf-8"))

    # A. conexión
    c = tool("dm_conectar")
    e = tool("dm_estado")
    check(bool(c.get("version")) and e.get("conectado") and e.get("titulo", "").startswith("Studio RM"),
          ["com:IDmApplication.Version", "com:IDmApplication.Visible[put]", "com:IDmApplication.Caption"],
          "conectado por MCP a la instancia abierta: %s (versión %s)" % (e.get("titulo"), c.get("version")))
    narrar("Prueba en vivo del servidor MCP: ciclo de acarreo del scoop, Mina Socorro (trazo de diseño de Scooplab, no topografía).")

    # B-C. proyecto y tablas
    carpeta = os.path.realpath(os.path.join(CIC, "mcp_" + time.strftime("%Y%m%d_%H%M%S")))
    r = tool("dm_proyecto_crear", nombre="ciclo_mcp", carpeta=carpeta)
    check(os.path.exists(os.path.join(carpeta, "ciclo_mcp.rmproj")) and r.get("carpeta", "").lower() == carpeta.lower(),
          ["com:IDmApplication.CreateProject", "com:IDmProject.Folder", "com:IDmDocument.Title"],
          "dm_proyecto_crear: %s\\ciclo_mcp.rmproj escrito en disco" % carpeta)
    fuentes = [os.path.join(CIC, "dm", "segtodos.dm"), os.path.join(CIC, "dm", "ciclotod.dm")] + \
              [os.path.join(CIC, "rampa_fernando", t + ".dm") for t in ("ejes", "curvas", "nodos", "ruta")]
    r = tool("dm_proyecto_agregar", rutas=fuentes)
    check(r.get("en_proyecto") == [True] * len(fuentes), ["com:IDmProject.AddFile", "com:IDmProject.ContainsFile"],
          "dm_proyecto_agregar: %s (ContainsFile = sí en todas)" % ", ".join(r.get("agregadas", [])))
    marca = "control de narración %d" % int(time.time())
    tool("dm_narrar", texto=marca)
    out = tool("dm_consola", ventana="Output", lineas=10)
    check(any(marca in l for l in out.get("lineas", [])),
          ["com:IDmOutputControlBar.WriteLine", "com:IDmControlBars.Output", "com:IDmControlBar.WindowHandle", "com:IDmControlBar.Visible[put]"],
          "dm_narrar escribe en Output y se lee de vuelta de la ventana")

    # E-G. ciclo con procesos
    narrar("Paso 1: EXTRA calcula velocidad y tiempo por segmento (v = min(v_plano, 0.49·P/(m·g·(0.03+i)))).")
    r1 = tool("dm_proceso", nombre="EXTRA", archivos={"IN": "segtodos", "OUT": "segv"}, parametros={"PRINT": 0},
              expresiones=["RES;n = MASA * 9.81 * (0.03 + PEND / 100)", "V;n = VPLANO", "if (RES > 0)",
                           "  V = min(VPLANO, 0.49 * POT * 1000 / RES * 3.6)", "end", "T;n = LONG / 1000 / V * 60"])
    narrar("Paso 2: MGSORT y ACCMLT suman tiempo por caso y equipo; JOIN con los tiempos fijos; EXTRA da el ciclo.")
    r2 = tool("dm_proceso", nombre="MGSORT", archivos={"IN": "segv", "OUT": "segs"}, campos={"KEY1": "CASO", "KEY2": "EQUIPO", "KEY3": "CARGADO"})
    r3 = tool("dm_proceso", nombre="ACCMLT", archivos={"IN": "segs", "OUT": "tot"}, campos={"KEY1": "CASO", "KEY2": "EQUIPO"})
    r4 = tool("dm_proceso", nombre="JOIN", archivos={"IN1": "tot", "IN2": "ciclotod", "OUT": "totc"}, campos={"KEY1": "CASO", "KEY2": "EQUIPO"})
    r5 = tool("dm_proceso", nombre="EXTRA", archivos={"IN": "totc", "OUT": "ciclos"}, parametros={"PRINT": 0},
              expresiones=["CICLO;n = TCARGA + T + TDESC + DEMORAS", "REND;n = CAPTCS * 60 / CICLO"])
    cic = tool("dm_tabla_leer", tabla="ciclos", filas=50, campos=["CASO", "EQUIPO", "CICLO"])
    casos = [x["id"] for x in dor["casos"]]
    peor, txt = 9.0, []
    if cic.get("filas"):
        peor = max(abs(cl - dor["equipos"][str(int(eq))]["casos"][casos[int(ca) - 1]]["ciclo"]) for ca, eq, cl in cic["filas"])
        txt = ["%s n=%d %.3f" % (casos[int(ca) - 1], eq, cl) for ca, eq, cl in cic["filas"]]
    check(len(cic.get("filas", [])) == 8 and peor <= 0.01 and not any(x.get("errores") for x in (r1, r2, r3, r4, r5)),
          ["proceso:EXTRA", "proceso:MGSORT", "proceso:ACCMLT", "proceso:JOIN", "proceso:XRUN", "com:IDmApplication.ParseCommand",
           "com:IDmApplication.ActiveProject"],
          "ciclo por tools del MCP = dorado de Scooplab (peor %.4f min): %s" % (peor, "; ".join(txt)))
    narrar("Ciclo recalculado por Datamine: igual al de Scooplab (peor diferencia %.4f min)." % peor)
    tool("dm_proceso", nombre="STATS", archivos={"IN": "segs", "OUT": "sttot"}, campos={"F1": "T", "KEY1": "CASO", "KEY2": "EQUIPO"})
    st = tool("dm_tabla_leer", tabla="sttot", filas=50, campos=["CASO", "EQUIPO", "FIELD", "TOTAL"])
    to = tool("dm_tabla_leer", tabla="tot", filas=50, campos=["CASO", "EQUIPO", "T"])
    mt = {(a, b): t for a, b, t in to.get("filas", [])}
    dif = max([abs(tt - mt.get((a, b), 1e9)) for a, b, f, tt in st.get("filas", []) if f == "T"] or [1e9])
    check(dif < 1e-9, ["proceso:STATS", "proceso:ACCMLT"], "STATS (TOTAL de T) = ACCMLT por caso y equipo (peor %.1e)" % dif)
    rc = tool("dm_proceso", nombre="COPY", archivos={"IN": "segv", "OUT": "s1"}, criterios={"CASO": 1})
    segv = tool("dm_tabla_leer", tabla="segv", filas=1000, campos=["CASO"])
    n1 = sum(1 for (ca,) in segv.get("filas", []) if ca == 1)
    check(rc.get("salidas", {}).get("s1") == n1 and n1 > 0, ["proceso:COPY"], "COPY con criterio CASO=1: %s filas = %d de segv (DmFile)" % (
        rc.get("salidas", {}).get("s1"), n1))

    # H-J. vista en vivo
    narrar("Paso 3: la ruta en la vista 3D. COPY, MGSORT, JOIN y EXTRA colorean cada segmento por la velocidad de Datamine.")
    tool("dm_proceso", nombre="COPY", archivos={"IN": "s1", "OUT": "s2"}, criterios={"EQUIPO": 2})
    tool("dm_proceso", nombre="MGSORT", archivos={"IN": "s2", "OUT": "s2k"}, campos={"KEY1": "SEG"})
    tool("dm_proceso", nombre="MGSORT", archivos={"IN": "ruta", "OUT": "rutk"}, campos={"KEY1": "SEG"})
    tool("dm_proceso", nombre="JOIN", archivos={"IN1": "rutk", "IN2": "s2k", "OUT": "rutj"}, campos={"KEY1": "SEG"})
    tool("dm_proceso", nombre="EXTRA", archivos={"IN": "rutj", "OUT": "rutc"}, parametros={"PRINT": 0},
         expresiones=["COLOUR;n = 3", "if (V < 11.9)", "  COLOUR = 6", "end", "if (V < 8.1)", "  COLOUR = 2", "end"])
    tool("dm_proceso", nombre="MGSORT", archivos={"IN": "rutc", "OUT": "vel"}, campos={"KEY1": "PVALUE", "KEY2": "PTN"})
    d0 = tool("dm_vista_descargar")
    v = tool("dm_vista_cargar", tablas=["ejes", "curvas", "nodos"], pausa_s=1.0)
    check(d0.get("objetos_en_vista") == 0 and v.get("objetos_en_vista", 0) >= 3,
          ["com:IDmData.LoadFile", "com:IDmData.GetObjectCount", "com:IDmData.UnloadAll", "com:IDmProject.Data", "comando:zoom-all-extents"],
          "vista: descargar todo deja %s objetos; cargar ejes, curvas y nodos deja %s" % (d0.get("objetos_en_vista"), v.get("objetos_en_vista")))
    vel = tool("dm_tabla_leer", tabla="vel", filas=1000, campos=["XP", "YP", "ZP", "PTN", "PVALUE", "COLOUR", "V", "T", "PEND", "LONG"])
    filas = vel.get("filas", [])
    xs, ys, zs = [f[0] for f in filas], [f[1] for f in filas], [f[2] for f in filas]
    centro = [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2]
    tam = 1.3 * max(max(xs) - min(xs), max(ys) - min(ys))
    cam = tool("dm_camara", azimut=0, elevacion=90, centro=centro, tamano=tam)
    le = cam.get("leido", {})
    check(le and max(abs(a - b) for a, b in zip(le["centro"], centro)) < 1e-6 and abs(le["tamano"] - tam) < 1e-6,
          ["com:IDm3DView.SetViewExtents", "com:IDm3DView.ViewCentreX", "com:IDm3DView.ViewSizeH", "com:IDmDesign.ViewDef",
           "com:IDmProject.Design", "comando:view-by-three-points", "comando:redraw-display"],
          "dm_camara: centro y ancho leídos de vuelta = pedidos (%.1f, %.1f, %.1f; %.1f m)" % (centro[0], centro[1], centro[2], tam))
    narrar("Paso 4: construyo la ruta del scoop segmento por segmento; la cámara sigue cada tramo.")
    campos = [{"nombre": n, "tipo": "N"} for n in ("XP", "YP", "ZP", "PTN", "PVALUE", "COLOUR")]
    segs = sorted({int(f[4]) for f in filas})
    hechas = []
    for k, s in enumerate(segs, 1):
        pts = sorted([f for f in filas if int(f[4]) == s], key=lambda f: f[3])
        hechas += [f[:6] for f in pts]
        tool("dm_tabla_escribir", ruta=os.path.join(carpeta, "anim.dm"), campos=campos, filas=hechas, descripcion="animacion")
        tool("dm_vista_cargar", tablas=["anim"], encuadrar=False)
        a, b = pts[0], pts[-1]
        rumbo = math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))
        tool("dm_camara", azimut=(rumbo + 100) % 360, elevacion=32, centro=[(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2],
             tamano=max(22.0, 2.2 * math.dist(a[:3], b[:3])))
        tool("dm_narrar", texto="Seg %d/%d · pendiente %+.0f %% · %.1f m · %.1f km/h · %.1f s" % (k, len(segs), a[8] + 0.0, a[9], a[6], a[7] * 60))
        time.sleep(PAUSA)
    narrar("Órbita alrededor de la red: la rampa baja cargado y el retorno sube vacío.")
    for azi in range(0, 361, 20):
        tool("dm_camara", azimut=azi, elevacion=35, centro=centro, tamano=tam)
        time.sleep(0.2)
    tool("dm_camara", azimut=0, elevacion=90, centro=centro, tamano=tam)
    cap = tool("dm_captura", ruta=os.path.join(carpeta, "vista_final.bmp"))
    check(cap.get("ok") and os.path.getsize(cap["ruta"]) > 100000, ["com:IDmApplication.WindowHandle"],
          "dm_captura: imagen de la ventana de Studio RM (%s px) sin capturar la pantalla" % (cap.get("tamano"),))
    con = tool("dm_consola", lineas=400)
    errores = [l for l in con.get("lineas", []) if ">>> ERR" in l]
    check(con.get("lineas") and not errores, ["com:IDmControlBars.Command"], "consola Command leída: %d líneas, sin >>> ERR (%s)" % (
        len(con.get("lineas", [])), errores[:2]))
    narrar("Fin de la prueba en vivo: ciclo por Datamine = Scooplab, ruta construida y vista en planta.")
    print("proyecto en", carpeta)
finally:
    p.stdin.close()
    p.terminate()
sys.exit(1 if fallas else 0)
