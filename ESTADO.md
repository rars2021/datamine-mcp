# Estado — 18-10-2026

**Fase:** servidor MCP en marcha (`docs\PLAN_MCP_VIVO.md`): V0-V3 hechas; sigue V4 (comandos con diálogo, F2 sólidos).
**Servidor:** `datamine-mcp\server\servidor.py` (MCPServer, 18 tools `dm_*`, en `.mcp.json`). Gestor `studio.py`: se engancha a la instancia abierta con `Dispatch`; un hilo COM, una llamada a la vez; vigilante de diálogos; narración en Output.
**Regla:** nunca computer-use. En vivo = experiencia completa (`docs\PRUEBAS_EN_VIVO.md`).
**Mapa:** 3 639 funciones; 54 registradas (tool + prueba), 41 validadas; 2 148 COM definidas desde el IDL.
**Pruebas:** consola: `test_catalogo` 9, `test_com_idl` 8, `test_dmfile` 19, `test_inventario` 7, `test_scooplab_red` 26, `test_servidor` 11 (todas OK). Vivo (`--vivo`): `live_ciclo_scooplab` 5/5, `live_servidor` 11/11.
**Caso Scooplab:** ciclo por Datamine (y por las tools) = Scooplab en 4 casos × 2 equipos. Ruta construida en vivo con cámara. Informe: `_salidas\ciclos\informe_ciclo_acarreo.pdf`.

## Siguientes 3
1. V4 / F2: sólidos de las labores sin clics. Probar `extrude-strings` y `link-*` con respuestas entre comillas, `@point=` y `Clave=Valor;`; volumen con `TRIVOL`.
2. Tools que faltan: `dm_licencia` (`LockCommandLicense` antes de procesos), `XMLCommand` para procesos desde su XML, `dm_tabla_*` con filtros.
3. Lector propio `_dm_formato.py`: cabeceras de más de 69 entradas.

## Fallas abiertas
- Página de inicio: "Error de script" (XMLHTTP) al cargarse; el vigilante lo cierra. Cambiar `Options.DefaultStartPage` lo evitaría (decisión del usuario).
- Origen sin aclarar del aviso "set-attribute-annotation is now obsolete" (apareció con `xrun mcp_mcp.mac MCP`; con nombres de ≤ 8 letras no volvió).
