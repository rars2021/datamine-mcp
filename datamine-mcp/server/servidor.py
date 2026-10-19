"""Servidor MCP de Datamine Studio RM (plan V3). Opera la instancia abierta por COM, sin puntero, y deja ver lo que hace.

Cada tool pasa por el gestor (`studio.py`): un hilo COM, una llamada a la vez y vigilante de diálogos. Los procesos corren por
macro (`xrun`, nombre relativo al proyecto, líneas de 80 caracteres con continuación tras coma) y las tablas se leen con DmFile.
La vista 3D se maneja por COM: cargar (`IDmData.LoadFile`), cámara (`view-by-three-points @point=` + `Design.ViewDef.SetViewExtents`)
y narración en la ventana Output (`[MCP] …`). Todo número sale de Datamine.

Arranque: .venv\\Scripts\\python.exe datamine-mcp\\server\\servidor.py   (stdio)
"""
import logging
import os
import re
import sys
import time
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "tools"))
import camara  # noqa: E402
import captura_ventana  # noqa: E402
import dialogos  # noqa: E402
import leer_consola  # noqa: E402
from studio import Studio, Tope  # noqa: E402

LOG = os.path.join(RAIZ, "_salidas", "servidor.log")
os.makedirs(os.path.dirname(LOG), exist_ok=True)
logging.basicConfig(filename=LOG, level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

mcp = MCPServer(name="datamine", title="Datamine Studio RM",
                instructions="Opera Datamine Studio RM por COM, sin puntero. Pide permiso al usuario antes de conectar o lanzar Studio RM. "
                             "En una prueba en vivo: narra cada paso (dm_narrar), construye paso a paso (dm_vista_cargar) y mueve la cámara "
                             "(dm_camara). Los nombres de archivo de los procesos son relativos a la carpeta del proyecto activo, sin extensión.")
studio = Studio()
RO = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
RW = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
ANCHO_MACRO = 80


# ==================================================================== piezas puras (probadas sin Studio RM)

def lineas_proceso(nombre: str, archivos: dict, campos: dict | None = None, parametros: dict | None = None,
                   criterios: dict | None = None, ancho: int = ANCHO_MACRO) -> list[str]:
    """Línea(s) de macro de un proceso: !NOMBRE &IN(a),&OUT(b),*F(c),@P=v,CRIT=v, partidas a `ancho` con continuación tras coma."""
    tokens = ["&%s(%s)" % (k.upper(), v) for k, v in archivos.items()]
    tokens += ["*%s(%s)" % (k.upper(), v) for k, v in (campos or {}).items()]
    tokens += ["@%s=%s" % (k.upper(), v) for k, v in (parametros or {}).items()]
    tokens += ["%s=%s" % (k.upper(), v) for k, v in (criterios or {}).items()]
    cab = "!%s " % nombre.upper()
    lineas, actual = [], cab
    for i, t in enumerate(tokens):
        sep = "," if i < len(tokens) - 1 else ""
        if len(actual) + len(t) + len(sep) > ancho and actual.strip() != cab.strip():
            lineas.append(actual)
            actual = " " * len(cab)
        actual += t + sep
    lineas.append(actual)
    return lineas


def validar_macro(texto: str, ancho: int = ANCHO_MACRO) -> list[str]:
    """Problemas de una macro: líneas de más de `ancho` (Datamine las corta sin aviso) y falta de !START / !END."""
    malas = ["línea %d tiene %d caracteres (máx. %d): %s" % (i, len(l), ancho, l[:40] + "…")
             for i, l in enumerate(texto.splitlines(), 1) if len(l) > ancho]
    if not re.search(r"^!START\s+\S+", texto, flags=re.M | re.I):
        malas.append("falta !START <nombre>")
    if not re.search(r"^!END\b", texto, flags=re.M | re.I):
        malas.append("falta !END")
    return malas


def salidas_de(archivos: dict) -> list[str]:
    return [v for k, v in archivos.items() if "OU" in k.upper()]


def leer_dm(ruta: str, filas: int | None = None, campos: list[str] | None = None) -> dict:
    import win32com.client as w
    t = w.Dispatch("DmFile.DmTable")
    t.Open(ruta, 1)
    sc = t.Schema
    nom = [sc.GetFieldName(j) for j in range(1, sc.FieldCount + 1)]
    tipos = ["N" if sc.GetFieldType(j) == 2 else "A" for j in range(1, sc.FieldCount + 1)]
    idx = [nom.index(c) + 1 for c in campos] if campos else list(range(1, len(nom) + 1))
    n = t.GetRowCount()
    datos = []
    t.GetFirstRow()
    for _ in range(n if filas is None else min(n, filas)):
        datos.append([(v.rstrip() if isinstance(v, str) else v) for v in (t.GetColumn(j) for j in idx)])
        t.GetNextRow()
    t.Close()
    return {"ruta": ruta, "filas_total": n, "campos": [nom[j - 1] for j in idx], "tipos": [tipos[j - 1] for j in idx], "filas": datos}


def escribir_dm(ruta: str, campos: list[dict], filas: list[list], descripcion: str = "") -> int:
    import win32com.client as w
    if os.path.exists(ruta):
        os.remove(ruta)
    s = w.Dispatch("DmFile.DmSchema")
    s.DoublePrecision = True
    for c in campos:
        if c.get("tipo", "N").upper() == "N":
            s.AddNumericColumn(c["nombre"], -1e30, 0)
        else:
            s.AddStringColumn(c["nombre"], int(c.get("ancho", 16)) * 2, "", 0)
    s.Description = descripcion[:64]
    t = w.Dispatch("DmFile.DmTable")
    t.Create(ruta, s)
    for f in filas:
        t.AddRow()
        for j, (c, v) in enumerate(zip(campos, f), 1):
            if c.get("tipo", "N").upper() == "N":
                t.SetColumnDouble(j, float(v))
            else:
                t.SetColumnString(j, str(v)[: int(c.get("ancho", 16))])
    t.FlushChanges()
    t.Close()
    return len(filas)


# ==================================================================== ayuda dentro del hilo COM

def _consola(app, ventana: str = "Command") -> str:
    return "\n".join(t for _, t in leer_consola.textos(getattr(app.ControlBars, ventana).WindowHandle))


def _nuevas(antes: str, despues: str, maximo: int = 60) -> list[str]:
    nuevo = despues[len(antes):] if despues.startswith(antes[: max(0, len(antes) - 200)]) else despues[-6000:]
    lineas = [l.rstrip() for l in nuevo.replace("\r", "").split("\n") if l.strip()]
    return lineas[-maximo:]


def _correr_macro(app, texto: str, nombre: str, espera: float, esperar_archivo: str | None = None) -> dict:
    proj = app.ActiveProject
    if proj is None:
        raise RuntimeError("no hay proyecto activo: usar dm_proyecto_crear o dm_proyecto_abrir")
    carpeta = proj.Folder
    # el archivo se llama como la macro, hasta 8 letras o dígitos (patrón probado: "xrun ciclo.mac CICLO"); con "mcp_mcp.mac MCP"
    # Studio RM no tomó el nombre ("ENTER REQUIRED MACRO NAME") y siguió leyendo entrada
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,7}", nombre):
        raise ValueError("nombre de macro '%s': de 1 a 8 letras o dígitos, empezando por letra" % nombre)
    archivo = "%s.mac" % nombre.lower()
    with open(os.path.join(carpeta, archivo), "w", encoding="ascii", errors="replace", newline="\r\n") as fh:
        fh.write(texto)
    antes = _consola(app)
    previos = {f: os.path.getmtime(os.path.join(carpeta, f)) for f in os.listdir(carpeta) if f.lower().endswith(".dm")}
    t0 = time.time()
    app.ParseCommand("xrun %s %s" % (archivo, nombre))
    if esperar_archivo:
        meta = os.path.join(carpeta, esperar_archivo + ".dm")
        while time.time() - t0 < espera and not (os.path.exists(meta) and os.path.getmtime(meta) >= t0 - 1):
            app.PumpMessages()
            time.sleep(0.3)
    app.PumpMessages()
    despues = _consola(app)
    nuevos = sorted(f for f in os.listdir(carpeta) if f.lower().endswith(".dm")
                    and (f not in previos or os.path.getmtime(os.path.join(carpeta, f)) > previos[f]))
    errores = [l for l in _nuevas(antes, despues, 400) if ">>> ERR" in l or "ERROR" in l.upper() or "NOT FOUND" in l.upper()]
    return {"macro": archivo, "segundos": round(time.time() - t0, 1), "tablas_escritas": nuevos, "errores": errores,
            "consola": _nuevas(antes, despues)}


def _r(res_y_dialogos) -> dict:
    res, vistos = res_y_dialogos
    if isinstance(res, dict):
        res = dict(res)
        if vistos:
            res["dialogos"] = vistos
        return res
    return {"resultado": res, "dialogos": vistos}


def _error(e: Exception) -> dict:
    logging.exception("tool")
    msg = getattr(e, "excepinfo", None)
    return {"error": (msg[2] if msg and msg[2] else str(e)), "tipo": type(e).__name__, "tope": isinstance(e, Tope)}


# ==================================================================== tools

@mcp.tool(annotations=RO)
def dm_estado() -> dict:
    """Estado de Studio RM: si está abierto, versión, proyecto activo, objetos cargados en la vista y diálogos abiertos."""
    r = {"abierto": studio.abierto(), "conectado": studio.app is not None, "bloqueado": studio.bloqueado,
         "dialogos": [v["titulo"] for v in dialogos.listar() if not v["principal"] and v["titulo"]]}
    if not (r["abierto"] and r["conectado"]):
        return r
    try:
        def _e(app):
            p = app.ActiveProject
            d = {"titulo": app.Caption, "version": app.Version}
            if p is not None:
                d["proyecto"] = {"nombre": p.Title, "carpeta": p.Folder, "objetos_en_vista": p.Data.GetObjectCount()}
            return d
        return dict(r, **_r(studio.ejecutar(_e, tope=20)))
    except Exception as e:  # noqa: BLE001
        return dict(r, **_error(e))


@mcp.tool(annotations=RW)
def dm_conectar(lanzar: bool = False) -> dict:
    """Se conecta a Studio RM abierto (lo deja visible). lanzar=true lo abre si no hay ninguno: solo con permiso del usuario."""
    try:
        r = _r(studio.conectar(lanzar=lanzar))
        studio.narrar("MCP de Datamine conectado (%s)." % r.get("version"))
        return r
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RW)
def dm_proyecto_crear(nombre: str, carpeta: str, sobrescribir: bool = False) -> dict:
    """Crea un proyecto <carpeta>\\<nombre>.rmproj y lo deja activo (IDmApplication.CreateProject; 'overwrite=yes' si sobrescribir)."""
    try:
        os.makedirs(carpeta, exist_ok=True)

        def _c(app):
            p = app.CreateProject(nombre, os.path.abspath(carpeta), "overwrite=yes" if sobrescribir else "")
            return {"proyecto": p.Title, "carpeta": p.Folder}
        r = _r(studio.ejecutar(_c, tope=60))
        studio.narrar("Proyecto creado: %s en %s" % (r.get("proyecto"), r.get("carpeta")))
        return r
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RW)
def dm_proyecto_abrir(ruta: str) -> dict:
    """Abre un proyecto .rmproj existente y lo deja activo (IDmApplication.OpenProject)."""
    try:
        return _r(studio.ejecutar(lambda app: (lambda p: {"proyecto": p.Title, "carpeta": p.Folder})(app.OpenProject(os.path.abspath(ruta))), tope=90))
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RW)
def dm_proyecto_agregar(rutas: list[str], copiar: bool = True) -> dict:
    """Agrega tablas .dm al proyecto activo (IDmProject.AddFile). copiar=true las copia antes a la carpeta del proyecto
    (los procesos buscan los archivos ahí)."""
    import shutil
    try:
        def _a(app):
            p = app.ActiveProject
            hechas = []
            for r in rutas:
                dst = os.path.join(p.Folder, os.path.basename(r)) if copiar else os.path.abspath(r)
                if copiar and os.path.abspath(r).lower() != dst.lower():
                    shutil.copy2(r, dst)
                p.AddFile(dst)
                hechas.append((os.path.splitext(os.path.basename(dst))[0], bool(p.ContainsFile(dst))))
            return {"agregadas": [h for h, _ in hechas], "en_proyecto": [c for _, c in hechas], "carpeta": p.Folder}
        r = _r(studio.ejecutar(_a, tope=60))
        studio.narrar("Tablas agregadas al proyecto: %s" % ", ".join(r.get("agregadas", [])))
        return r
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RW)
def dm_proceso(nombre: str, archivos: dict[str, str], campos: dict[str, str] | None = None, parametros: dict[str, Any] | None = None,
               criterios: dict[str, Any] | None = None, expresiones: list[str] | None = None, espera_s: float = 120) -> dict:
    """Corre un proceso de Datamine (COPY, STATS, ACCMLT, JOIN, MGSORT, EXTRA…) por macro y devuelve consola y tablas de salida.
    archivos: {"IN": "tabla", "OUT": "salida"} (nombres del proyecto, sin extensión); campos: {"KEY1": "BHID"}; parametros: {"PRINT": 0};
    criterios de selección: {"ZONE": 1}; expresiones: líneas de EXTRA (se agrega 'go'). Firmas: Html\\commands\\<proceso>.xml."""
    try:
        cuerpo = lineas_proceso(nombre, archivos, campos, parametros, criterios)
        if expresiones:
            cuerpo += list(expresiones) + ["go"]
        texto = "\n".join(["!START MCPPROC"] + cuerpo + ["!END"]) + "\n"
        malas = validar_macro(texto)
        if malas:
            return {"error": "macro inválida", "problemas": malas, "macro": texto}
        sal = salidas_de(archivos)
        studio.narrar("Proceso %s: %s" % (nombre.upper(), " ".join(l.strip() for l in cuerpo[:3])))
        r = _r(studio.ejecutar(lambda app: _correr_macro(app, texto, "MCPPROC", espera_s, sal[-1] if sal else None), tope=espera_s + 30))
        carpeta = studio.ejecutar(lambda app: app.ActiveProject.Folder, tope=10)[0]

        def _filas():                    # DmFile también es COM: en el hilo COM
            return {s: (leer_dm(os.path.join(carpeta, s + ".dm"), filas=0)["filas_total"] if os.path.exists(os.path.join(carpeta, s + ".dm")) else None)
                    for s in sal}
        r["salidas"] = studio.llamar(_filas, tope=60)[0]
        studio.narrar("%s terminado: %s" % (nombre.upper(), ", ".join("%s %s filas" % kv for kv in r["salidas"].items()) or "sin salidas"))
        return r
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RW)
def dm_macro(texto: str, nombre: str | None = None, esperar_tabla: str | None = None, espera_s: float = 180) -> dict:
    """Corre una macro de Datamine (texto con !START <nombre> … !END) en el proyecto activo por xrun. Rechaza líneas de más de 80
    caracteres (Datamine las corta sin aviso). esperar_tabla: nombre de la última salida, para esperar a que se escriba."""
    malas = validar_macro(texto)
    if malas:
        return {"error": "macro inválida", "problemas": malas}
    nombre = nombre or re.search(r"^!START\s+(\S+)", texto, flags=re.M | re.I).group(1)
    try:
        studio.narrar("Macro %s (%d líneas)" % (nombre, len(texto.splitlines())))
        return _r(studio.ejecutar(lambda app: _correr_macro(app, texto, nombre, espera_s, esperar_tabla), tope=espera_s + 30))
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RO)
def dm_tabla_leer(tabla: str, filas: int = 20, campos: list[str] | None = None) -> dict:
    """Lee una tabla .dm con DmFile (no necesita Studio RM). tabla: ruta, o nombre de una tabla del proyecto activo."""
    try:
        ruta = tabla if os.path.isabs(tabla) else os.path.join(studio.ejecutar(lambda app: app.ActiveProject.Folder, tope=10)[0],
                                                               tabla if tabla.lower().endswith(".dm") else tabla + ".dm")
        return studio.llamar(lambda: leer_dm(ruta, filas, campos), tope=60)[0]
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RW)
def dm_tabla_escribir(ruta: str, campos: list[dict], filas: list[list], descripcion: str = "") -> dict:
    """Escribe una tabla .dm nueva con DmFile. campos: [{"nombre": "XP", "tipo": "N"}, {"nombre": "TRAMO", "tipo": "A", "ancho": 12}]."""
    try:
        n = studio.llamar(lambda: escribir_dm(ruta, campos, filas, descripcion), tope=60)[0]
        return {"ruta": ruta, "filas": n}
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RW)
def dm_vista_cargar(tablas: list[str], encuadrar: bool = True, pausa_s: float = 0.0) -> dict:
    """Carga tablas en la vista 3D (IDmData.LoadFile), una por una con pausa opcional, y encuadra (zoom-all-extents)."""
    try:
        def _v(app):
            p = app.ActiveProject
            hechas = []
            for t in tablas:
                ruta = t if os.path.isabs(t) else os.path.join(p.Folder, t if t.lower().endswith(".dm") else t + ".dm")
                nombre = os.path.splitext(os.path.basename(ruta))[0]
                try:
                    p.Data.UnloadObjectByName(nombre)
                except Exception:  # noqa: BLE001
                    pass
                p.Data.LoadFile(ruta)
                hechas.append(nombre)
                if encuadrar:
                    app.ParseCommand("zoom-all-extents")
                app.PumpMessages()
                if pausa_s:
                    time.sleep(pausa_s)
            return {"cargadas": hechas, "objetos_en_vista": p.Data.GetObjectCount()}
        studio.narrar("Cargando en la vista 3D: %s" % ", ".join(os.path.basename(t) for t in tablas))
        return _r(studio.ejecutar(_v, tope=60 + pausa_s * len(tablas)))
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RW)
def dm_vista_descargar(nombres: list[str] | None = None) -> dict:
    """Descarga objetos de la vista 3D por nombre (IDmData.UnloadObjectByName); sin nombres, descarga todos (UnloadAll)."""
    try:
        def _d(app):
            d = app.ActiveProject.Data
            if not nombres:
                d.UnloadAll()
            else:
                for n in nombres:
                    d.UnloadObjectByName(n)
            return {"objetos_en_vista": d.GetObjectCount()}
        return _r(studio.ejecutar(_d, tope=30))
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RW)
def dm_camara(azimut: float, elevacion: float, centro: list[float] | None = None, tamano: float | None = None) -> dict:
    """Mueve la cámara de la vista 3D: mira desde `azimut` (grados desde el norte hacia el este) con `elevacion` sobre el horizonte
    (90 = planta), centrada en `centro` [x, y, z] con ancho visible `tamano` (m). Sin centro, usa el centro actual."""
    try:
        def _c(app):
            v = app.ActiveProject.Design.ViewDef
            c = tuple(centro) if centro else (v.ViewCentreX, v.ViewCentreY, v.ViewCentreZ)
            t = tamano or v.ViewSizeH
            camara.ver(app, azimut, elevacion, c, t)
            return {"centro": c, "tamano": t, "azimut": azimut, "elevacion": elevacion,
                    "leido": {"centro": [v.ViewCentreX, v.ViewCentreY, v.ViewCentreZ], "tamano": v.ViewSizeH}}
        return _r(studio.ejecutar(_c, tope=30))
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RW)
def dm_encuadrar() -> dict:
    """Encuadra todo lo cargado en la vista 3D (zoom-all-extents)."""
    try:
        return _r(studio.ejecutar(lambda app: (app.ParseCommand("zoom-all-extents"), {"ok": True})[1], tope=30))
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RW)
def dm_narrar(texto: str) -> dict:
    """Escribe una línea '[MCP] …' en la ventana Output de Studio RM, para que el usuario siga el trabajo en vivo."""
    return {"ok": studio.narrar(texto)}


@mcp.tool(annotations=RO)
def dm_consola(lineas: int = 40, ventana: str = "Command") -> dict:
    """Últimas líneas de la ventana Command de Studio RM (lo que imprimen procesos y macros, errores incluidos) u Output (narración)."""
    if ventana not in ("Command", "Output"):
        return {"error": "ventana debe ser Command u Output"}
    try:
        txt = studio.ejecutar(lambda app: _consola(app, ventana), tope=20)[0]
        return {"lineas": [l.rstrip() for l in txt.replace("\r", "").split("\n") if l.strip()][-lineas:]}
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=RW)
def dm_dialogos(cerrar: str | None = None) -> dict:
    """Lista los diálogos abiertos de Studio RM. cerrar='<parte del título>' los cierra con WM_CLOSE (como la X), sin puntero."""
    r = {"dialogos": [{"titulo": v["titulo"], "clase": v["clase"], "botones": v["botones"], "textos": v["textos"][:8]}
                      for v in dialogos.listar() if not v["principal"] and v["titulo"]]}
    if cerrar:
        r["cerrados"] = dialogos.cerrar(cerrar)
        if studio.bloqueado and not [v for v in dialogos.listar() if not v["principal"] and v["titulo"]]:
            studio.bloqueado = False
    return r


@mcp.tool(annotations=RO)
def dm_captura(ruta: str | None = None) -> dict:
    """Copia la ventana de Studio RM a un BMP (PrintWindow sobre su WindowHandle): evidencia sin capturar la pantalla."""
    try:
        ruta = ruta or os.path.join(RAIZ, "_salidas", "capturas", time.strftime("studio_%Y%m%d_%H%M%S.bmp"))
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        hwnd = int(studio.ejecutar(lambda app: app.WindowHandle, tope=10)[0])
        ok, tam = captura_ventana.capturar(hwnd, ruta)
        return {"ruta": ruta, "ok": bool(ok), "tamano": tam}
    except Exception as e:  # noqa: BLE001
        return _error(e)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=False))
def dm_comando(texto: str, espera_s: float = 30) -> dict:
    """Manda una línea a Studio RM por ParseCommand (comando 3D o proceso con &IN= *F= @P=). Los comandos que piden clics o
    diálogos pueden dejarlo esperando: el vigilante lo reporta. Para clics usar @point=x,y,z,1 y respuestas entre comillas."""
    try:
        def _k(app):
            antes = _consola(app)
            app.ParseCommand(texto)
            app.PumpMessages()
            return {"comando": texto, "consola": _nuevas(antes, _consola(app), 30)}
        return _r(studio.ejecutar(_k, tope=espera_s))
    except Exception as e:  # noqa: BLE001
        return _error(e)


def main():
    logging.info("servidor datamine iniciado")
    mcp.run("stdio")


if __name__ == "__main__":
    main()
