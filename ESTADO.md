# Estado — 18-10-2026

**Fase:** estudio y trazabilidad (F0). Servidor MCP aún no existe.
**Mapa de funciones:** 1 406 vivas; **728 definidas / 1 406** (proceso 323, archivo 183, com 208, comando 14), **0 registradas / 1 406**.
**Inventario:** 344 binarios (210 propios, 32 .NET), 323 procesos con firma, 8 typelibs leídas, 42 CHM / 5 378 temas.

**Último ciclo:** desglose de `comando` de los bloques F y C (60 filas: `link-*`, `wireframe-*`, `evaluate-*`, `create-ramp-string`, `extrude-strings` y 8 sueltas de FLUJO). Todas tienen desc y nota con la interacción: 14 definidas (conmutadores `*-switch` y `set-design-parameter`), 33 piden diálogo, 13 piden clics en 3D. Procesos afines anotados: `LINK3D`, `LINKPE`, `TRIVOL`, `TRIVAL`, `WIREPE`, `TRIFIL`, `WIREFILL`. Arreglado `generar_mapa.py`: ya no borra `desc` ni `origen`.

## Siguientes 3
1. Leer los métodos de los 65 tipos COM de `StudioRM.exe` (typelib SYS_WIN32): OleView.NET o Python de 32 bits → `com_api.json` y desglose de `com:StudioRM.exe:*`.
2. Desglosar `modulo:MSO` y `modulo:Decline_Optimizer` (parámetros, archivos, ¿corren por `ParseCommand`?) y confirmar licencia.
3. Investigar si los comandos de diálogo (`wireframe-*`, `evaluate-*`, `extrude-strings`) aceptan respuestas por script (macro grabada o `Param=`); si no, usar el proceso afín.

## Fallas abiertas
- `TYPE_E_CANTLOADLIBRARY` al leer tipos de la typelib de `StudioRM.exe` desde x64.
- Sin comprobar: licencia activa de Studio RM y de sus módulos.
- `set-design-parameter`: la ayuda no dice cómo pasar el valor en la misma línea.
