# Estado — 18-10-2026

**Fase:** estudio y trazabilidad (F0). Servidor MCP aún no existe.
**Mapa de funciones:** **742 definidas / 1 772 vivas** (proceso 323, archivo 183, com 222, comando 14), **0 registradas**. Cada comando y proceso trae licencia, atajo y estado en Studio 3 (`command_tableXML.xml`).
**Mapa del MCP:** esquema `mapa-mcp/1` con tema Datamine (`mapa\generar.py`). Pruebas por `mapa\correr_pruebas.py`: `test_catalogo.py` 9/9 y `test_inventario.py` 7/7.
**Último ciclo del loop:** 60 comandos de los bloques F y C desglosados: 14 definidos (conmutadores y `set-design-parameter`), 33 con diálogo, 13 con clics; procesos afines `LINK3D`, `LINKPE`, `TRIVAL`, `TRIFIL`, `WIREFILL`.

## Siguientes 3
1. **`ParseCommand` frente a `ExecuteCommand`.** La ayuda de `drive-evaluation-switch` usa `oDmsApplication.ExecuteCommand`, la de `create-shells` `oDmApp.ParseCommand`; las 14 definidas dicen `ParseCommand`. Aclarar objeto, qué acepta, si bloquea con diálogos y si los comandos de diálogo aceptan respuestas por script; corregir la `via` con `marcar.py`.
2. Leer los métodos de los 65 tipos COM de `StudioRM.exe` (typelib SYS_WIN32) con OleView.NET o Python de 32 bits; confirmar ahí los dos métodos.
3. Desglosar `modulo:MSO` y `modulo:Decline_Optimizer` y confirmar licencia.

## Fallas abiertas
- `TYPE_E_CANTLOADLIBRARY` al leer tipos de la typelib de `StudioRM.exe` desde x64.
- Sin comprobar: licencia activa de Studio RM y de sus módulos.
- `set-design-parameter`: la ayuda no dice cómo pasar el valor en la misma línea.
- Vía de las 14 `comando` definidas sin confirmar (siguiente 1).
