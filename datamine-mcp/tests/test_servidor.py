"""Servidor MCP de Datamine (datamine-mcp/server/servidor.py) sin Studio RM: piezas puras (líneas de macro partidas a 80
caracteres, validación de macros), registro de tools y una sesión MCP real por stdio (initialize, tools/list, dm_estado sin
conectar y dm_tabla_leer con DmFile contra el lector propio). No abre ni conecta Studio RM."""
import asyncio
import json
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
SERVIDOR = os.path.join(RAIZ, "datamine-mcp", "server", "servidor.py")
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.dirname(SERVIDOR))
sys.dont_write_bytecode = True
import _dm_formato as F  # noqa: E402
import servidor as S  # noqa: E402

fallas = 0
TOOLS = {"dm_estado", "dm_conectar", "dm_proyecto_crear", "dm_proyecto_abrir", "dm_proyecto_agregar", "dm_proceso", "dm_macro",
         "dm_tabla_leer", "dm_tabla_escribir", "dm_vista_cargar", "dm_vista_descargar", "dm_camara", "dm_encuadrar", "dm_narrar",
         "dm_consola", "dm_dialogos", "dm_captura", "dm_comando"}


def check(cond, texto):
    global fallas
    print(("OK " if cond else "FALLA ") + texto)
    fallas += not cond


# 1. piezas puras
l = S.lineas_proceso("stats", {"IN": "segs", "OUT": "stfase"}, {"F1": "T", "F2": "LONG", "F3": "DZ", "KEY1": "CASO", "KEY2": "EQUIPO",
                                                                "KEY3": "CARGADO"})
check(len(l) >= 2 and all(len(x) <= 80 for x in l) and all(x.rstrip().endswith(",") for x in l[:-1]) and l[0].startswith("!STATS &IN(segs)"),
      "proceso largo partido a ≤ 80 caracteres con continuación tras coma: %s" % " | ".join(x.strip() for x in l))
l = S.lineas_proceso("copy", {"IN": "segv", "OUT": "seg1"}, criterios={"CASO": 1})
check(l == ["!COPY &IN(segv),&OUT(seg1),CASO=1"], "criterio de selección como en las macros de los tutoriales: %s" % l[0])
mala = "!START X\n" + "!REM " + "x" * 90 + "\n!END\n"
check(S.validar_macro(mala) and not S.validar_macro("!START X\n!COPY &IN(a),&OUT(b)\n!END\n"),
      "validar_macro rechaza líneas de más de 80 caracteres y acepta una macro corta")
check(S.validar_macro("!COPY &IN(a),&OUT(b)\n") == ["falta !START <nombre>", "falta !END"], "validar_macro exige !START y !END")
check(S.salidas_de({"IN1": "a", "IN2": "b", "OUT": "c", "WIRETROU": "d"}) == ["c", "d"], "salidas de un proceso: OUT y *OU")

# 2. registro de tools
tools = asyncio.run(S.mcp.list_tools())
nombres = {t.name for t in tools}
check(nombres == TOOLS, "%d tools registradas: %s" % (len(nombres), ", ".join(sorted(nombres))))
check(all((t.description or "").strip() for t in tools), "todas las tools tienen descripción")

# 3. sesión MCP real por stdio
LOG = os.path.join(RAIZ, "_salidas", "test_servidor_stderr.log")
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


def tool(nombre, **args):
    r = rpc("tools/call", {"name": nombre, "arguments": args})
    txt = r["content"][0]["text"] if r.get("content") else ""
    return r.get("structuredContent") or json.loads(txt)


try:
    ini = rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}})
    rpc("notifications/initialized", aviso=True)
    check(ini["serverInfo"]["name"] == "datamine", "initialize: servidor %s, protocolo %s" % (ini["serverInfo"]["name"], ini["protocolVersion"]))
    lista = {t["name"] for t in rpc("tools/list")["tools"]}
    check(lista == TOOLS, "tools/list por stdio: %d tools" % len(lista))
    e = tool("dm_estado")
    check("abierto" in e and e.get("conectado") is False, "dm_estado sin conectar: abierto=%s, conectado=%s (no toca Studio RM)" % (
        e.get("abierto"), e.get("conectado")))
    origen = r"C:\Database\DMTutorials\Data\VBOP\Datamine\roadstring.dm"
    r = tool("dm_tabla_leer", tabla=origen, filas=5)
    ref = F.leer(origen)
    check(r.get("filas_total") == len(ref["filas"]) and r["campos"] == [c["nombre"] for c in ref["campos"]] and
          all(abs(a - b) < 1e-9 if isinstance(a, float) else str(a).rstrip() == str(b).rstrip() for fa, fb in zip(r["filas"], ref["filas"]) for a, b in zip(fa, fb)),
          "dm_tabla_leer por MCP (DmFile) = lector propio en roadstring.dm: %s filas, %d campos" % (r.get("filas_total"), len(r.get("campos", []))))
finally:
    p.stdin.close()
    p.terminate()
sys.exit(1 if fallas else 0)
