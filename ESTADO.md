# Estado — 18-10-2026

**Fase:** estudio y trazabilidad (F0). Servidor MCP aún no existe.
**Mapa de funciones:** 1 406 funciones; 714 definidas (proceso 323, archivo 183, com 208), 692 planeadas, 0 registradas.
**Inventario:** 344 binarios (210 propios, 32 .NET), 323 procesos con firma, 8 typelibs leídas, 42 CHM / 5 378 temas.

## Siguientes 3
1. Leer los métodos de los 65 tipos COM de `StudioRM.exe` (typelib SYS_WIN32): OleView.NET o Python de 32 bits → `com_api.json` y desglose de `com:StudioRM.exe:*`.
2. Desglosar `comando:` de los bloques F y C (`create-ramp-string`, `extrude-strings`, `link-*`, `wireframe-*`, `evaluate-*`): vía por script e interacción.
3. Desglosar `modulo:MSO` y `modulo:Decline_Optimizer` (parámetros, archivos, ¿corren por `ParseCommand`?) y confirmar licencia.

## Fallas abiertas
- `TYPE_E_CANTLOADLIBRARY` al leer tipos de la typelib de `StudioRM.exe` desde x64.
- Sin comprobar: licencia activa de Studio RM y de sus módulos.
