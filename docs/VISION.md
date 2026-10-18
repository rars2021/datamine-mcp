# Visión del Datamine MCP

## 1. Qué expone Datamine (medido el 18-10-2026)

| Canal | Funciones | Definidas | Fuente |
|---|---|---|---|
| proceso | 323 | 323 | `Html\commands\*.xml`: firma completa (archivos, campos, parámetros, rangos, defaults) |
| comando (3D) | 499 | 0 | ayuda `Command_Help`: diseño de strings, wireframes, rampas, evaluación |
| archivo (`DmFile`) | 183 | 183 | typelib "Datamine File 1.0" |
| com | 278 | 208 | ScriptHelper, DmRender, DSDIE3; los 65 tipos de `StudioRM.exe` sin métodos aún |
| macro | 41 | 0 | `Macro_Command_Help` |
| modulo | 6 | 0 | MSO, Decline Optimizer, Reshaper, UC, VR, Stereonet |
| driver | 22 | 0 | Data Source Drivers (Surpac, MineSight, Vulcan, CAD, STL, GDAL, ESRI, ODBC…) |
| nativo / net | 54 | 0 | binarios propios con exports / ensamblados .NET |

Datamine es más fácil que MinePlan en un punto clave: casi todo pasa por **un solo método** (`ParseCommand`) con una sintaxis documentada, y 323 procesos traen su firma en XML. El trabajo de decompilación es menor y se concentra en tres huecos: los métodos COM de `StudioRM.exe`, qué comandos 3D corren sin clics, y los formatos de MSO y Decline Optimizer.

## 2. Arquitectura propuesta

```
LLM ── MCP (stdio, Python, mcp 2.x) ──┬─ archivo: DmFile.DmTable (en proceso, sin Studio RM)     → leer/escribir .dm
                                      ├─ sesion: Studio RM por COM (Datamine.StudioRM.Application)
                                      │     ParseCommand(proceso | comando | XRUN macro)        → todo lo demás
                                      ├─ driver: Data Source Drivers                             → Surpac, MineSight, DXF…
                                      └─ recetas: una por proceso/comando (plantilla, archivos, trampas, prueba)
```

- Tools genéricas primero (cobertura): `dm_table_read`, `dm_table_write`, `dm_table_info`, `dm_process_run` (cualquiera de los 323, validando la firma contra `comandos.json`), `dm_command_run`, `dm_macro_run`, `dm_process_help`.
- Tools de flujo después (las de `FLUJO.md`): `dm_drillholes_build` (HOLES3D), `dm_estimate` (ESTIMA), `dm_drive_design` (eje + sección → sólido), `dm_mso_run`, `dm_decline_optimize`, `dm_export_surpac`, `dm_export_scooplab`.
- Toolsets como en Mineplan: `flujo` (lo que usa `FLUJO.md`) y `todo`.
- Cada corrida en una carpeta de `_salidas\` con copia de entradas; el proyecto del usuario solo se lee.

## 3. Rumbo con datos reales

1. **Uchucchacua hoy (sin topografía):** labores paramétricas de la tesis → strings y sólidos en Datamine (F01–F03) → evaluación contra un modelo (F06) → Scooplab y Surpac (G01–G02). Datamine sí tiene herramientas de diseño subterráneo (rampas, extrusión de strings, MSO, Decline Optimizer); hay que confirmar la licencia de cada módulo.
2. **Con sondajes reales:** bloques B → D → E con procesos estándar (HOLES3D, COMPDH, VGRAM, ESTIMA, RESCAT, TABRES). Es la parte más automatizable: todos son procesos con firma.
3. **Con levantamientos (DXF, puntos topográficos):** driver CAD / Text → strings → `wireframe-create-from-points` / Reshaper → sólidos as-built; comparación diseño vs. ejecutado.
4. **Interoperabilidad entre los tres MCP:** Datamine tiene drivers de Surpac y MineSight: el mismo modelo puede pasar por Datamine (estimación), Surpac (diseño UG) y MinePlan (tajo abierto) con validación cruzada de tonelajes entre programas.
5. **Planeamiento subterráneo:** MSO para tajeos y Decline Optimizer para accesos; su salida alimenta a Scooplab (red de transporte, ciclos de scoop).

## 4. Riesgos

- Licencia: Studio RM corre con License Services; MSO y Decline Optimizer pueden no estar licenciados.
- Comandos 3D interactivos: algunos esperan clics. Mitigación: parámetros por `ParseCommand`, macros, o scripts grabados por Studio RM.
- La typelib SYS_WIN32 impide leer los métodos COM desde Python x64: leerlos con OleView.NET, desde un proceso de 32 bits, o por `IDispatch` con Studio RM abierto.
