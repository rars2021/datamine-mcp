# Estado — 18-10-2026

**Fase:** estudio y trazabilidad (F0). Servidor MCP aún no existe.
**Mapa de funciones:** 1 772 vivas; **742 definidas / 1 772** (proceso 323, archivo 183, com 222, comando 14), **0 registradas / 1 772**. 366 filas nuevas de la tabla oficial `command_tableXML.xml` (`scripts\f4`), con licencia, atajo y estado en Studio 3 en cada comando y proceso.
**Tablero:** `tools\generar_tablero.py` → `_salidas\mapa\mapa_funciones.html` (mapa, flujo, pruebas de `datamine-mcp\tests\registro_pruebas.json`, ciclos del loop).
**Inventario:** 344 binarios (210 propios, 32 .NET), 323 procesos con firma, 8 typelibs leídas, 42 CHM / 5 378 temas.

**Último ciclo:** desglose de `comando` de los bloques F y C (60 filas: `link-*`, `wireframe-*`, `evaluate-*`, `create-ramp-string`, `extrude-strings` y 8 sueltas de FLUJO). Todas tienen desc y nota con la interacción: 14 definidas (conmutadores `*-switch` y `set-design-parameter`), 33 piden diálogo, 13 piden clics en 3D. Procesos afines anotados: `LINK3D`, `LINKPE`, `TRIVOL`, `TRIVAL`, `WIREPE`, `TRIFIL`, `WIREFILL`. Arreglado `generar_mapa.py`: ya no borra `desc` ni `origen`.

## Siguientes 3
1. **`ParseCommand` frente a `ExecuteCommand`.** La ayuda de `drive-evaluation-switch` usa `oDmsApplication.ExecuteCommand("…")` y la de `create-shells` usa `oDmApp.ParseCommand("…")`; el desglose escribió `ParseCommand` en las 14 definidas. Aclarar con la ayuda (grep de ambos métodos en `Command_Help`, `Process_Help_XML` y el tutorial de scripting): objeto de cada uno, qué acepta (proceso, comando 3D, parámetros `Param=`), si bloquea con diálogos, y corregir la `via` de las filas afectadas con `marcar.py`. Incluye ver si los comandos de diálogo (`wireframe-*`, `evaluate-*`, `extrude-strings`) aceptan respuestas por script.
2. Leer los métodos de los 65 tipos COM de `StudioRM.exe` (typelib SYS_WIN32): OleView.NET o Python de 32 bits → `com_api.json` y desglose de `com:StudioRM.exe:*`. Confirmar ahí `ParseCommand` y `ExecuteCommand`.
3. Desglosar `modulo:MSO` y `modulo:Decline_Optimizer` (parámetros, archivos, ¿corren por script?) y confirmar licencia.

## Fallas abiertas
- `TYPE_E_CANTLOADLIBRARY` al leer tipos de la typelib de `StudioRM.exe` desde x64.
- Sin comprobar: licencia activa de Studio RM y de sus módulos.
- `set-design-parameter`: la ayuda no dice cómo pasar el valor en la misma línea.
- Vía de las 14 `comando` definidas sin confirmar: `ParseCommand` o `ExecuteCommand` (siguiente 1).
