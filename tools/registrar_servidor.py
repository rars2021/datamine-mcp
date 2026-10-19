"""Pasa a 'registrado' las funciones del mapa que el servidor MCP usa en una tool y que una prueba del servidor validó.

Registrado = tool del MCP + prueba que pasa (CLAUDE.md). Solo marca filas ya validadas (por subir_por_prueba.py) y nunca baja
estados (usa tools/marcar.py). Uso: python -I tools\\registrar_servidor.py [--simular]
"""
import json
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPA = os.path.join(RAIZ, "datamine-mcp", "server", "recetas", "funciones.json")

TOOLS = {
    ("dm_conectar", "dm_estado"): ["com:IDmApplication.Version", "com:IDmApplication.Visible[put]", "com:IDmApplication.Caption"],
    ("dm_proyecto_crear",): ["com:IDmApplication.CreateProject", "com:IDmProject.Folder", "com:IDmDocument.Title"],
    ("dm_proyecto_agregar",): ["com:IDmProject.AddFile", "com:IDmProject.ContainsFile"],
    ("dm_narrar", "dm_consola"): ["com:IDmOutputControlBar.WriteLine", "com:IDmControlBars.Output", "com:IDmControlBar.WindowHandle",
                                  "com:IDmControlBar.Visible[put]", "com:IDmControlBars.Command"],
    ("dm_proceso", "dm_macro"): ["proceso:EXTRA", "proceso:MGSORT", "proceso:ACCMLT", "proceso:JOIN", "proceso:STATS", "proceso:COPY",
                                 "proceso:XRUN", "com:IDmApplication.ParseCommand", "com:IDmApplication.ActiveProject"],
    ("dm_vista_cargar", "dm_vista_descargar", "dm_encuadrar"): ["com:IDmData.LoadFile", "com:IDmData.GetObjectCount", "com:IDmData.UnloadAll",
                                                                "com:IDmProject.Data", "comando:zoom-all-extents"],
    ("dm_camara",): ["com:IDm3DView.SetViewExtents", "com:IDm3DView.ViewCentreX", "com:IDm3DView.ViewSizeH", "com:IDmDesign.ViewDef",
                     "com:IDmProject.Design", "comando:view-by-three-points", "comando:redraw-display"],
    ("dm_captura",): ["com:IDmApplication.WindowHandle"],
    ("dm_tabla_leer",): ["archivo:IDmTable.Open", "archivo:IDmTable.Schema", "archivo:IDmTable.GetRowCount", "archivo:IDmSchema.FieldCount",
                         "archivo:IDmSchema.GetFieldName", "archivo:IDmSchema.GetFieldType", "archivo:IDmTable.GetFirstRow",
                         "archivo:IDmTable.GetNextRow", "archivo:IDmTable.GetColumn", "archivo:IDmTable.Close"],
    ("dm_tabla_escribir",): ["archivo:IDmSchema.AddNumericColumn", "archivo:IDmSchema.AddStringColumn", "archivo:IDmSchema.DoublePrecision[put]",
                             "archivo:IDmSchema.Description[put]", "archivo:IDmTable.Create", "archivo:IDmTable.AddRow",
                             "archivo:IDmTable.SetColumnDouble", "archivo:IDmTable.SetColumnString", "archivo:IDmTable.FlushChanges"],
}
PRUEBA = {"dm_tabla_leer": "test_servidor.py"}


def main():
    simular = "--simular" in sys.argv
    fs = {f["id"]: f for f in json.load(open(MAPA, encoding="utf-8"))}
    hechas, saltadas = [], []
    for tools, ids in TOOLS.items():
        prueba = PRUEBA.get(tools[0], "live_servidor.py")
        for i in ids:
            f = fs.get(i)
            if not f or f["estado"] not in ("validado", "registrado"):
                saltadas.append("%s (%s)" % (i, f["estado"] if f else "sin fila"))
                continue
            if not simular:
                subprocess.run([sys.executable, "-I", os.path.join(RAIZ, "tools", "marcar.py"), "set", i, "estado=registrado",
                                "tools=" + ",".join(tools), "pruebas=" + prueba], check=True, capture_output=True)
            hechas.append(i)
    print("registradas: %d" % len(hechas))
    if saltadas:
        print("sin validar (no se registran): %s" % ", ".join(saltadas))


if __name__ == "__main__":
    sys.exit(main())
