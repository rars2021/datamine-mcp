# Estado — 18-10-2026

**Fase:** estudio y trazabilidad (F0). Servidor MCP aún no existe.
**Mapa de funciones:** **57 validadas** (DmFile) · **685 definidas** · 1 030 planeadas · 0 registradas, de 1 772 vivas (3,2 % en verde).
**Pruebas** (`mapa\correr_pruebas.py`): `test_catalogo.py` 9/9, `test_inventario.py` 7/7, `test_dmfile.py` 19/19 (DmTable y DmTableADO contra `tests\_dm_formato.py`: 7 tablas de tutorial, 19 499 filas, 189 853 celdas, 0 diferencias; escritura releída). Subida por `tools\subir_por_prueba.py`.
**Sin interfaz no sirven:** ScriptHelper (abre diálogo) y `DSDIE3.Convert` (espera licencia). Procesos y comandos piden Studio RM abierto.
**Último ciclo del loop:** 60 comandos de los bloques F y C desglosados: 14 definidos (conmutadores y `set-design-parameter`), 33 con diálogo, 13 con clics; procesos afines `LINK3D`, `LINKPE`, `TRIVAL`, `TRIFIL`, `WIREFILL`.

## Siguientes 3
1. **`ParseCommand` frente a `ExecuteCommand`.** La ayuda de `drive-evaluation-switch` usa `oDmsApplication.ExecuteCommand`, la de `create-shells` `oDmApp.ParseCommand`; las 14 definidas dicen `ParseCommand`. Aclarar objeto, qué acepta, si bloquea con diálogos y si los comandos de diálogo aceptan respuestas por script; corregir la `via` con `marcar.py`.
2. Leer los métodos de los 65 tipos COM de `StudioRM.exe` (typelib SYS_WIN32) con OleView.NET o Python de 32 bits; confirmar ahí los dos métodos.
3. Con permiso del usuario para abrir Studio RM: prueba `live_procesos.py` que corra 5–10 procesos con XML (p. ej. `COPY`, `STATS`, `HOLES3D`, `PROTOM`) por `ParseCommand` sobre copias y compare con `_dm_formato.py`; es la vía para pasar a validado los 323 procesos.

## Fallas abiertas
- `TYPE_E_CANTLOADLIBRARY` al leer tipos de la typelib de `StudioRM.exe` desde x64.
- Sin comprobar: licencia activa de Studio RM y de sus módulos.
- `set-design-parameter`: la ayuda no dice cómo pasar el valor en la misma línea.
- Vía de las 14 `comando` definidas sin confirmar (siguiente 1).
